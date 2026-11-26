"""
Server Tests

Unit tests for server functionality including user management,
message handling, and error cases.
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'server'))

from protocol import validate_username, validate_message, validate_message_content
from config import Config


def test_config_loading():
    """Test configuration loads correctly"""
    print("Testing configuration...")
    
    assert Config.HOST is not None
    assert Config.PORT > 0
    assert Config.MAX_CLIENTS > 0
    assert Config.BUFFER_SIZE > 0
    
    print(f"  ✓ Config loaded: {Config.HOST}:{Config.PORT}")


def test_username_validation():
    """Test username validation rules"""
    print("Testing username validation...")
    
    # Valid usernames
    valid, _ = validate_username("Alice")
    assert valid
    
    valid, _ = validate_username("user_123")
    assert valid
    
    # Invalid usernames
    valid, _ = validate_username("")
    assert not valid
    
    valid, _ = validate_username("a" * 25)
    assert not valid
    
    valid, _ = validate_username("admin")
    assert not valid
    
    valid, _ = validate_username("user name")
    assert not valid
    
    print("  ✓ Username validation works correctly")


def test_message_validation():
    """Test message validation"""
    print("Testing message validation...")
    
    # Valid message
    msg = {
        "type": "MESSAGE",
        "username": "Alice",
        "content": "Hello world"
    }
    valid, _ = validate_message(msg)
    assert valid
    
    # Missing fields
    msg = {"type": "MESSAGE", "username": "Alice"}
    valid, _ = validate_message(msg)
    assert not valid
    
    # Invalid type
    msg = {"type": "INVALID", "username": "Alice"}
    valid, _ = validate_message(msg)
    assert not valid
    
    print("  ✓ Message validation works correctly")


def test_message_content_limits():
    """Test message content length limits"""
    print("Testing message content limits...")
    
    # Valid content
    valid, _ = validate_message_content("Hello")
    assert valid
    
    valid, _ = validate_message_content("a" * 1000)
    assert valid
    
    # Too long
    valid, _ = validate_message_content("a" * 1001)
    assert not valid
    
    # Empty
    valid, _ = validate_message_content("")
    assert not valid
    
    print("  ✓ Message content limits enforced")


def test_server_lifecycle():
    """Test server start/stop (manual verification)"""
    print("Testing server lifecycle...")
    
    print("  ⚠ Manual test:")
    print("    1. Run: python server/server.py")
    print("    2. Verify 'Server started' message")
    print("    3. Press Ctrl+C")
    print("    4. Verify 'Shutting down' message")
    print("  ✓ Manual verification required")


def run_all_tests():
    """Run all server tests"""
    print("\n" + "=" * 50)
    print("Server Tests")
    print("=" * 50 + "\n")
    
    try:
        test_config_loading()
        test_username_validation()
        test_message_validation()
        test_message_content_limits()
        test_server_lifecycle()
        
        print("\n" + "=" * 50)
        print("✓ All server tests passed!")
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
