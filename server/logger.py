"""
Logging Utilities

Provides structured logging for the chat server with timestamps,
log levels, and optional file output.
"""

import sys
from datetime import datetime
from typing import Optional
from enum import Enum


class LogLevel(Enum):
    """Log level enumeration"""
    DEBUG = 0
    INFO = 1
    WARNING = 2
    ERROR = 3
    CRITICAL = 4


class Logger:
    """
    Simple structured logger for chat server.
    
    Provides timestamped logging with configurable levels and
    optional file output.
    """
    
    def __init__(self, name: str = "Server", log_file: Optional[str] = None, 
                 level: LogLevel = LogLevel.INFO):
        """
        Initialize logger.
        
        Args:
            name: Logger name (typically component name)
            log_file: Optional file path for log output
            level: Minimum log level to output
        """
        self.name = name
        self.log_file = log_file
        self.level = level
        self.file_handle = None
        
        if log_file:
            try:
                self.file_handle = open(log_file, 'a', encoding='utf-8')
            except IOError as e:
                print(f"[ERROR] Failed to open log file {log_file}: {e}", file=sys.stderr)
    
    def _format_message(self, level: LogLevel, message: str) -> str:
        """Format log message with timestamp and level"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        return f"[{timestamp}] {level.name}: [{self.name}] {message}"
    
    def _log(self, level: LogLevel, message: str):
        """Internal logging method"""
        if level.value < self.level.value:
            return
        
        formatted = self._format_message(level, message)
        
        # Always print to console
        if level.value >= LogLevel.ERROR.value:
            print(formatted, file=sys.stderr)
        else:
            print(formatted)
        
        # Write to file if configured
        if self.file_handle:
            self.file_handle.write(formatted + '\n')
            self.file_handle.flush()
    
    def debug(self, message: str):
        """Log debug message"""
        self._log(LogLevel.DEBUG, message)
    
    def info(self, message: str):
        """Log info message"""
        self._log(LogLevel.INFO, message)
    
    def warning(self, message: str):
        """Log warning message"""
        self._log(LogLevel.WARNING, message)
    
    def error(self, message: str):
        """Log error message"""
        self._log(LogLevel.ERROR, message)
    
    def critical(self, message: str):
        """Log critical message"""
        self._log(LogLevel.CRITICAL, message)
    
    def close(self):
        """Close log file if open"""
        if self.file_handle:
            self.file_handle.close()
            self.file_handle = None
    
    def __del__(self):
        """Cleanup on destruction"""
        self.close()


# Example usage
if __name__ == "__main__":
    print("=== Logger Demo ===\n")
    
    # Create logger
    logger = Logger("Demo", level=LogLevel.DEBUG)
    
    # Test all log levels
    logger.debug("This is a debug message")
    logger.info("Server starting on port 5555")
    logger.warning("Connection limit approaching")
    logger.error("Failed to send message to client")
    logger.critical("Server shutdown due to critical error")
    
    print("\n=== File Logging Demo ===\n")
    
    # Create logger with file output
    file_logger = Logger("FileDemo", log_file="demo.log", level=LogLevel.INFO)
    file_logger.info("This message goes to both console and file")
    file_logger.debug("This debug message is filtered out (level too low)")
    file_logger.error("This error goes to both console and file")
    file_logger.close()
    
    print("\nCheck 'demo.log' for file output")
    
    # Read and display log file
    try:
        with open("demo.log", 'r') as f:
            print("\nLog file contents:")
            print(f.read())
    except FileNotFoundError:
        pass
