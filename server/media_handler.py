"""
Media Upload Handler

Handles file uploads, storage, metadata management, and downloads.
Supports chunked file transfer with checksum verification.
"""

import os
import json
import uuid
import hashlib
import base64
import threading
from typing import Dict, Optional, Tuple, Any
from datetime import datetime

from config import Config
from protocol import sanitize_filename


class MediaHandler:
    """
    Manages media file uploads and downloads.
    
    Features:
    - Chunked file upload with reassembly
    - UUID-based unique file naming
    - Metadata storage in JSON file
    - SHA256 checksum verification
    - Thread-safe metadata access
    - File categorization (images, videos, documents, other)
    """
    
    def __init__(self, media_dir: str = None):
        """
        Initialize media handler.
        
        Args:
            media_dir: Base directory for media storage (default from Config)
        """
        self.media_dir = media_dir or Config.MEDIA_DIR
        self.metadata_file = os.path.join(self.media_dir, 'media_metadata.json')
        self.metadata_lock = threading.Lock()
        
        # In-progress uploads: upload_id -> upload_session
        self.upload_sessions: Dict[str, Dict[str, Any]] = {}
        self.upload_lock = threading.Lock()
        
        # Initialize directory structure
        self._init_directories()
        
        # Load metadata
        self.metadata = self._load_metadata()
    
    def _init_directories(self):
        """Create media directory structure if it doesn't exist"""
        os.makedirs(self.media_dir, exist_ok=True)
        
        # Create category subdirectories
        for category in ['images', 'videos', 'documents', 'other']:
            os.makedirs(os.path.join(self.media_dir, category), exist_ok=True)
    
    def _load_metadata(self) -> Dict[str, Any]:
        """Load metadata from JSON file"""
        with self.metadata_lock:
            if os.path.exists(self.metadata_file):
                try:
                    with open(self.metadata_file, 'r', encoding='utf-8') as f:
                        return json.load(f)
                except Exception as e:
                    print(f"[ERROR] Failed to load metadata: {e}")
                    return {}
            return {}
    
    def _save_metadata(self):
        """Save metadata to JSON file"""
        with self.metadata_lock:
            try:
                with open(self.metadata_file, 'w', encoding='utf-8') as f:
                    json.dump(self.metadata, f, indent=2)
            except Exception as e:
                print(f"[ERROR] Failed to save metadata: {e}")
    
    def _generate_media_id(self) -> str:
        """Generate unique media ID"""
        return str(uuid.uuid4())[:8]
    
    def _determine_category(self, filename: str) -> str:
        """
        Determine file category based on extension.
        
        Args:
            filename: File name
            
        Returns:
            Category name ('images', 'videos', 'documents', 'other')
        """
        _, ext = os.path.splitext(filename)
        ext = ext.lower()
        
        # Check each category
        for category, extensions in Config.MEDIA_CATEGORIES.items():
            if ext in extensions:
                return category
        
        return 'other'
    
    def start_upload(self, username: str, filename: str, filesize: int, 
                    filetype: str, checksum: str = None) -> Tuple[bool, str, Optional[str]]:
        """
        Start a new file upload session.
        
        Args:
            username: Username of uploader
            filename: Original filename
            filesize: File size in bytes
            filetype: MIME type
            checksum: SHA256 checksum of file (optional)
            
        Returns:
            Tuple of (success, upload_id or error_message, media_id)
        """
        # Sanitize filename
        safe_filename = sanitize_filename(filename)
        
        # Generate IDs
        upload_id = str(uuid.uuid4())
        media_id = self._generate_media_id()
        
        # Determine category and generate storage filename
        category = self._determine_category(safe_filename)
        _, ext = os.path.splitext(safe_filename)
        stored_filename = f"{media_id}_{uuid.uuid4().hex[:8]}{ext}"
        filepath = os.path.join(self.media_dir, category, stored_filename)
        
        # Create upload session
        session = {
            'upload_id': upload_id,
            'media_id': media_id,
            'username': username,
            'original_filename': safe_filename,
            'stored_filename': stored_filename,
            'filepath': filepath,
            'category': category,
            'filesize': filesize,
            'filetype': filetype,
            'checksum': checksum,
            'chunks': {},  # sequence -> data
            'received_bytes': 0,
            'start_time': datetime.now().isoformat()
        }
        
        with self.upload_lock:
            self.upload_sessions[upload_id] = session
        
        return True, upload_id, media_id
    
    def receive_chunk(self, upload_id: str, sequence: int, data: str) -> Tuple[bool, str]:
        """
        Receive a file chunk.
        
        Args:
            upload_id: Upload session ID
            sequence: Chunk sequence number
            data: Base64-encoded chunk data
            
        Returns:
            Tuple of (success, error_message)
        """
        with self.upload_lock:
            if upload_id not in self.upload_sessions:
                return False, "Invalid upload ID"
            
            session = self.upload_sessions[upload_id]
            
            # Decode chunk data
            try:
                chunk_bytes = base64.b64decode(data)
            except Exception as e:
                return False, f"Failed to decode chunk: {e}"
            
            # Store chunk
            session['chunks'][sequence] = chunk_bytes
            session['received_bytes'] += len(chunk_bytes)
        
        return True, None
    
    def complete_upload(self, upload_id: str) -> Tuple[bool, str, Optional[str]]:
        """
        Complete file upload and reassemble chunks.
        
        Args:
            upload_id: Upload session ID
            
        Returns:
            Tuple of (success, error_message or media_id, filepath)
        """
        with self.upload_lock:
            if upload_id not in self.upload_sessions:
                return False, "Invalid upload ID", None
            
            session = self.upload_sessions.pop(upload_id)
        
        # Reassemble chunks in order
        try:
            chunks = session['chunks']
            sequences = sorted(chunks.keys())
            
            # Write file
            with open(session['filepath'], 'wb') as f:
                for seq in sequences:
                    f.write(chunks[seq])
            
            # Verify file size
            actual_size = os.path.getsize(session['filepath'])
            if actual_size != session['filesize']:
                os.remove(session['filepath'])
                return False, f"File size mismatch: expected {session['filesize']}, got {actual_size}", None
            
            # Calculate checksum
            file_checksum = self._calculate_checksum(session['filepath'])
            
            # Verify checksum if provided
            if session['checksum'] and file_checksum != session['checksum']:
                os.remove(session['filepath'])
                return False, "Checksum verification failed", None
            
            # Store metadata
            media_id = session['media_id']
            metadata = {
                'media_id': media_id,
                'original_filename': session['original_filename'],
                'stored_filename': session['stored_filename'],
                'filepath': session['filepath'],
                'category': session['category'],
                'uploader': session['username'],
                'upload_time': datetime.now().isoformat(),
                'filesize': session['filesize'],
                'filetype': session['filetype'],
                'checksum': file_checksum
            }
            
            self.metadata[media_id] = metadata
            self._save_metadata()
            
            return True, media_id, session['filepath']
        
        except Exception as e:
            # Clean up on error
            if os.path.exists(session['filepath']):
                try:
                    os.remove(session['filepath'])
                except:
                    pass
            return False, f"Upload failed: {e}", None
    
    def _calculate_checksum(self, filepath: str) -> str:
        """Calculate SHA256 checksum of file"""
        sha256 = hashlib.sha256()
        with open(filepath, 'rb') as f:
            while True:
                data = f.read(65536)  # 64KB chunks
                if not data:
                    break
                sha256.update(data)
        return sha256.hexdigest()
    
    def get_media_info(self, media_id: str) -> Optional[Dict[str, Any]]:
        """
        Get metadata for a media file.
        
        Args:
            media_id: Media ID
            
        Returns:
            Metadata dictionary or None if not found
        """
        return self.metadata.get(media_id)
    
    def prepare_download(self, media_id: str) -> Optional[Tuple[str, int, str]]:
        """
        Prepare file for download.
        
        Args:
            media_id: Media ID
            
        Returns:
            Tuple of (filepath, filesize, filename) or None if not found
        """
        info = self.get_media_info(media_id)
        if not info:
            return None
        
        filepath = info['filepath']
        if not os.path.exists(filepath):
            return None
        
        return filepath, info['filesize'], info['original_filename']
    
    def read_file_chunks(self, filepath: str, chunk_size: int = 4096):
        """
        Generator to read file in chunks.
        
        Args:
            filepath: Path to file
            chunk_size: Chunk size in bytes
            
        Yields:
            (sequence, base64_data) tuples
        """
        sequence = 0
        with open(filepath, 'rb') as f:
            while True:
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                # Encode as base64 for JSON transmission
                data = base64.b64encode(chunk).decode('utf-8')
                yield sequence, data
                sequence += 1
    
    def cancel_upload(self, upload_id: str):
        """Cancel an in-progress upload"""
        with self.upload_lock:
            self.upload_sessions.pop(upload_id, None)
    
    def get_upload_progress(self, upload_id: str) -> Optional[Dict[str, Any]]:
        """Get upload progress information"""
        with self.upload_lock:
            session = self.upload_sessions.get(upload_id)
            if not session:
                return None
            
            return {
                'received_bytes': session['received_bytes'],
                'total_bytes': session['filesize'],
                'progress': (session['received_bytes'] / session['filesize'] * 100) if session['filesize'] > 0 else 0
            }


# Example usage and testing
if __name__ == "__main__":
    print("=== Media Handler Test ===\n")
    
    # Initialize handler
    handler = MediaHandler()
    print(f"Media directory: {handler.media_dir}")
    print(f"Metadata file: {handler.metadata_file}")
    print()
    
    # Test upload session
    print("Testing upload session...")
    success, upload_id, media_id = handler.start_upload(
        username="Alice",
        filename="test_image.jpg",
        filesize=1024,
        filetype="image/jpeg"
    )
    print(f"  Upload started: {success}")
    print(f"  Upload ID: {upload_id}")
    print(f"  Media ID: {media_id}")
    
    # Test chunk receive
    print("\nTesting chunk receive...")
    test_data = b"This is test data"
    encoded = base64.b64encode(test_data).decode('utf-8')
    success, error = handler.receive_chunk(upload_id, 0, encoded)
    print(f"  Chunk received: {success}")
    
    # Test progress
    progress = handler.get_upload_progress(upload_id)
    if progress:
        print(f"  Progress: {progress['received_bytes']}/{progress['total_bytes']} bytes")
    
    # Test cancel
    print("\nTesting cancel...")
    handler.cancel_upload(upload_id)
    print("  Upload cancelled")
    
    print("\n=== Test Complete ===")
