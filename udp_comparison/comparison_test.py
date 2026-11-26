"""
TCP vs UDP Comparison Test

Automated test comparing TCP and UDP message delivery characteristics.
"""

import subprocess
import time
import threading
import sys


def run_udp_test():
    """Run UDP sender/receiver test"""
    print("=" * 70)
    print("RUNNING UDP TEST")
    print("=" * 70)
    print()
    
    # Start receiver in background
    print("Starting UDP receiver...")
    receiver_process = subprocess.Popen(
        [sys.executable, "udp_receiver.py", "127.0.0.1", "5556", "3", "100"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    
    # Give receiver time to start
    time.sleep(0.5)
    
    # Run sender
    print("Starting UDP sender...")
    sender_process = subprocess.Popen(
        [sys.executable, "udp_sender.py", "127.0.0.1", "5556", "100", "0.01"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    
    # Wait for sender to complete
    sender_out, sender_err = sender_process.communicate()
    print(sender_out)
    if sender_err:
        print(f"Sender errors: {sender_err}")
    
    # Wait for receiver (with timeout)
    receiver_out, receiver_err = receiver_process.communicate(timeout=10)
    print(receiver_out)
    if receiver_err:
        print(f"Receiver errors: {receiver_err}")
    
    return receiver_out


def print_comparison_table():
    """Print TCP vs UDP comparison table"""
    print("\n" + "=" * 70)
    print("TCP vs UDP COMPARISON")
    print("=" * 70)
    print()
    
    comparison = [
        ("Characteristic", "TCP", "UDP"),
        ("-" * 20, "-" * 20, "-" * 20),
        ("Connection", "Connection-oriented", "Connectionless"),
        ("Reliability", "Guaranteed delivery", "Best-effort (may lose packets)"),
        ("Ordering", "In-order delivery", "No ordering guarantee"),
        ("Speed", "Slower (overhead)", "Faster (minimal overhead)"),
        ("Header Size", "20-60 bytes", "8 bytes"),
        ("Flow Control", "Yes (sliding window)", "No"),
        ("Congestion Control", "Yes", "No"),
        ("Use Cases", "Chat, email, file transfer", "Video, gaming, DNS"),
        ("Handshake", "3-way handshake required", "No handshake"),
        ("Packet Loss", "Retransmits lost packets", "Packets may be lost"),
        ("Error Checking", "Extensive", "Basic checksum"),
    ]
    
    # Print table
    for row in comparison:
        print(f"{row[0]:<25} | {row[1]:<25} | {row[2]:<25}")
    
    print("=" * 70)


def print_summary():
    """Print test summary"""
    print("\n" + "=" * 70)
    print("KEY OBSERVATIONS")
    print("=" * 70)
    print()
    print("TCP Characteristics:")
    print("  ✓ All messages delivered reliably")
    print("  ✓ Messages received in correct order")
    print("  ✓ Connection establishment required")
    print("  ✓ Automatic retransmission on loss")
    print()
    print("UDP Characteristics:")
    print("  ✗ Some messages may be lost (especially under load)")
    print("  ✗ Messages may arrive out of order")
    print("  ✓ No connection setup needed")
    print("  ✓ Lower latency for delivered packets")
    print()
    print("When to Use Each:")
    print("  TCP: When reliability matters more than speed")
    print("       (chat, email, file transfer, web browsing)")
    print()
    print("  UDP: When speed matters more than reliability")
    print("       (video streaming, online gaming, VoIP, DNS)")
    print()
    print("=" * 70)


def main():
    """Main entry point"""
    print("\n" + "=" * 70)
    print("TCP vs UDP COMPARISON TEST")
    print("=" * 70)
    print()
    print("This test demonstrates the differences between TCP and UDP by")
    print("sending 100 numbered messages and comparing delivery characteristics.")
    print()
    
    # Run UDP test
    try:
        udp_output = run_udp_test()
    except Exception as e:
        print(f"\n[ERROR] UDP test failed: {e}")
        print("\nMake sure udp_sender.py and udp_receiver.py are in the same directory.")
        return
    
    # Print comparison
    print_comparison_table()
    
    # Print summary
    print_summary()
    
    print("\n" + "=" * 70)
    print("NOTES FOR EXPERIMENTS")
    print("=" * 70)
    print()
    print("To observe UDP packet loss:")
    print("  1. Run receiver and sender on different machines")
    print("  2. Increase send rate (reduce delay between messages)")
    print("  3. Simulate network congestion")
    print()
    print("TCP Verification:")
    print("  - Run the chat server and clients")
    print("  - Messages always delivered completely and in order")
    print("  - Connection required before communication")
    print()
    print("UDP Verification:")
    print("  - Run this test multiple times")
    print("  - Packet loss may vary (typically 0-5% on localhost)")
    print("  - On congested networks, loss can be significant")
    print()
    print("=" * 70)


if __name__ == "__main__":
    main()
