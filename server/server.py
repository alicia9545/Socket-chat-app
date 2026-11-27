"""
TCP Chat Server

Main server implementation with concurrent client handling, user management,
and message broadcasting.
"""

import socket
import signal
import sys
from threading import Lock
from typing import Dict, Optional

from config import Config
from logger import Logger, LogLevel
from client_handler import ClientHandler
from protocol import create_message, validate_username, validate_media_upload_request, validate_media_chunk
from media_handler import MediaHandler


class ChatServer:
    """
    Multi-client TCP chat server.
    
    Features:
    - Accepts multiple concurrent client connections
    - Thread-per-client architecture
    - User registration and management
    - Message broadcasting to all connected clients
    - Graceful shutdown handling
    """
    
    def __init__(self):
        """Initialize the chat server"""
        # Configure logging
        log_level_map = {
            'DEBUG': LogLevel.DEBUG,
            'INFO': LogLevel.INFO,
            'WARNING': LogLevel.WARNING,
            'ERROR': LogLevel.ERROR,
            'CRITICAL': LogLevel.CRITICAL
        }
        log_level = log_level_map.get(Config.LOG_LEVEL, LogLevel.INFO)
        log_file = Config.LOG_FILE if Config.LOG_TO_FILE else None
        
        self.logger = Logger("Server", log_file=log_file, level=log_level)
        
        # Server state
        self.server_socket: Optional[socket.socket] = None
        self.clients: Dict[str, ClientHandler] = {}  # username -> handler
        self.clients_lock = Lock()  # Thread-safe access to clients dict
        self.running = False
        
        # Initialize media handler
        self.media_handler = MediaHandler()
        self.logger.info("Media handler initialized")
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals (Ctrl+C, SIGTERM)"""
        self.logger.info("Shutdown signal received")
        self.shutdown()
        sys.exit(0)
    
    def start(self):
        """Start the chat server"""
        try:
            # Create TCP socket
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            
            # Allow address reuse (important for quick restarts)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            
            # Bind to address and port
            self.server_socket.bind((Config.HOST, Config.PORT))
            
            # Listen for connections
            self.server_socket.listen(Config.MAX_CLIENTS)
            
            self.running = True
            
            self.logger.info(f"Server started on {Config.HOST}:{Config.PORT}")
            self.logger.info(f"Maximum clients: {Config.MAX_CLIENTS}")
            self.logger.info("Waiting for connections...")
            
            # Accept loop
            self._accept_loop()
        
        except socket.error as e:
            self.logger.critical(f"Failed to start server: {e}")
            sys.exit(1)
        
        except Exception as e:
            self.logger.critical(f"Unexpected error: {e}")
            sys.exit(1)
    
    def _accept_loop(self):
        """Main accept loop - handles incoming connections"""
        while self.running:
            try:
                # Accept new connection
                client_socket, address = self.server_socket.accept()
                
                self.logger.info(f"New connection from {address}")
                
                # Check if server is full
                with self.clients_lock:
                    if len(self.clients) >= Config.MAX_CLIENTS:
                        self.logger.warning(f"Server full, rejecting {address}")
                        error_msg = create_message("ERROR", message="Server is full")
                        try:
                            from protocol import frame_message
                            client_socket.sendall(frame_message(error_msg))
                        except:
                            pass
                        client_socket.close()
                        continue
                
                # Set socket timeout
                client_socket.settimeout(Config.SOCKET_TIMEOUT)
                
                # Create client handler
                handler = ClientHandler(
                    client_socket,
                    address,
                    on_message=self._handle_client_message,
                    on_disconnect=self._handle_client_disconnect,
                    logger=self.logger
                )
                
                # Start handler thread
                handler.start()
            
            except socket.error as e:
                if self.running:  # Only log if not shutting down
                    self.logger.error(f"Accept error: {e}")
            
            except Exception as e:
                self.logger.error(f"Unexpected error in accept loop: {e}")
    
    def _handle_client_message(self, message: dict, handler: ClientHandler):
        """
        Process message from a client.
        
        Args:
            message: Parsed message dictionary
            handler: ClientHandler that received the message
        """
        msg_type = message.get("type")
        
        if msg_type == "JOIN":
            self._handle_join(message, handler)
        
        elif msg_type == "MESSAGE":
            self._handle_chat_message(message, handler)
        
        elif msg_type == "LEAVE":
            self._handle_leave(handler)
        
        elif msg_type == "MEDIA_UPLOAD_REQUEST":
            self._handle_media_upload_request(message, handler)
        
        elif msg_type == "MEDIA_CHUNK":
            self._handle_media_chunk(message, handler)
        
        elif msg_type == "MEDIA_COMPLETE":
            self._handle_media_complete(message, handler)
        
        elif msg_type == "MEDIA_DOWNLOAD_REQUEST":
            self._handle_media_download_request(message, handler)
        
        else:
            self.logger.warning(f"Unhandled message type: {msg_type}")
    
    def _handle_join(self, message: dict, handler: ClientHandler):
        """
        Handle user join request.
        
        Args:
            message: JOIN message
            handler: ClientHandler requesting join
        """
        username = message.get("username")
        
        # Validate username
        is_valid, error = validate_username(username)
        if not is_valid:
            handler.send_error(error)
            return
        
        # Check if username already taken
        with self.clients_lock:
            if username in self.clients:
                handler.send_error("Username already taken")
                return
            
            # Register user
            handler.username = username
            self.clients[username] = handler
        
        self.logger.info(f"User '{username}' joined from {handler.address}")
        
        # Send user list to new user
        user_list = self._get_user_list()
        user_list_msg = create_message("USER_LIST", users=user_list, count=len(user_list))
        handler.send_message(user_list_msg)
        
        # Broadcast join to all clients
        join_msg = create_message("JOIN", username=username)
        self.broadcast(join_msg)
    
    def _handle_chat_message(self, message: dict, handler: ClientHandler):
        """
        Handle chat message from client.
        
        Args:
            message: MESSAGE message
            handler: ClientHandler that sent the message
        """
        # Ensure user has joined
        if not handler.username:
            handler.send_error("Must join before sending messages")
            return
        
        # Ensure username matches
        if message.get("username") != handler.username:
            handler.send_error("Username mismatch")
            return
        
        self.logger.info(f"Message from {handler.username}: {message.get('content', '')[:50]}")
        
        # Broadcast message to all clients
        self.broadcast(message)
    
    def _handle_leave(self, handler: ClientHandler):
        """
        Handle user leave request.
        
        Args:
            handler: ClientHandler that is leaving
        """
        if handler.username:
            self.logger.info(f"User '{handler.username}' left")
            
            # Remove from clients
            with self.clients_lock:
                self.clients.pop(handler.username, None)
            
            # Broadcast leave to remaining clients
            leave_msg = create_message("LEAVE", username=handler.username)
            self.broadcast(leave_msg, exclude=handler)
        
        handler.stop()
    
    def _handle_client_disconnect(self, handler: ClientHandler):
        """
        Handle unexpected client disconnection.
        
        Args:
            handler: ClientHandler that disconnected
        """
        if handler.username:
            self.logger.info(f"User '{handler.username}' disconnected unexpectedly")
            
            # Remove from clients
            with self.clients_lock:
                self.clients.pop(handler.username, None)
            
            # Notify other clients
            leave_msg = create_message("LEAVE", username=handler.username)
            self.broadcast(leave_msg, exclude=handler)
    
    def broadcast(self, message: dict, exclude: Optional[ClientHandler] = None):
        """
        Broadcast message to all connected clients.
        
        Args:
            message: Message dictionary to broadcast
            exclude: Optional ClientHandler to exclude from broadcast
        """
        with self.clients_lock:
            for username, handler in list(self.clients.items()):
                if handler != exclude:
                    success = handler.send_message(message)
                    if not success:
                        self.logger.warning(f"Failed to send to {username}")
    
    def _get_user_list(self) -> list:
        """Get list of connected usernames"""
        with self.clients_lock:
            return list(self.clients.keys())
    
    def _handle_media_upload_request(self, message: dict, handler: ClientHandler):
        """
        Handle media upload request.
        
        Args:
            message: MEDIA_UPLOAD_REQUEST message
            handler: ClientHandler requesting upload
        """
        # Ensure user has joined
        if not handler.username:
            handler.send_error("Must join before uploading files")
            return
        
        # Validate request
        is_valid, error = validate_media_upload_request(
            message, 
            Config.ALLOWED_EXTENSIONS,
            Config.MAX_FILE_SIZE
        )
        if not is_valid:
            handler.send_error(error)
            return
        
        # Start upload session
        success, upload_id, media_id = self.media_handler.start_upload(
            username=handler.username,
            filename=message.get('filename'),
            filesize=message.get('filesize'),
            filetype=message.get('filetype'),
            checksum=message.get('checksum')
        )
        
        if success:
            self.logger.info(f"Upload started: {upload_id} by {handler.username}")
            # Send approval
            approve_msg = create_message(
                "MEDIA_UPLOAD_APPROVE",
                upload_id=upload_id,
                media_id=media_id
            )
            handler.send_message(approve_msg)
        else:
            handler.send_error(upload_id)  # upload_id contains error message on failure
    
    def _handle_media_chunk(self, message: dict, handler: ClientHandler):
        """
        Handle media chunk upload.
        
        Args:
            message: MEDIA_CHUNK message
            handler: ClientHandler sending chunk
        """
        # Ensure user has joined
        if not handler.username:
            handler.send_error("Must join before uploading")
            return
        
        # Validate chunk message
        is_valid, error = validate_media_chunk(message)
        if not is_valid:
            handler.send_error(error)
            return
        
        # Receive chunk
        upload_id = message.get('upload_id')
        sequence = message.get('sequence')
        data = message.get('data')
        
        success, error = self.media_handler.receive_chunk(upload_id, sequence, data)
        
        if not success:
            handler.send_error(f"Chunk upload failed: {error}")
            self.media_handler.cancel_upload(upload_id)
    
    def _handle_media_complete(self, message: dict, handler: ClientHandler):
        """
        Handle upload completion.
        
        Args:
            message: MEDIA_COMPLETE message
            handler: ClientHandler completing upload
        """
        # Ensure user has joined
        if not handler.username:
            handler.send_error("Must join before uploading")
            return
        
        upload_id = message.get('upload_id')
        if not upload_id:
            handler.send_error("Missing upload_id")
            return
        
        # Complete upload
        success, result, filepath = self.media_handler.complete_upload(upload_id)
        
        if success:
            media_id = result
            media_info = self.media_handler.get_media_info(media_id)
            
            self.logger.info(f"Upload completed: {media_id} by {handler.username}")
            
            # Send success confirmation to uploader
            confirm_msg = create_message(
                "MEDIA_MESSAGE",
                media_id=media_id,
                username=handler.username,
                filename=media_info['original_filename'],
                filesize=media_info['filesize'],
                filetype=media_info['filetype'],
                category=media_info['category']
            )
            handler.send_message(confirm_msg)
            
            # Broadcast media availability to all clients
            self.broadcast(confirm_msg)
        else:
            handler.send_error(f"Upload failed: {result}")
    
    def _handle_media_download_request(self, message: dict, handler: ClientHandler):
        """
        Handle media download request.
        
        Args:
            message: MEDIA_DOWNLOAD_REQUEST message
            handler: ClientHandler requesting download
        """
        # Ensure user has joined
        if not handler.username:
            handler.send_error("Must join before downloading")
            return
        
        media_id = message.get('media_id')
        if not media_id:
            handler.send_error("Missing media_id")
            return
        
        # Prepare download
        download_info = self.media_handler.prepare_download(media_id)
        if not download_info:
            handler.send_error(f"Media not found: {media_id}")
            return
        
        filepath, filesize, filename = download_info
        
        self.logger.info(f"Download started: {media_id} by {handler.username}")
        
        # Send file in chunks
        try:
            total_chunks = 0
            for sequence, data in self.media_handler.read_file_chunks(filepath, Config.CHUNK_SIZE):
                chunk_msg = create_message(
                    "MEDIA_DOWNLOAD_RESPONSE",
                    media_id=media_id,
                    sequence=sequence,
                    data=data,
                    filename=filename,
                    filesize=filesize
                )
                handler.send_message(chunk_msg)
                total_chunks += 1
            
            # Send completion marker (empty chunk with sequence -1)
            complete_msg = create_message(
                "MEDIA_DOWNLOAD_RESPONSE",
                media_id=media_id,
                sequence=-1,
                data="",
                filename=filename,
                filesize=filesize,
                complete=True
            )
            handler.send_message(complete_msg)
            
            self.logger.info(f"Download completed: {media_id} ({total_chunks} chunks)")
        
        except Exception as e:
            self.logger.error(f"Download error: {e}")
            handler.send_error(f"Download failed: {e}")
    
    def shutdown(self):
        """Shutdown the server gracefully"""
        self.logger.info("Shutting down server...")
        self.running = False
        
        # Disconnect all clients
        with self.clients_lock:
            for username, handler in list(self.clients.items()):
                try:
                    handler.stop()
                except:
                    pass
            self.clients.clear()
        
        # Close server socket
        if self.server_socket:
            try:
                self.server_socket.close()
            except:
                pass
        
        self.logger.info("Server shut down")


def main():
    """Main entry point"""
    print(f"\n{Config.SERVER_NAME} v{Config.SERVER_VERSION}")
    print("=" * 50)
    print(f"Host: {Config.HOST}:{Config.PORT}")
    print(f"Max Clients: {Config.MAX_CLIENTS}")
    print("=" * 50)
    print("\nPress Ctrl+C to stop\n")
    
    server = ChatServer()
    server.start()


if __name__ == "__main__":
    main()
