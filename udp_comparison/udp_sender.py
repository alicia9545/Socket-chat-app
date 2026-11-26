"""
UDP Message Sender

Sends numbered messages via UDP for comparison with TCP.
Demonstrates UDP's unreliable, connectionless nature.
"""

import socket
import json
import time
import sys
from datetime import datetime


class UDPSender:
    """UDP message sender for protocol comparison"""
    
    def __init__(self, host: str = 'localhost', port: int = 5556):
        """
        Initialize UDP sender.
        
        Args:
            host: Target hostname or IP
            port: Target port number
        """
        self.host = host
        self.port = port
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    
    def send_messages(self, count: int = 100, delay: float = 0.01):
        """
        Send numbered messages via UDP.
        
        Args:
            count: Number of messages to send
            delay: Delay between messages in seconds
        """
        print(f"Sending {count} UDP messages to {self.host}:{self.port}")
        print(f"Delay: {delay}s between messages\n")
        
        start_time = time.time()
        
        for i in range(1, count + 1):
            message = {
                "sequence": i,
                "timestamp": datetime.now().isoformat(),
                "content": f"UDP message number {i}"
            }
            
            # Serialize and send
            data = (json.dumps(message) + '\n').encode('utf-8')
            self.socket.sendto(data, (self.host, self.port))
            
            if i % 10 == 0:
                print(f"Sent {i}/{count} messages")
            
            time.sleep(delay)
        
        end_time = time.time()
        duration = end_time - start_time
        
        print(f"\n{count} messages sent in {duration:.2f}s")
        print(f"Average rate: {count/duration:.1f} msg/s")
    
    def close(self):
        """Close the socket"""
        self.socket.close()


def main():
    """Main entry point"""
    print("=" * 50)
    print("UDP Message Sender")
    print("=" * 50)
    print()
    
    # Parse arguments
    host = sys.argv[1] if len(sys.argv) > 1 else 'localhost'
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 5556
    count = int(sys.argv[3]) if len(sys.argv) > 3 else 100
    delay = float(sys.argv[4]) if len(sys.argv) > 4 else 0.01
    
    # Create sender and send messages
    sender = UDPSender(host, port)
    
    try:
        sender.send_messages(count, delay)
    except KeyboardInterrupt:
        print("\n\nInterrupted")
    finally:
        sender.close()
    
    print("\nDone!")


if __name__ == "__main__":
    main()
