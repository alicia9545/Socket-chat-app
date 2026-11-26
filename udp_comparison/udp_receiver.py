"""
UDP Message Receiver

Receives UDP messages and tracks statistics for comparison with TCP.
Demonstrates packet loss and ordering issues with UDP.
"""

import socket
import json
import time
import sys
from datetime import datetime
from typing import Dict, List


class UDPReceiver:
    """UDP message receiver with statistics tracking"""
    
    def __init__(self, host: str = '0.0.0.0', port: int = 5556):
        """
        Initialize UDP receiver.
        
        Args:
            host: Listen address (0.0.0.0 for all interfaces)
            port: Listen port
        """
        self.host = host
        self.port = port
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.bind((host, port))
        
        # Statistics
        self.received_count = 0
        self.sequences: List[int] = []
        self.latencies: List[float] = []
        self.start_time = None
        self.end_time = None
    
    def receive_messages(self, timeout: float = 5.0):
        """
        Receive UDP messages until timeout.
        
        Args:
            timeout: Seconds to wait without receiving before stopping
        """
        print(f"Listening for UDP messages on {self.host}:{self.port}")
        print(f"Timeout: {timeout}s\n")
        
        self.socket.settimeout(timeout)
        
        while True:
            try:
                # Receive datagram
                data, address = self.socket.recvfrom(4096)
                
                if self.start_time is None:
                    self.start_time = time.time()
                
                self.end_time = time.time()
                
                # Parse message
                try:
                    message_str = data.decode('utf-8').strip()
                    message = json.loads(message_str)
                    
                    sequence = message.get("sequence")
                    timestamp_str = message.get("timestamp")
                    
                    # Track sequence
                    if sequence:
                        self.sequences.append(sequence)
                    
                    # Calculate latency
                    if timestamp_str:
                        try:
                            sent_time = datetime.fromisoformat(timestamp_str)
                            received_time = datetime.now()
                            latency = (received_time - sent_time).total_seconds() * 1000  # ms
                            self.latencies.append(latency)
                        except:
                            pass
                    
                    self.received_count += 1
                    
                    if self.received_count % 10 == 0:
                        print(f"Received {self.received_count} messages")
                
                except (json.JSONDecodeError, UnicodeDecodeError) as e:
                    print(f"[ERROR] Failed to parse message: {e}")
            
            except socket.timeout:
                print(f"\nTimeout reached ({timeout}s without receiving)")
                break
            
            except KeyboardInterrupt:
                print("\n\nInterrupted")
                break
    
    def print_statistics(self, expected_count: int = 100):
        """
        Print reception statistics.
        
        Args:
            expected_count: Expected number of messages (for loss calculation)
        """
        print("\n" + "=" * 50)
        print("UDP Reception Statistics")
        print("=" * 50)
        
        # Basic counts
        print(f"Messages received: {self.received_count}/{expected_count}")
        
        if expected_count > 0:
            loss_rate = ((expected_count - self.received_count) / expected_count) * 100
            print(f"Packet loss: {loss_rate:.1f}%")
        
        # Duration
        if self.start_time and self.end_time:
            duration = self.end_time - self.start_time
            print(f"Reception duration: {duration:.2f}s")
            if duration > 0:
                print(f"Average rate: {self.received_count/duration:.1f} msg/s")
        
        # Ordering analysis
        if self.sequences:
            self.sequences.sort()
            expected_sequences = set(range(1, expected_count + 1))
            received_sequences = set(self.sequences)
            missing = expected_sequences - received_sequences
            
            # Check for out-of-order delivery
            out_of_order = 0
            for i in range(1, len(self.sequences)):
                if self.sequences[i] < self.sequences[i-1]:
                    out_of_order += 1
            
            print(f"\nSequence analysis:")
            print(f"  Expected range: 1-{expected_count}")
            print(f"  Received range: {min(self.sequences)}-{max(self.sequences)}")
            print(f"  Missing sequences: {len(missing)}")
            if missing and len(missing) <= 10:
                print(f"  Missing: {sorted(missing)}")
            print(f"  Out of order: {out_of_order}")
        
        # Latency analysis
        if self.latencies:
            avg_latency = sum(self.latencies) / len(self.latencies)
            min_latency = min(self.latencies)
            max_latency = max(self.latencies)
            
            print(f"\nLatency (ms):")
            print(f"  Average: {avg_latency:.2f}")
            print(f"  Min: {min_latency:.2f}")
            print(f"  Max: {max_latency:.2f}")
        
        print("=" * 50)
    
    def close(self):
        """Close the socket"""
        self.socket.close()


def main():
    """Main entry point"""
    print("=" * 50)
    print("UDP Message Receiver")
    print("=" * 50)
    print()
    
    # Parse arguments
    host = sys.argv[1] if len(sys.argv) > 1 else '0.0.0.0'
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 5556
    timeout = float(sys.argv[3]) if len(sys.argv) > 3 else 5.0
    expected = int(sys.argv[4]) if len(sys.argv) > 4 else 100
    
    # Create receiver
    receiver = UDPReceiver(host, port)
    
    try:
        receiver.receive_messages(timeout)
    except KeyboardInterrupt:
        print("\n\nInterrupted")
    finally:
        receiver.print_statistics(expected)
        receiver.close()


if __name__ == "__main__":
    main()
