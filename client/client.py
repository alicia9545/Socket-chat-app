"""
TCP Chat Client

Client application for connecting to the TCP chat server.
Uses separate threads for sending and receiving messages.
"""

import socket
import sys
import threading
import json
import os
import hashlib
import base64
from datetime import datetime
from typing import Optional, Dict


class ChatClient:
    """
    TCP chat client with send and receive threads.
    
    Features:
    - Connect to chat server
    - Send messages from user input
    - Receive and display messages from server
    - Handle disconnections gracefully
    """
    
    def __init__(self, host: str = 'localhost', port: int = 5555):
        """
        Initialize chat client.
        
        Args:
            host: Server hostname or IP address
            port: Server port number
        """
        self.host = host
        self.port = port
        self.socket: Optional[socket.socket] = None
        self.username: Optional[str] = None
        self.running = False
        self.buffer = ""
        
        # Media upload/download state
        self.chunk_size = 4096
        self.downloads_dir = "downloads"
        self.active_downloads: Dict[str, Dict] = {}  # media_id -> download session
        
        # Create downloads directory
        os.makedirs(self.downloads_dir, exist_ok=True)
    
    def connect(self):
        """Connect to the chat server"""
        try:
            # Create TCP socket
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            
            # Connect to server
            self.socket.connect((self.host, self.port))
            
            print(f"Connected to server at {self.host}:{self.port}")
            return True
        
        except socket.error as e:
            print(f"[ERROR] Failed to connect to server: {e}")
            return False
    
    def join(self):
        """Join the chat with a username"""
        while True:
            username = input("Enter your username: ").strip()
            
            if not username:
                print("[ERROR] Username cannot be empty")
                continue
            
            if len(username) > 20:
                print("[ERROR] Username too long (max 20 characters)")
                continue
            
            if not username.replace('_', '').replace('-', '').isalnum():
                print("[ERROR] Username can only contain letters, numbers, underscores, and hyphens")
                continue
            
            self.username = username
            break
        
        # Send JOIN message
        join_msg = {
            "type": "JOIN",
            "username": self.username,
            "timestamp": datetime.now().isoformat()
        }
        
        try:
            self._send_message(join_msg)
            return True
        except Exception as e:
            print(f"[ERROR] Failed to join: {e}")
            return False
    
    def _send_message(self, message: dict):
        """Send a message to the server"""
        json_str = json.dumps(message) + '\n'
        self.socket.sendall(json_str.encode('utf-8'))
    
    def _receive_thread(self):
        """Receive thread - listens for messages from server"""
        while self.running:
            try:
                # Receive data
                data = self.socket.recv(4096)
                
                if not data:
                    print("\n[INFO] Server closed connection")
                    self.running = False
                    break
                
                # Add to buffer
                self.buffer += data.decode('utf-8')
                
                # Parse complete messages
                while '\n' in self.buffer:
                    line, self.buffer = self.buffer.split('\n', 1)
                    
                    if line.strip():
                        try:
                            message = json.loads(line)
                            self._display_message(message)
                        except json.JSONDecodeError as e:
                            print(f"[ERROR] Failed to parse message: {e}")
            
            except socket.error as e:
                if self.running:
                    print(f"\n[ERROR] Connection error: {e}")
                    self.running = False
                break
            
            except Exception as e:
                print(f"\n[ERROR] Receive error: {e}")
                break
    
    def _send_thread(self):
        """Send thread - reads user input and sends to server"""
        try:
            while self.running:
                # Read user input
                message_text = input()
                
                if not self.running:
                    break
                
                if not message_text.strip():
                    continue
                
                # Check for special commands
                if message_text.strip() == '/quit':
                    self._leave()
                    break
                
                if message_text.strip() == '/users':
                    # Request user list (not implemented in basic version)
                    continue
                
                if message_text.strip().startswith('/upload '):
                    filepath = message_text.strip()[8:].strip()
                    self._upload_file(filepath)
                    continue
                
                if message_text.strip().startswith('/download '):
                    media_id = message_text.strip()[10:].strip()
                    self._download_file(media_id)
                    continue
                
                # Send chat message
                chat_msg = {
                    "type": "MESSAGE",
                    "username": self.username,
                    "content": message_text,
                    "timestamp": datetime.now().isoformat()
                }
                
                try:
                    self._send_message(chat_msg)
                except Exception as e:
                    print(f"[ERROR] Failed to send message: {e}")
                    self.running = False
                    break
        
        except KeyboardInterrupt:
            self._leave()
        
        except Exception as e:
            print(f"[ERROR] Send error: {e}")
    
    def _display_message(self, message: dict):
        """
        Display a received message.
        
        Args:
            message: Message dictionary
        """
        msg_type = message.get("type")
        
        if msg_type == "JOIN":
            username = message.get("username")
            timestamp = self._format_time(message.get("timestamp"))
            if username == self.username:
                print(f"[{timestamp}] You joined the chat")
            else:
                print(f"[{timestamp}] {username} joined the chat")
        
        elif msg_type == "MESSAGE":
            username = message.get("username")
            content = message.get("content")
            timestamp = self._format_time(message.get("timestamp"))
            print(f"[{timestamp}] {username}: {content}")
        
        elif msg_type == "LEAVE":
            username = message.get("username")
            timestamp = self._format_time(message.get("timestamp"))
            print(f"[{timestamp}] {username} left the chat")
        
        elif msg_type == "ERROR":
            error_msg = message.get("message")
            print(f"[ERROR] {error_msg}")
        
        elif msg_type == "USER_LIST":
            users = message.get("users", [])
            count = message.get("count", len(users))
            timestamp = self._format_time(message.get("timestamp"))
            print(f"[{timestamp}] Online users ({count}): {', '.join(users)}")
        
        elif msg_type == "MEDIA_UPLOAD_APPROVE":
            upload_id = message.get("upload_id")
            media_id = message.get("media_id")
            # Store for current upload
            self._current_upload_id = upload_id
            self._current_media_id = media_id
            # Don't print here, upload function will handle it
        
        elif msg_type == "MEDIA_MESSAGE":
            username = message.get("username")
            filename = message.get("filename")
            filesize = message.get("filesize", 0)
            category = message.get("category", "file")
            media_id = message.get("media_id")
            timestamp = self._format_time(message.get("timestamp"))
            
            # Format file size
            size_str = self._format_filesize(filesize)
            
            if username == self.username:
                print(f"[{timestamp}] You uploaded {category}: {filename} ({size_str}) [ID: {media_id}]")
            else:
                print(f"[{timestamp}] {username} sent {category}: {filename} ({size_str}) [ID: {media_id}]")
        
        elif msg_type == "MEDIA_DOWNLOAD_RESPONSE":
            self._handle_download_chunk(message)
        
        else:
            print(f"[INFO] Unknown message type: {msg_type}")
    
    def _format_time(self, timestamp: Optional[str]) -> str:
        """
        Format timestamp for display.
        
        Args:
            timestamp: ISO 8601 timestamp string
            
        Returns:
            Formatted time string (HH:MM:SS)
        """
        if not timestamp:
            return datetime.now().strftime('%H:%M:%S')
        
        try:
            dt = datetime.fromisoformat(timestamp)
            return dt.strftime('%H:%M:%S')
        except:
            return datetime.now().strftime('%H:%M:%S')
    
    def _leave(self):
        """Leave the chat"""
        if self.running:
            print("\n[INFO] Leaving chat...")
            
            leave_msg = {
                "type": "LEAVE",
                "username": self.username,
                "timestamp": datetime.now().isoformat()
            }
            
            try:
                self._send_message(leave_msg)
            except:
                pass
        
        self.running = False
    
    def _calculate_checksum(self, filepath: str) -> str:
        """Calculate SHA256 checksum of file"""
        sha256 = hashlib.sha256()
        with open(filepath, 'rb') as f:
            while True:
                data = f.read(65536)
                if not data:
                    break
                sha256.update(data)
        return sha256.hexdigest()
    
    def _format_filesize(self, size: int) -> str:
        """Format file size in human-readable format"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"
    
    def _upload_file(self, filepath: str):
        """
        Upload a file to the server.
        
        Args:
            filepath: Path to file to upload
        """
        # Check if file exists
        if not os.path.exists(filepath):
            print(f"[ERROR] File not found: {filepath}")
            return
        
        if not os.path.isfile(filepath):
            print(f"[ERROR] Not a file: {filepath}")
            return
        
        # Get file info
        filename = os.path.basename(filepath)
        filesize = os.path.getsize(filepath)
        
        # Check file size
        max_size = 10 * 1024 * 1024  # 10MB
        if filesize > max_size:
            print(f"[ERROR] File too large (max {self._format_filesize(max_size)})")
            return
        
        # Determine file type
        _, ext = os.path.splitext(filename)
        ext = ext.lower()
        
        mime_types = {
            '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png',
            '.gif': 'image/gif', '.webp': 'image/webp',
            '.mp4': 'video/mp4', '.mov': 'video/quicktime', '.avi': 'video/x-msvideo',
            '.pdf': 'application/pdf', '.txt': 'text/plain', '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            '.zip': 'application/zip', '.tar': 'application/x-tar', '.gz': 'application/gzip'
        }
        
        filetype = mime_types.get(ext, 'application/octet-stream')
        
        print(f"[INFO] Uploading: {filename} ({self._format_filesize(filesize)})")
        
        # Calculate checksum
        print("[INFO] Calculating checksum...")
        checksum = self._calculate_checksum(filepath)
        
        # Send upload request
        request_msg = {
            "type": "MEDIA_UPLOAD_REQUEST",
            "username": self.username,
            "filename": filename,
            "filesize": filesize,
            "filetype": filetype,
            "checksum": checksum,
            "timestamp": datetime.now().isoformat()
        }
        
        try:
            self._send_message(request_msg)
            
            # Wait for approval (simple implementation - look for it in receive thread)
            # In a real implementation, we'd use proper synchronization
            import time
            time.sleep(0.5)
            
            # Read and send file in chunks
            print("[INFO] Sending file...")
            with open(filepath, 'rb') as f:
                sequence = 0
                sent_bytes = 0
                
                while True:
                    chunk = f.read(self.chunk_size)
                    if not chunk:
                        break
                    
                    # Encode chunk as base64
                    data = base64.b64encode(chunk).decode('utf-8')
                    
                    # Send chunk (we need upload_id from approval, using placeholder)
                    # This is simplified - proper implementation would wait for approval
                    chunk_msg = {
                        "type": "MEDIA_CHUNK",
                        "upload_id": "pending",  # Would be replaced with actual ID
                        "sequence": sequence,
                        "data": data,
                        "timestamp": datetime.now().isoformat()
                    }
                    
                    # Store upload_id from approval (simplified)
                    if not hasattr(self, '_current_upload_id'):
                        # Wait a bit more for approval
                        time.sleep(0.2)
                        if hasattr(self, '_current_upload_id'):
                            chunk_msg["upload_id"] = self._current_upload_id
                    else:
                        chunk_msg["upload_id"] = self._current_upload_id
                    
                    self._send_message(chunk_msg)
                    
                    sequence += 1
                    sent_bytes += len(chunk)
                    
                    # Show progress
                    progress = (sent_bytes / filesize * 100)
                    print(f"\r[INFO] Progress: {progress:.1f}% ({self._format_filesize(sent_bytes)}/{self._format_filesize(filesize)})", end='', flush=True)
                
                print()  # New line after progress
                
                # Send completion message
                complete_msg = {
                    "type": "MEDIA_COMPLETE",
                    "upload_id": getattr(self, '_current_upload_id', 'pending'),
                    "timestamp": datetime.now().isoformat()
                }
                self._send_message(complete_msg)
                
                print("[INFO] Upload complete")
                
                # Clean up
                if hasattr(self, '_current_upload_id'):
                    delattr(self, '_current_upload_id')
        
        except Exception as e:
            print(f"\n[ERROR] Upload failed: {e}")
    
    def _download_file(self, media_id: str):
        """
        Download a file from the server.
        
        Args:
            media_id: Media ID to download
        """
        print(f"[INFO] Requesting download: {media_id}")
        
        # Initialize download session
        self.active_downloads[media_id] = {
            'chunks': {},
            'filename': None,
            'filesize': 0,
            'received_bytes': 0
        }
        
        # Send download request
        request_msg = {
            "type": "MEDIA_DOWNLOAD_REQUEST",
            "media_id": media_id,
            "username": self.username,
            "timestamp": datetime.now().isoformat()
        }
        
        try:
            self._send_message(request_msg)
        except Exception as e:
            print(f"[ERROR] Download request failed: {e}")
            del self.active_downloads[media_id]
    
    def _handle_download_chunk(self, message: dict):
        """Handle incoming download chunk"""
        media_id = message.get("media_id")
        sequence = message.get("sequence")
        data = message.get("data")
        filename = message.get("filename")
        filesize = message.get("filesize", 0)
        complete = message.get("complete", False)
        
        if media_id not in self.active_downloads:
            # Start new download session
            self.active_downloads[media_id] = {
                'chunks': {},
                'filename': filename,
                'filesize': filesize,
                'received_bytes': 0
            }
        
        session = self.active_downloads[media_id]
        
        # Update session info
        if filename:
            session['filename'] = filename
        if filesize:
            session['filesize'] = filesize
        
        # Check for completion
        if complete or sequence == -1:
            # Reassemble file
            self._reassemble_download(media_id)
            return
        
        # Store chunk
        try:
            chunk_data = base64.b64decode(data)
            session['chunks'][sequence] = chunk_data
            session['received_bytes'] += len(chunk_data)
            
            # Show progress
            if session['filesize'] > 0:
                progress = (session['received_bytes'] / session['filesize'] * 100)
                print(f"\r[INFO] Downloading: {progress:.1f}% ({self._format_filesize(session['received_bytes'])}/{self._format_filesize(session['filesize'])})", end='', flush=True)
        
        except Exception as e:
            print(f"\n[ERROR] Failed to process chunk: {e}")
    
    def _reassemble_download(self, media_id: str):
        """Reassemble downloaded file from chunks"""
        if media_id not in self.active_downloads:
            return
        
        session = self.active_downloads.pop(media_id)
        filename = session.get('filename', f'download_{media_id}')
        
        # Create unique filename if exists
        output_path = os.path.join(self.downloads_dir, filename)
        base, ext = os.path.splitext(output_path)
        counter = 1
        while os.path.exists(output_path):
            output_path = f"{base}_{counter}{ext}"
            counter += 1
        
        try:
            # Write chunks in order
            with open(output_path, 'wb') as f:
                for seq in sorted(session['chunks'].keys()):
                    f.write(session['chunks'][seq])
            
            print(f"\n[INFO] Download complete: {output_path}")
        
        except Exception as e:
            print(f"\n[ERROR] Failed to save file: {e}")
    
    def run(self):
        """Run the chat client"""
        # Connect to server
        if not self.connect():
            return
        
        # Join with username
        if not self.join():
            self.socket.close()
            return
        
        self.running = True
        
        # Start receive thread
        receive_thread = threading.Thread(target=self._receive_thread, daemon=True)
        receive_thread.start()
        
        # Run send thread in main thread
        print("\nChat started. Type messages and press Enter to send.")
        print("Commands:")
        print("  /quit - Exit the chat")
        print("  /upload <filepath> - Upload a file")
        print("  /download <media_id> - Download a file")
        print()
        
        try:
            self._send_thread()
        except KeyboardInterrupt:
            print("\n[INFO] Interrupted")
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Clean up resources"""
        self.running = False
        
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
        
        print("[INFO] Disconnected from server")


def main():
    """Main entry point"""
    print("=" * 50)
    print("TCP Chat Client")
    print("=" * 50)
    
    # Get server details
    if len(sys.argv) >= 2:
        host = sys.argv[1]
    else:
        host = input("Server host [localhost]: ").strip() or "localhost"
    
    if len(sys.argv) >= 3:
        port = int(sys.argv[2])
    else:
        port_input = input("Server port [5555]: ").strip()
        port = int(port_input) if port_input else 5555
    
    print()
    
    # Create and run client
    client = ChatClient(host, port)
    client.run()


if __name__ == "__main__":
    main()
