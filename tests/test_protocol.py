"""
Protocol Validation Tests

Tests for the message protocol utilities including validation,
framing, and parsing functionality.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'server'))

from protocol import (
    create_message, frame_message, parse_frames,
    validate_username, validate_message_content, validate_message,
    sanitize_content
)


def test_create_message():
    """Test message creation"""
    print("Testing message creation...")
    
    # Test JOIN message
    join = create_message("JOIN", username="Alice")
    assert join["type"] == "JOIN"
    assert join["username"] == "Alice"
    assert "timestamp" in join
    
    # Test MESSAGE
    msg = create_message("MESSAGE", username="Bob", content="Hello")
    assert msg["type"] == "MESSAGE"
    assert msg["content"] == "Hello"
    
    print("  ✓ Message creation works")


def test_frame_message():
    """Test message framing"""
    print("Testing message framing...")
    
    msg = {"type": "MESSAGE", "content": "test"}
    framed = frame_message(msg)
    
    assert framed.endswith(b'\n')
    assert b'"type"' in framed
    assert b'"MESSAGE"' in framed
    
    print("  ✓ Message framing works")


def test_parse_frames():
    """Test frame parsing"""
    print("Testing frame parsing...")
    
    # Test single complete message
    buffer = '{"type": "MESSAGE", "content": "test"}\n'
    messages, remaining = parse_frames(buffer)
    assert len(messages) == 1
    assert messages[0]["type"] == "MESSAGE"
    assert remaining == ""
    
    # Test partial message
    buffer = '{"type": "MESSAGE", "con'
    messages, remaining = parse_frames(buffer)
    assert len(messages) == 0
    assert remaining == '{"type": "MESSAGE", "con'
    
    # Test multiple messages
    buffer = '{"type": "JOIN", "username": "Alice"}\n{"type": "MESSAGE", "content": "hi"}\n'
    messages, remaining = parse_frames(buffer)
    assert len(messages) == 2
    assert messages[0]["type"] == "JOIN"
    assert messages[1]["type"] == "MESSAGE"
    
    # Test message split across receives
    buffer1 = '{"type": "MESSAGE",'
    messages, remaining = parse_frames(buffer1)
    assert len(messages) == 0
    
    buffer2 = remaining + ' "content": "test"}\n'
    messages, remaining = parse_frames(buffer2)
    assert len(messages) == 1
    assert messages[0]["content"] == "test"
    
    print("  ✓ Frame parsing works")


def test_validate_username():
    """Test username validation"""
    print("Testing username validation...")
    
    # Valid usernames
    valid_names = ["Alice", "Bob123", "user_name", "test-user", "a"]
    for name in valid_names:
        is_valid, error = validate_username(name)
        assert is_valid, f"{name} should be valid but got: {error}"
    
    # Invalid usernames
    invalid_names = [
        ("", "empty"),
        ("a" * 25, "too long"),
        ("alice bob", "space"),
        ("alice@home", "invalid char"),
        ("admin", "reserved"),
        ("server", "reserved"),
    ]
    
    for name, reason in invalid_names:
        is_valid, error = validate_username(name)
        assert not is_valid, f"{name} should be invalid ({reason})"
    
    print("  ✓ Username validation works")


def test_validate_message_content():
    """Test message content validation"""
    print("Testing message content validation...")
    
    # Valid content
    is_valid, error = validate_message_content("Hello world!")
    assert is_valid
    
    is_valid, error = validate_message_content("a" * 1000)
    assert is_valid
    
    # Invalid content
    is_valid, error = validate_message_content("")
    assert not is_valid
    
    is_valid, error = validate_message_content("a" * 1001)
    assert not is_valid
    
    print("  ✓ Message content validation works")


def test_validate_message():
    """Test complete message validation"""
    print("Testing message validation...")
    
    # Valid messages
    valid_messages = [
        {"type": "JOIN", "username": "Alice"},
        {"type": "MESSAGE", "username": "Bob", "content": "Hello"},
        {"type": "LEAVE", "username": "Charlie"},
        {"type": "ERROR", "message": "Something went wrong"},
        {"type": "USER_LIST", "users": ["Alice", "Bob"]},
    ]
    
    for msg in valid_messages:
        is_valid, error = validate_message(msg)
        assert is_valid, f"Message should be valid but got: {error}"
    
    # Invalid messages
    invalid_messages = [
        ({"username": "Alice"}, "missing type"),
        ({"type": "INVALID"}, "invalid type"),
        ({"type": "JOIN"}, "missing username"),
        ({"type": "MESSAGE", "username": "Bob"}, "missing content"),
        ({"type": "ERROR"}, "missing message"),
        ({"type": "USER_LIST"}, "missing users"),
    ]
    
    for msg, reason in invalid_messages:
        is_valid, error = validate_message(msg)
        assert not is_valid, f"Message should be invalid ({reason})"
    
    print("  ✓ Message validation works")


def test_sanitize_content():
    """Test content sanitization"""
    print("Testing content sanitization...")
    
    # Regular content unchanged
    assert sanitize_content("Hello world") == "Hello world"
    
    # Control characters removed (except \n and \t)
    text_with_controls = "Hello\x00\x01\x02 world"
    assert sanitize_content(text_with_controls) == "Hello world"
    
    # Newlines and tabs preserved
    text = "Hello\nWorld\tTest"
    assert sanitize_content(text) == "Hello\nWorld\tTest"
    
    print("  ✓ Content sanitization works")


def run_all_tests():
    """Run all protocol tests"""
    print("\n" + "=" * 50)
    print("Protocol Tests")
    print("=" * 50 + "\n")
    
    try:
        test_create_message()
        test_frame_message()
        test_parse_frames()
        test_validate_username()
        test_validate_message_content()
        test_validate_message()
        test_sanitize_content()
        
        print("\n" + "=" * 50)
        print("✓ All protocol tests passed!")
        print("=" * 50 + "\n")
        return True
    
    except AssertionError as e:
        print(f"\n✗ Test failed: {e}\n")
        return False
    
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}\n")
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
