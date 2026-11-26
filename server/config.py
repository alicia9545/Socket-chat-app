"""
Server Configuration

Centralized configuration for the TCP chat server.
Configuration can be overridden by environment variables for deployment flexibility.
"""

import os


class Config:
    """Server configuration with environment variable support"""
    
    # Network settings
    HOST = os.getenv('CHAT_HOST', '0.0.0.0')  # Listen on all interfaces
    PORT = int(os.getenv('CHAT_PORT', 5555))
    
    # Connection settings
    MAX_CLIENTS = int(os.getenv('CHAT_MAX_CLIENTS', 10))
    BUFFER_SIZE = int(os.getenv('CHAT_BUFFER_SIZE', 4096))
    SOCKET_TIMEOUT = float(os.getenv('CHAT_SOCKET_TIMEOUT', 300.0))  # 5 minutes
    
    # Message limits (from protocol)
    MESSAGE_MAX_LENGTH = int(os.getenv('CHAT_MESSAGE_MAX_LENGTH', 1000))
    USERNAME_MAX_LENGTH = int(os.getenv('CHAT_USERNAME_MAX_LENGTH', 20))
    
    # Logging settings
    LOG_LEVEL = os.getenv('CHAT_LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('CHAT_LOG_FILE', 'server.log')
    LOG_TO_FILE = os.getenv('CHAT_LOG_TO_FILE', 'false').lower() == 'true'
    
    # Server info
    SERVER_NAME = os.getenv('CHAT_SERVER_NAME', 'TCP Chat Server')
    SERVER_VERSION = '1.0.0'
    
    @classmethod
    def display(cls):
        """Display current configuration"""
        print(f"{cls.SERVER_NAME} v{cls.SERVER_VERSION}")
        print("=" * 50)
        print(f"Host: {cls.HOST}")
        print(f"Port: {cls.PORT}")
        print(f"Max Clients: {cls.MAX_CLIENTS}")
        print(f"Buffer Size: {cls.BUFFER_SIZE} bytes")
        print(f"Socket Timeout: {cls.SOCKET_TIMEOUT} seconds")
        print(f"Log Level: {cls.LOG_LEVEL}")
        if cls.LOG_TO_FILE:
            print(f"Log File: {cls.LOG_FILE}")
        print("=" * 50)


# Example usage
if __name__ == "__main__":
    print("=== Server Configuration ===\n")
    Config.display()
    
    print("\nEnvironment Variables:")
    print("Set these to override defaults:")
    print("  CHAT_HOST - Server host/IP address")
    print("  CHAT_PORT - Server port number")
    print("  CHAT_MAX_CLIENTS - Maximum concurrent clients")
    print("  CHAT_BUFFER_SIZE - TCP receive buffer size")
    print("  CHAT_SOCKET_TIMEOUT - Socket timeout in seconds")
    print("  CHAT_LOG_LEVEL - Logging level (DEBUG, INFO, WARNING, ERROR)")
    print("  CHAT_LOG_FILE - Log file path")
    print("  CHAT_LOG_TO_FILE - Enable file logging (true/false)")
