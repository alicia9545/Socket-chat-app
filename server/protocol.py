"""
Message Protocol Utilities

This module provides utilities for the newline-delimited JSON protocol used
in the TCP chat application. It handles message creation, validation, 
serialization, and parsing.
"""

import json
import re
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any


# Protocol constants
MESSAGE_TYPES = [
    "JOIN", "MESSAGE", "LEAVE", "ERROR", "USER_LIST",
    "MEDIA_UPLOAD_REQUEST", "MEDIA_UPLOAD_APPROVE", "MEDIA_CHUNK",
    "MEDIA_COMPLETE", "MEDIA_MESSAGE", "MEDIA_DOWNLOAD_REQUEST",
    "MEDIA_DOWNLOAD_RESPONSE"
]
USERNAME_PATTERN = re.compile(r'^[a-zA-Z0-9_-]+$')
USERNAME_MIN_LENGTH = 1
USERNAME_MAX_LENGTH = 20
MESSAGE_MAX_LENGTH = 1000
RESERVED_USERNAMES = {"server", "admin", "system"}


class ProtocolError(Exception):
    """Raised when protocol validation fails"""
    pass


def get_timestamp() -> str:
    """Generate ISO 8601 timestamp for messages"""
    return datetime.now().isoformat()


def create_message(msg_type: str, **kwargs) -> Dict[str, Any]:
    """
    Create a protocol message with the specified type and fields.
    
    Args:
        msg_type: Message type (JOIN, MESSAGE, LEAVE, ERROR, USER_LIST)
        **kwargs: Additional message fields
        
    Returns:
        Dictionary representing the message
        
    Raises:
        ProtocolError: If message type is invalid
    """
    if msg_type not in MESSAGE_TYPES:
        raise ProtocolError(f"Invalid message type: {msg_type}")
    
    message = {
        "type": msg_type,
        "timestamp": kwargs.pop("timestamp", get_timestamp())
    }
    message.update(kwargs)
    
    return message


def frame_message(message: Dict[str, Any]) -> bytes:
    """
    Convert message dictionary to newline-delimited JSON bytes.
    
    Args:
        message: Message dictionary
        
    Returns:
        UTF-8 encoded JSON with newline delimiter
    """
    json_str = json.dumps(message)
    return (json_str + '\n').encode('utf-8')


def parse_frames(buffer: str) -> Tuple[List[Dict[str, Any]], str]:
    """
    Parse newline-delimited JSON messages from buffer.
    
    This handles the core message framing logic:
    - Splits buffer on newlines
    - Parses each complete JSON object
    - Returns remaining incomplete data
    
    Args:
        buffer: Accumulated received data as string
        
    Returns:
        Tuple of (list of parsed messages, remaining buffer data)
    """
    messages = []
    remaining = buffer
    
    while '\n' in remaining:
        line, remaining = remaining.split('\n', 1)
        
        if line.strip():  # Skip empty lines
            try:
                message = json.loads(line)
                messages.append(message)
            except json.JSONDecodeError as e:
                # Log error but continue processing
                print(f"[ERROR] Failed to parse JSON: {e}")
                continue
    
    return messages, remaining


def validate_username(username: str) -> Tuple[bool, Optional[str]]:
    """
    Validate username according to protocol rules.
    
    Rules:
    - Length: 1-20 characters
    - Characters: alphanumeric, underscore, hyphen only
    - Not reserved: cannot be 'server', 'admin', 'system'
    
    Args:
        username: Username to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not username:
        return False, "Username cannot be empty"
    
    if len(username) < USERNAME_MIN_LENGTH:
        return False, f"Username too short (minimum {USERNAME_MIN_LENGTH} character)"
    
    if len(username) > USERNAME_MAX_LENGTH:
        return False, f"Username too long (maximum {USERNAME_MAX_LENGTH} characters)"
    
    if not USERNAME_PATTERN.match(username):
        return False, "Username can only contain letters, numbers, underscores, and hyphens"
    
    if username.lower() in RESERVED_USERNAMES:
        return False, f"Username '{username}' is reserved"
    
    return True, None


def validate_message_content(content: str) -> Tuple[bool, Optional[str]]:
    """
    Validate message content according to protocol rules.
    
    Rules:
    - Length: 1-1000 characters
    - Content: any printable characters
    
    Args:
        content: Message content to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not content:
        return False, "Message cannot be empty"
    
    if len(content) > MESSAGE_MAX_LENGTH:
        return False, f"Message too long (maximum {MESSAGE_MAX_LENGTH} characters)"
    
    return True, None


def sanitize_content(content: str) -> str:
    """
    Remove control characters from message content.
    
    Preserves newlines and tabs but removes other control characters.
    
    Args:
        content: Raw message content
        
    Returns:
        Sanitized content
    """
    # Remove control characters except newline and tab
    return ''.join(char for char in content if ord(char) >= 32 or char in '\n\t')


def validate_message(message: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """
    Validate a complete protocol message.
    
    Checks:
    - Required 'type' field exists
    - Message type is valid
    - Type-specific required fields present
    
    Args:
        message: Message dictionary to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    # Check type field exists
    if "type" not in message:
        return False, "Missing required field: type"
    
    msg_type = message["type"]
    
    # Check valid type
    if msg_type not in MESSAGE_TYPES:
        return False, f"Unknown message type: {msg_type}"
    
    # Type-specific validation
    if msg_type == "JOIN":
        if "username" not in message:
            return False, "JOIN message missing username"
        is_valid, error = validate_username(message["username"])
        if not is_valid:
            return False, error
    
    elif msg_type == "MESSAGE":
        if "username" not in message:
            return False, "MESSAGE missing username"
        if "content" not in message:
            return False, "MESSAGE missing content"
        is_valid, error = validate_message_content(message["content"])
        if not is_valid:
            return False, error
    
    elif msg_type == "LEAVE":
        if "username" not in message:
            return False, "LEAVE message missing username"
    
    elif msg_type == "ERROR":
        if "message" not in message:
            return False, "ERROR message missing message field"
    
    elif msg_type == "USER_LIST":
        if "users" not in message:
            return False, "USER_LIST missing users field"
        if not isinstance(message["users"], list):
            return False, "USER_LIST users field must be a list"
    
    return True, None


def validate_file_extension(filename: str, allowed_extensions: set) -> Tuple[bool, Optional[str]]:
    """
    Validate file extension against whitelist.
    
    Args:
        filename: File name to validate
        allowed_extensions: Set of allowed extensions (e.g., {'.jpg', '.png'})
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not filename:
        return False, "Filename cannot be empty"
    
    # Get file extension
    import os
    _, ext = os.path.splitext(filename)
    ext = ext.lower()
    
    if not ext:
        return False, "File has no extension"
    
    if ext not in allowed_extensions:
        return False, f"File type '{ext}' is not allowed"
    
    return True, None


def validate_media_upload_request(message: dict, allowed_extensions: set, max_size: int) -> Tuple[bool, Optional[str]]:
    """
    Validate a MEDIA_UPLOAD_REQUEST message.
    
    Args:
        message: Message dictionary to validate
        allowed_extensions: Set of allowed file extensions
        max_size: Maximum file size in bytes
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    # Check required fields
    required_fields = ["username", "filename", "filesize", "filetype"]
    for field in required_fields:
        if field not in message:
            return False, f"MEDIA_UPLOAD_REQUEST missing required field: {field}"
    
    # Validate filename
    is_valid, error = validate_file_extension(message["filename"], allowed_extensions)
    if not is_valid:
        return False, error
    
    # Validate file size
    filesize = message.get("filesize", 0)
    if not isinstance(filesize, int) or filesize <= 0:
        return False, "Invalid file size"
    
    if filesize > max_size:
        return False, f"File too large (max {max_size} bytes)"
    
    return True, None


def validate_media_chunk(message: dict) -> Tuple[bool, Optional[str]]:
    """
    Validate a MEDIA_CHUNK message.
    
    Args:
        message: Message dictionary to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    required_fields = ["upload_id", "sequence", "data"]
    for field in required_fields:
        if field not in message:
            return False, f"MEDIA_CHUNK missing required field: {field}"
    
    # Validate sequence number
    sequence = message.get("sequence")
    if not isinstance(sequence, int) or sequence < 0:
        return False, "Invalid sequence number"
    
    # Validate data is string
    if not isinstance(message.get("data"), str):
        return False, "Invalid chunk data"
    
    return True, None


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename to prevent directory traversal and other attacks.
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename (basename only)
    """
    import os
    # Get basename only (removes path components)
    safe_name = os.path.basename(filename)
    
    # Remove any remaining problematic characters
    # Allow alphanumeric, dots, hyphens, underscores
    safe_chars = []
    for char in safe_name:
        if char.isalnum() or char in '.-_':
            safe_chars.append(char)
        else:
            safe_chars.append('_')
    
    return ''.join(safe_chars)


# Example usage and testing
if __name__ == "__main__":
    print("=== Protocol Utilities Demo ===\n")
    
    # Create messages
    print("1. Creating messages:")
    join_msg = create_message("JOIN", username="Alice")
    print(f"JOIN: {join_msg}")
    
    chat_msg = create_message("MESSAGE", username="Alice", content="Hello!")
    print(f"MESSAGE: {chat_msg}")
    
    leave_msg = create_message("LEAVE", username="Alice")
    print(f"LEAVE: {leave_msg}")
    
    # Frame messages
    print("\n2. Framing messages:")
    framed = frame_message(chat_msg)
    print(f"Framed: {framed}")
    
    # Parse frames
    print("\n3. Parsing frames:")
    buffer = framed.decode('utf-8')
    messages, remaining = parse_frames(buffer)
    print(f"Parsed: {messages}")
    print(f"Remaining: '{remaining}'")
    
    # Test partial message
    print("\n4. Testing partial message handling:")
    partial = '{"type": "MESSAGE", "usern'
    messages, remaining = parse_frames(partial)
    print(f"Parsed from partial: {messages}")
    print(f"Remaining buffer: '{remaining}'")
    
    # Complete the message
    partial = remaining + 'ame": "Bob", "content": "Hi"}\n'
    messages, remaining = parse_frames(partial)
    print(f"After completion: {messages}")
    
    # Test multiple messages in one buffer
    print("\n5. Testing multiple messages:")
    multi = frame_message(join_msg).decode('utf-8') + frame_message(chat_msg).decode('utf-8')
    messages, remaining = parse_frames(multi)
    print(f"Parsed {len(messages)} messages: {[m['type'] for m in messages]}")
    
    # Validate username
    print("\n6. Username validation:")
    test_usernames = ["Alice", "Bob123", "user_name", "a", "toolongusernamehere123", "alice bob", "admin"]
    for username in test_usernames:
        is_valid, error = validate_username(username)
        status = "✓" if is_valid else "✗"
        print(f"{status} '{username}': {error if error else 'Valid'}")
    
    # Validate message
    print("\n7. Message validation:")
    test_messages = [
        {"type": "MESSAGE", "username": "Alice", "content": "Hello"},
        {"type": "MESSAGE", "username": "Alice"},  # Missing content
        {"type": "INVALID"},  # Invalid type
        {"username": "Alice"},  # Missing type
    ]
    for msg in test_messages:
        is_valid, error = validate_message(msg)
        status = "✓" if is_valid else "✗"
        print(f"{status} {msg}: {error if error else 'Valid'}")
    
    print("\n=== Demo Complete ===")
