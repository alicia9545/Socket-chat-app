"""
Client Connection Handler

Manages individual client connections in separate threads.
Handles receiving messages, parsing with buffer management, and cleanup.
"""

import socket
import threading
from typing import Optional, Callable, Dict, Any

from protocol import parse_frames, validate_message, frame_message, create_message, sanitize_content
from logger import Logger


class ClientHandler:
    """
    Handles a single client connection in a dedicated thread.
    
    Responsibilities:
    - Receive data from client socket
    - Handle message framing (partial/multiple messages)
    - Validate and process messages
    - Clean up on disconnection
    """
    
    def __init__(self, client_socket: socket.socket, address: tuple, 
                 on_message: Callable[[Dict[str, Any], 'ClientHandler'], None],
                 on_disconnect: Callable[['ClientHandler'], None],
                 logger: Logger):
        """
        Initialize client handler.
        
        Args:
            client_socket: Connected client socket
            address: Client address tuple (ip, port)
            on_message: Callback for received messages (message, handler)
            on_disconnect: Callback for disconnection (handler)
            logger: Logger instance
        """
        self.socket = client_socket
        self.address = address
        self.on_message = on_message
        self.on_disconnect = on_disconnect
        self.logger = logger
        
        self.username: Optional[str] = None
        self.buffer = ""  # Accumulator for incomplete messages
        self.running = False
        self.thread: Optional[threading.Thread] = None
    
    def start(self):
        """Start the client handler thread"""
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        self.logger.info(f"Client handler started for {self.address}")
    
    def _run(self):
        """Main receive loop (runs in separate thread)"""
        try:
            while self.running:
                # Receive data from client
                data = self.socket.recv(4096)
                
                if not data:
                    # Client closed connection gracefully
                    self.logger.info(f"Client {self.address} closed connection")
                    break
                
                # Decode and add to buffer
                try:
                    self.buffer += data.decode('utf-8')
                except UnicodeDecodeError as e:
                    self.logger.error(f"Unicode decode error from {self.address}: {e}")
                    continue
                
                # Parse complete messages from buffer
                messages, self.buffer = parse_frames(self.buffer)
                
                # Process each complete message
                for message in messages:
                    self._handle_message(message)
        
        except socket.timeout:
            self.logger.warning(f"Socket timeout for client {self.address}")
        
        except socket.error as e:
            self.logger.error(f"Socket error for client {self.address}: {e}")
        
        except Exception as e:
            self.logger.error(f"Unexpected error handling client {self.address}: {e}")
        
        finally:
            self._cleanup()
    
    def _handle_message(self, message: Dict[str, Any]):
        """
        Process a received message.
        
        Args:
            message: Parsed message dictionary
        """
        # Validate message structure
        is_valid, error = validate_message(message)
        if not is_valid:
            self.logger.warning(f"Invalid message from {self.address}: {error}")
            self.send_error(error)
            return
        
        # Sanitize content if present
        if "content" in message:
            message["content"] = sanitize_content(message["content"])
        
        # Call server callback
        try:
            self.on_message(message, self)
        except Exception as e:
            self.logger.error(f"Error processing message from {self.address}: {e}")
    
    def send_message(self, message: Dict[str, Any]) -> bool:
        """
        Send a message to this client.
        
        Args:
            message: Message dictionary to send
            
        Returns:
            True if sent successfully, False otherwise
        """
        try:
            framed = frame_message(message)
            self.socket.sendall(framed)
            return True
        except socket.error as e:
            self.logger.error(f"Failed to send to {self.address}: {e}")
            return False
    
    def send_error(self, error_msg: str):
        """
        Send an error message to the client.
        
        Args:
            error_msg: Error message text
        """
        error = create_message("ERROR", message=error_msg)
        self.send_message(error)
    
    def stop(self):
        """Stop the client handler"""
        self.running = False
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
    
    def _cleanup(self):
        """Clean up resources and notify server"""
        self.running = False
        
        # Close socket
        try:
            self.socket.close()
        except:
            pass
        
        # Notify server of disconnection
        if self.on_disconnect:
            try:
                self.on_disconnect(self)
            except Exception as e:
                self.logger.error(f"Error in disconnect callback: {e}")
        
        self.logger.info(f"Client handler cleaned up for {self.address}")
    
    def __str__(self):
        """String representation"""
        username_str = self.username if self.username else "Unknown"
        return f"Client({username_str}@{self.address})"
