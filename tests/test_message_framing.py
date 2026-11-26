"""
Message Framing Tests

Tests for TCP message framing edge cases including partial messages,
multiple messages in one buffer, and large messages.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'server'))

from protocol import frame_message, parse_frames, create_message


def test_single_message():
    """Test parsing single complete message"""
    print("Testing single complete message...")
    
    msg = create_message("MESSAGE", username="Alice", content="Hello")
    framed = frame_message(msg).decode('utf-8')
    
    messages, remaining = parse_frames(framed)
    
    assert len(messages) == 1
    assert messages[0]["type"] == "MESSAGE"
    assert messages[0]["username"] == "Alice"
    assert remaining == ""
    
    print("  ✓ Single message parsed correctly")


def test_partial_message():
    """Test handling partial message"""
    print("Testing partial message...")
    
    msg = create_message("MESSAGE", username="Bob", content="Test")
    framed = frame_message(msg).decode('utf-8')
    
    # Split message in half
    mid = len(framed) // 2
    part1 = framed[:mid]
    part2 = framed[mid:]
    
    # First part should return no messages
    messages, remaining = parse_frames(part1)
    assert len(messages) == 0
    assert remaining == part1
    
    # Complete message with second part
    messages, remaining = parse_frames(remaining + part2)
    assert len(messages) == 1
    assert messages[0]["content"] == "Test"
    assert remaining == ""
    
    print("  ✓ Partial message handled correctly")


def test_multiple_messages():
    """Test multiple messages in single buffer"""
    print("Testing multiple messages...")
    
    msg1 = create_message("JOIN", username="Alice")
    msg2 = create_message("MESSAGE", username="Alice", content="Hi")
    msg3 = create_message("LEAVE", username="Alice")
    
    # Combine three messages
    buffer = (
        frame_message(msg1).decode('utf-8') +
        frame_message(msg2).decode('utf-8') +
        frame_message(msg3).decode('utf-8')
    )
    
    messages, remaining = parse_frames(buffer)
    
    assert len(messages) == 3
    assert messages[0]["type"] == "JOIN"
    assert messages[1]["type"] == "MESSAGE"
    assert messages[2]["type"] == "LEAVE"
    assert remaining == ""
    
    print("  ✓ Multiple messages parsed correctly")


def test_mixed_complete_and_partial():
    """Test buffer with complete messages and partial message"""
    print("Testing mixed complete and partial...")
    
    msg1 = create_message("JOIN", username="Alice")
    msg2 = create_message("MESSAGE", username="Alice", content="Hello")
    
    framed1 = frame_message(msg1).decode('utf-8')
    framed2 = frame_message(msg2).decode('utf-8')
    
    # One complete message + partial second message
    buffer = framed1 + framed2[:20]
    
    messages, remaining = parse_frames(buffer)
    
    assert len(messages) == 1
    assert messages[0]["type"] == "JOIN"
    assert len(remaining) > 0
    assert remaining == framed2[:20]
    
    # Complete the partial message
    messages, remaining = parse_frames(remaining + framed2[20:])
    assert len(messages) == 1
    assert messages[0]["type"] == "MESSAGE"
    
    print("  ✓ Mixed complete/partial handled correctly")


def test_empty_lines():
    """Test handling empty lines"""
    print("Testing empty lines...")
    
    msg = create_message("MESSAGE", username="Test", content="Hi")
    buffer = "\n\n" + frame_message(msg).decode('utf-8') + "\n\n"
    
    messages, remaining = parse_frames(buffer)
    
    assert len(messages) == 1
    assert messages[0]["content"] == "Hi"
    
    print("  ✓ Empty lines handled correctly")


def test_large_message():
    """Test large message handling"""
    print("Testing large message...")
    
    # Create message with max content length
    large_content = "X" * 1000
    msg = create_message("MESSAGE", username="Bob", content=large_content)
    framed = frame_message(msg).decode('utf-8')
    
    messages, remaining = parse_frames(framed)
    
    assert len(messages) == 1
    assert len(messages[0]["content"]) == 1000
    assert messages[0]["content"] == large_content
    
    print("  ✓ Large message handled correctly")


def test_simulated_tcp_receive():
    """Simulate realistic TCP receive with chunked data"""
    print("Testing simulated TCP receive...")
    
    # Create several messages
    messages_to_send = [
        create_message("JOIN", username="Alice"),
        create_message("MESSAGE", username="Alice", content="Hello everyone!"),
        create_message("MESSAGE", username="Bob", content="Hi Alice!"),
        create_message("LEAVE", username="Bob"),
    ]
    
    # Frame all messages
    full_data = ''.join(frame_message(msg).decode('utf-8') for msg in messages_to_send)
    
    # Simulate TCP chunking - split into random-ish chunks
    chunk_sizes = [30, 50, 40, 60, 30, len(full_data) - 210]
    chunks = []
    pos = 0
    for size in chunk_sizes:
        if pos >= len(full_data):
            break
        chunks.append(full_data[pos:pos+size])
        pos += size
    
    # Process chunks as they would arrive
    buffer = ""
    all_received = []
    
    for chunk in chunks:
        buffer += chunk
        messages, buffer = parse_frames(buffer)
        all_received.extend(messages)
    
    # Verify all messages received
    assert len(all_received) == 4
    assert all_received[0]["type"] == "JOIN"
    assert all_received[1]["type"] == "MESSAGE"
    assert all_received[2]["type"] == "MESSAGE"
    assert all_received[3]["type"] == "LEAVE"
    
    print("  ✓ Simulated TCP receive handled correctly")


def test_malformed_json():
    """Test handling malformed JSON"""
    print("Testing malformed JSON...")
    
    buffer = '{invalid json}\n{"type": "MESSAGE", "username": "Alice", "content": "Valid"}\n'
    
    messages, remaining = parse_frames(buffer)
    
    # Should parse the valid message, skip the invalid one
    assert len(messages) == 1
    assert messages[0]["type"] == "MESSAGE"
    assert remaining == ""
    
    print("  ✓ Malformed JSON handled gracefully")


def run_all_tests():
    """Run all message framing tests"""
    print("\n" + "=" * 50)
    print("Message Framing Tests")
    print("=" * 50 + "\n")
    
    try:
        test_single_message()
        test_partial_message()
        test_multiple_messages()
        test_mixed_complete_and_partial()
        test_empty_lines()
        test_large_message()
        test_simulated_tcp_receive()
        test_malformed_json()
        
        print("\n" + "=" * 50)
        print("✓ All message framing tests passed!")
        print("=" * 50 + "\n")
        return True
    
    except AssertionError as e:
        print(f"\n✗ Test failed: {e}\n")
        import traceback
        traceback.print_exc()
        return False
    
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}\n")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
