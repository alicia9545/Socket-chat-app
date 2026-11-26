"""
TCP Chat Client

Client application for connecting to the TCP chat server.
Uses separate threads for sending and receiving messages.
"""

import socket
import sys
import threading
import json
from datetime import datetime
from typing import Optional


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
        print("Commands: /quit to exit\n")
        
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
