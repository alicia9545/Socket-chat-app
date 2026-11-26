# Network Experiments Guide

This document outlines experiments to demonstrate TCP/UDP behavior, network performance, and protocol characteristics for academic analysis.

## Experiment 1: TCP vs UDP Reliability

### Objective
Demonstrate that TCP guarantees delivery while UDP may lose packets.

### Setup
1. Start UDP receiver:
   ```bash
   python udp_comparison/udp_receiver.py 127.0.0.1 5556 5 100
   ```

2. Start UDP sender:
   ```bash
   python udp_comparison/udp_sender.py 127.0.0.1 5556 100 0.01
   ```

3. Run comparison test:
   ```bash
   python udp_comparison/comparison_test.py
   ```

### Procedure
1. Run test on localhost (ideal conditions)
2. Record packet loss percentage
3. Run test over network with simulated loss
4. Compare results

### Expected Results
- **Localhost**: 0% UDP packet loss (ideal conditions)
- **With 10% simulated loss**: UDP loses ~10% packets, TCP loses 0%

### Analysis Questions
1. Why does TCP not lose packets even with network loss?
2. What is the cost of TCP's reliability (latency, overhead)?
3. When would UDP be preferable despite unreliability?

---

## Experiment 2: Message Framing with TCP

### Objective
Demonstrate that TCP is stream-oriented and requires explicit message boundaries.

### Setup
1. Start server with debug logging
2. Connect client
3. Modify client to send messages rapidly without delay

### Procedure

**Test A: Multiple messages in one send**
```python
# In client.py, send multiple messages at once
socket.sendall('{"type":"MESSAGE","username":"Alice","content":"Msg1"}\n{"type":"MESSAGE","username":"Alice","content":"Msg2"}\n'.encode())
```

**Test B: Split message across sends**
```python
# Send partial message
socket.send('{"type":"MESSAGE","username":"Alice"'.encode())
time.sleep(0.1)
socket.send(',"content":"Hello"}\n'.encode())
```

### Expected Results
- Test A: Both messages received and processed separately
- Test B: Partial messages buffered, complete message processed after second send

### Analysis
1. What would happen without newline delimiters?
2. How does the buffer management handle these cases?
3. Why is message framing necessary for application protocols over TCP?

---

## Experiment 3: Latency Impact

### Objective
Measure how network latency affects chat responsiveness.

### Setup (Linux/Mac)
```bash
# Add 50ms latency
sudo tc qdisc add dev lo root netem delay 50ms

# Increase to 100ms
sudo tc qdisc change dev lo root netem delay 100ms

# Increase to 500ms
sudo tc qdisc change dev lo root netem delay 500ms

# Remove
sudo tc qdisc del dev lo root
```

### Procedure
1. Start server and two clients
2. Record baseline latency (no simulation)
3. Add 50ms latency, send messages, observe delay
4. Increase to 100ms, repeat
5. Increase to 500ms, repeat
6. Use Wireshark to verify RTT

### Measurements
| Latency Added | Observed Message Delay | Wireshark RTT |
|---------------|------------------------|---------------|
| 0ms (baseline) | | |
| 50ms | | |
| 100ms | | |
| 500ms | | |

### Expected Results
- Each added latency doubles (50ms each direction = 100ms RTT)
- Message delay = RTT for send + RTT for broadcast
- User experience degrades significantly above 200ms

### Analysis
1. How does latency affect real-time chat?
2. What latency is acceptable for interactive communication?
3. How could you optimize the application for high-latency networks?

---

## Experiment 4: Packet Loss and TCP Retransmission

### Objective
Observe TCP automatic retransmission on packet loss.

### Setup (Linux)
```bash
# Add 10% packet loss
sudo tc qdisc add dev lo root netem loss 10%
```

Start Wireshark with filter: `tcp.analysis.retransmission`

### Procedure
1. Start server and client
2. Send messages continuously
3. Observe Wireshark for retransmissions
4. Note increased latency

### Expected Results
- TCP automatically retransmits lost packets
- Application sees no packet loss
- Increased latency due to retransmissions
- Wireshark shows retransmission events

### Analysis
1. How does TCP detect packet loss?
2. What is the timeout for retransmission?
3. How many retransmissions occur before giving up?

---

## Experiment 5: Bandwidth Limitation

### Objective
Test application behavior under limited bandwidth.

### Setup (Linux)
```bash
# Limit to 56 kbps (dial-up speed)
sudo tc qdisc add dev lo root tbf rate 56kbit burst 1540 latency 50ms

# Or 1 Mbps
sudo tc qdisc add dev lo root tbf rate 1mbit burst 32kbit latency 400ms
```

### Procedure
1. Start server and client
2. Send normal messages (observe speed)
3. Send very long message (1000 characters)
4. Send messages rapidly
5. Monitor with `iftop` or Wireshark

### Expected Results
- Short messages unaffected
- Long messages take longer to transmit
- Rapid sending causes queuing

### Analysis
1. How much bandwidth does text chat consume?
2. What would happen with file transfer?
3. How could you optimize for low-bandwidth networks?

---

## Experiment 6: Concurrent Client Scalability

### Objective
Determine maximum concurrent clients the server can handle.

### Procedure
1. Write script to connect multiple clients simultaneously
2. Increase client count: 5, 10, 25, 50, 100
3. Monitor server CPU and memory usage
4. Record at what point performance degrades

### Test Script
```python
import socket
import threading

def connect_and_chat(client_id):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect(('localhost', 5555))
    join = f'{{"type":"JOIN","username":"user{client_id}"}}\n'
    sock.sendall(join.encode())
    
    # Send a message
    msg = f'{{"type":"MESSAGE","username":"user{client_id}","content":"Hello"}}\n'
    sock.sendall(msg.encode())
    
    # Receive for a while
    sock.settimeout(5.0)
    try:
        for _ in range(10):
            sock.recv(4096)
    except:
        pass
    
    sock.close()

# Test with varying client counts
for num_clients in [5, 10, 25, 50]:
    threads = []
    for i in range(num_clients):
        t = threading.Thread(target=connect_and_chat, args=(i,))
        t.start()
        threads.append(t)
    
    for t in threads:
        t.join()
    
    print(f"{num_clients} clients completed")
```

### Measurements
| Concurrent Clients | CPU Usage | Memory Usage | Success Rate |
|--------------------|-----------|--------------|--------------|
| 5 | | | |
| 10 | | | |
| 25 | | | |
| 50 | | | |
| 100 | | | |

### Analysis
1. What is the bottleneck (CPU, memory, threads)?
2. How could scalability be improved?
3. Compare thread-per-client vs event-driven architecture

---

## Experiment 7: Three-Way Handshake Analysis

### Objective
Observe and understand TCP connection establishment.

### Procedure
1. Start Wireshark with filter: `tcp.flags.syn == 1`
2. Start server
3. Connect one client
4. Stop capture
5. Analyze handshake packets

### Analysis Steps
1. Find the three handshake packets:
   - SYN (Client → Server)
   - SYN-ACK (Server → Client)
   - ACK (Client → Server)

2. Record sequence numbers:
   - Client initial sequence number (ISN)
   - Server initial sequence number

3. Measure timing:
   - Time between SYN and SYN-ACK
   - Total handshake duration

### Questions
1. Why are sequence numbers random?
2. What information is exchanged in SYN packets (window size, MSS)?
3. What happens if SYN-ACK is lost?

---

## Experiment 8: Connection Termination

### Objective
Observe TCP connection close process.

### Procedure
1. Start Wireshark with filter: `tcp.flags.fin == 1 or tcp.flags.reset == 1`
2. Connect client
3. Type `/quit` to disconnect gracefully
4. Analyze FIN packets

### Expected Observation
**Graceful close (four-way):**
1. FIN (Client → Server)
2. ACK (Server → Client)
3. FIN (Server → Client)
4. ACK (Client → Server)

**Or ungraceful (RST packet)**

### Compare
- Close client gracefully (` /quit`)
- Kill client forcefully (Ctrl+C)
- Observe different termination patterns

---

## Experiment 9: Wireshark TCP Stream Following

### Objective
See complete conversation at application layer.

### Procedure
1. Start capture
2. Have clients exchange several messages
3. Stop capture
4. Right-click any chat packet → Follow → TCP Stream
5. View entire conversation

### Analysis
- Identify individual messages (JSON + newline)
- See bidirectional communication
- Note message ordering

---

## Experiment 10: Comparison with Other Protocols

### Objective
Compare TCP chat with UDP and HTTP.

### Setup
Implement simple UDP chat (connectionless):
```python
# UDP Client
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.sendto(message.encode(), ('localhost', 5556))

# UDP Server
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(('0.0.0.0', 5556))
data, addr = sock.recvfrom(4096)
```

### Comparison Table
| Feature | TCP | UDP | HTTP (REST) |
|---------|-----|-----|-------------|
| Connection | Required | None | Per request |
| Reliability | Guaranteed | Best-effort | Guaranteed (uses TCP) |
| Ordering | In-order | Unordered | Per connection |
| Overhead | Medium | Low | High |
| Use Case | Chat, email | Gaming, video | Web APIs |
| Latency | Medium | Low | High |

---

## Lab Report Template

For academic submissions:

```markdown
# Network Experiment Report

## Experiment Title
TCP vs UDP Reliability Comparison

## Objective
Demonstrate TCP's reliability guarantees compared to UDP's best-effort delivery

## Hypothesis
TCP will deliver 100% of packets even with simulated packet loss, while UDP will lose packets proportional to the loss rate.

## Methodology
1. Setup: Ubuntu 20.04, Python 3.9, localhost testing
2. Tools: Custom chat application, Wireshark, tc netem
3. Procedure:
   - Baseline test (no loss)
   - 5% packet loss simulation
   - 10% packet loss simulation
   - Packet capture and analysis

## Results

### Data
| Test Condition | TCP Delivery % | UDP Delivery % | Notes |
|----------------|----------------|----------------|-------|
| No loss | 100% | 100% | Ideal conditions |
| 5% loss | 100% | 95% | TCP retransmissions observed |
| 10% loss | 100% | 89% | Increased retransmission latency |

### Wireshark Observations
- TCP retransmissions increased with packet loss
- Average retransmission timeout: 200ms
- UDP packets simply lost, no recovery mechanism

## Analysis
TCP's reliability comes from:
1. Acknowledgment of received packets
2. Automatic retransmission on timeout
3. Sequence numbers ensuring order

Trade-offs:
- TCP: Reliable but higher latency and overhead
- UDP: Fast but unreliable

## Conclusion
Experiment confirmed TCP's reliability guarantees. For chat applications where message delivery is critical, TCP is appropriate despite higher overhead.

## References
- RFC 793: Transmission Control Protocol
- Kurose & Ross, Computer Networking
```

---

## Suggested Experiment Sequence for Course

1. **Week 1-2**: Basic TCP connection (Exp 7, 8)
2. **Week 3**: Message framing (Exp 2)
3. **Week 4**: TCP vs UDP (Exp 1)
4. **Week 5**: Latency impact (Exp 3)
5. **Week 6**: Packet loss (Exp 4)
6. **Week 7**: Performance (Exp 6)
7. **Week 8**: Wireshark analysis (Exp 9)

---

## Safety Notes

**Using tc netem:**
- Only affects specified interface
- Requires sudo/root access
- Always remove rules when done: `sudo tc qdisc del dev lo root`
- Don't use on production interfaces

**Load testing:**
- Test on local machine or test servers only
- Don't perform load tests on shared infrastructure
- Respect server resource limits

**Packet capture:**
- Only capture your own traffic
- Be aware of privacy implications
- Don't capture on shared networks without permission

---

This guide provides hands-on experiments to understand networking concepts through practical observation and measurement. Use these experiments to demonstrate understanding for academic assignments and to gain deeper insight into TCP/IP networking.
