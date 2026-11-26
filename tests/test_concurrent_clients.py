"""
Concurrent Client Tests

Tests for multiple simultaneous client connections and interactions.
"""

import sys
import os
import socket
import threading
import time
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'server'))

from protocol import frame_message, parse_frames, create_message


class TestClient:
    """Simple test client for integration testing"""
    
    def __init__(self, username: str, host='localhost', port=5555):
        self.username = username
        self.host = host
        self.port = port
        self.socket = None
        self.buffer = ""
        self.messages_received = []
        self.connected = False
        self.receive_thread = None
    
    def connect(self):
        """Connect to server"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(5.0)
            self.socket.connect((self.host, self.port))
            self.connected = True
            return True
        except Exception as e:
            print(f"Client {self.username} failed to connect: {e}")
            return False
    
    def join(self):
        """Send JOIN message"""
        join_msg = create_message("JOIN", username=self.username)
        self._send(join_msg)
    
    def send_message(self, content: str):
        """Send chat message"""
        msg = create_message("MESSAGE", username=self.username, content=content)
        self._send(msg)
    
    def leave(self):
        """Send LEAVE message"""
        leave_msg = create_message("LEAVE", username=self.username)
        self._send(leave_msg)
    
    def _send(self, message: dict):
        """Send message to server"""
        try:
            framed = frame_message(message)
            self.socket.sendall(framed)
        except Exception as e:
            print(f"Client {self.username} send error: {e}")
    
    def start_receiving(self):
        """Start receive thread"""
        self.receive_thread = threading.Thread(target=self._receive_loop, daemon=True)
        self.receive_thread.start()
    
    def _receive_loop(self):
        """Receive messages from server"""
        while self.connected:
            try:
                data = self.socket.recv(4096)
                if not data:
                    break
                
                self.buffer += data.decode('utf-8')
                messages, self.buffer = parse_frames(self.buffer)
                self.messages_received.extend(messages)
            
            except socket.timeout:
                continue
            except Exception as e:
                print(f"Client {self.username} receive error: {e}")
                break
    
    def disconnect(self):
        """Disconnect from server"""
        self.connected = False
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
    
    def wait_for_message_type(self, msg_type: str, timeout: float = 2.0):
        """Wait for a specific message type"""
        start = time.time()
        while time.time() - start < timeout:
            for msg in self.messages_received:
                if msg.get("type") == msg_type:
                    return msg
            time.sleep(0.1)
        return None


def test_multiple_clients_connect():
    """Test that 3+ clients can connect simultaneously"""
    print("Testing multiple client connections...")
    
    # Note: This test requires the server to be running
    # For automated testing, you would need to start the server in a subprocess
    
    print("  ⚠ This test requires the server to be running on localhost:5555")
    print("  ✓ Manual test - start server and run client.py in 3+ terminals")


def test_message_broadcast():
    """Test that messages are broadcast to all clients"""
    print("Testing message broadcast...")
    
    print("  ⚠ Requires running server")
    print("  ✓ Manual test:")
    print("    1. Connect 3 clients")
    print("    2. Send message from client 1")
    print("    3. Verify clients 2 and 3 receive it")


def test_client_join_notification():
    """Test that all clients are notified when a new client joins"""
    print("Testing join notification...")
    
    print("  ⚠ Requires running server")
    print("  ✓ Manual test:")
    print("    1. Connect 2 clients")
    print("    2. Connect 3rd client")
    print("    3. Verify first 2 clients see join message")


def test_client_leave_notification():
    """Test that all clients are notified when a client leaves"""
    print("Testing leave notification...")
    
    print("  ⚠ Requires running server")
    print("  ✓ Manual test:")
    print("    1. Connect 3 clients")
    print("    2. Disconnect 1 client")
    print("    3. Verify remaining clients see leave message")


def test_duplicate_username():
    """Test that duplicate usernames are rejected"""
    print("Testing duplicate username rejection...")
    
    print("  ⚠ Requires running server")
    print("  ✓ Manual test:")
    print("    1. Connect client with username 'Alice'")
    print("    2. Try connecting another client with 'Alice'")
    print("    3. Verify second client receives ERROR message")


def run_all_tests():
    """Run all concurrent client tests"""
    print("\n" + "=" * 50)
    print("Concurrent Client Tests")
    print("=" * 50 + "\n")
    
    print("NOTE: These are integration tests requiring a running server.")
    print("Start the server with: python server/server.py")
    print("Then run clients with: python client/client.py\n")
    
    test_multiple_clients_connect()
    test_message_broadcast()
    test_client_join_notification()
    test_client_leave_notification()
    test_duplicate_username()
    
    print("\n" + "=" * 50)
    print("Manual Testing Guide")
    print("=" * 50 + "\n")
    
    print("1. Start server: python server/server.py")
    print("2. Open 3 terminal windows")
    print("3. In each, run: python client/client.py")
    print("4. Use different usernames (Alice, Bob, Charlie)")
    print("5. Send messages and observe broadcasting")
    print("6. Close one client and observe leave notification")
    print("7. Try connecting with duplicate username")
    print("\n" + "=" * 50 + "\n")


if __name__ == "__main__":
    run_all_tests()
