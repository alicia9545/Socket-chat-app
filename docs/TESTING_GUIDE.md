# Testing Guide

This guide covers testing methodologies, Wireshark packet analysis, network simulation experiments, and debugging techniques for the TCP Chat Application.

## Table of Contents

1. [Automated Testing](#automated-testing)
2. [Manual Testing](#manual-testing)
3. [Wireshark Packet Analysis](#wireshark-packet-analysis)
4. [Network Simulation](#network-simulation)
5. [Performance Testing](#performance-testing)
6. [Debugging Guide](#debugging-guide)

---

## Automated Testing

### Running Test Suites

**All tests:**
```bash
pytest tests/
```

**Specific test file:**
```bash
pytest tests/test_message_framing.py
pytest tests/test_protocol.py
pytest tests/test_server.py
```

**Verbose output:**
```bash
pytest -v tests/
```

**With coverage:**
```bash
pytest --cov=server --cov-report=html tests/
```

### Test Coverage

The test suite covers:

1. **Protocol Tests** (`test_protocol.py`):
   - Message creation and framing
   - Username validation
   - Message content validation
   - Complete message validation

2. **Message Framing Tests** (`test_message_framing.py`):
   - Single complete message
   - Partial messages (split across receives)
   - Multiple messages in one buffer
   - Mixed complete and partial messages
   - Empty lines handling
   - Large messages
   - Malformed JSON handling

3. **Server Tests** (`test_server.py`):
   - Configuration loading
   - User management
   - Message handling
   - Error cases

4. **Concurrent Client Tests** (`test_concurrent_clients.py`):
   - Multiple simultaneous connections
   - Message broadcasting
   - Join/leave notifications

---

## Manual Testing

### Test Scenario 1: Basic Client-Server Communication

**Objective:** Verify basic messaging works

**Steps:**
1. Start server:
   ```bash
   python server/server.py
   ```

2. Start first client:
   ```bash
   python client/client.py
   ```
   - Username: `Alice`

3. Start second client:
   ```bash
   python client/client.py
   ```
   - Username: `Bob`

4. Send message from Alice: `Hello Bob!`

5. Send message from Bob: `Hi Alice!`

**Expected Results:**
- Both clients see both messages
- Messages include timestamp and username
- Format: `[HH:MM:SS] Username: message`

---

### Test Scenario 2: Multiple Concurrent Clients

**Objective:** Test scalability with 3+ clients

**Steps:**
1. Start server
2. Connect 3 clients (Alice, Bob, Charlie)
3. Send messages from each client
4. Verify all clients receive all messages

**Expected Results:**
- All messages broadcast to all clients
- No message loss
- Correct message ordering

---

### Test Scenario 3: Client Join During Active Chat

**Objective:** Test dynamic join handling

**Steps:**
1. Start server
2. Connect Alice and Bob
3. Have them exchange several messages
4. Connect Charlie
5. Continue chatting

**Expected Results:**
- Charlie receives welcome and user list
- Alice and Bob see "Charlie joined" message
- Charlie sees subsequent messages
- Charlie doesn't see message history (by design)

---

### Test Scenario 4: Graceful Disconnection

**Objective:** Test clean client exit

**Steps:**
1. Connect 3 clients
2. Type `/quit` in one client
3. Observe other clients

**Expected Results:**
- Exiting client closes cleanly
- Remaining clients see "Username left" message
- Remaining clients continue functioning

---

### Test Scenario 5: Unexpected Disconnection

**Objective:** Test server resilience

**Steps:**
1. Connect 3 clients
2. Force-close one client (Ctrl+C or close window)
3. Observe server logs and other clients

**Expected Results:**
- Server detects disconnection
- Server logs disconnection event
- Remaining clients notified of leave
- Server continues serving other clients

---

### Test Scenario 6: Username Validation

**Objective:** Test input validation

**Steps:**
Test these usernames:
- `` (empty)
- `alice bob` (space)
- `alice@home` (invalid character)
- `ThisIsAReallyLongUsernameThatExceedsTheLimit` (>20 chars)
- `admin` (reserved)
- Valid: `Alice`, `user_123`, `test-user`

**Expected Results:**
- Invalid usernames rejected with error message
- Valid usernames accepted
- User prompted to try again after rejection

---

### Test Scenario 7: Duplicate Username

**Objective:** Test uniqueness enforcement

**Steps:**
1. Connect client with username `Alice`
2. Try connecting another client with `Alice`

**Expected Results:**
- Second client receives error: "Username already taken"
- Second client prompted to choose different name
- First client unaffected

---

### Test Scenario 8: Message Length Limits

**Objective:** Test message validation

**Steps:**
1. Connect client
2. Send empty message (just press Enter)
3. Send very long message (>1000 characters)
4. Send normal message

**Expected Results:**
- Empty message ignored or rejected
- Long message rejected with error
- Normal message sent successfully

---

### Test Scenario 9: Server Shutdown

**Objective:** Test graceful server shutdown

**Steps:**
1. Connect 3 clients
2. Press Ctrl+C on server

**Expected Results:**
- Server logs shutdown message
- All clients detect disconnection
- All clients display "Server closed connection"
- All clients exit gracefully

---

### Test Scenario 10: Malformed Input

**Objective:** Test error handling robustness

**Steps:**
1. Use telnet or netcat to connect:
   ```bash
   telnet localhost 5555
   ```

2. Send invalid JSON:
   ```
   {invalid json}
   ```

3. Send incomplete JSON:
   ```
   {"type": "MESSAGE"
   ```

4. Send valid JSON with missing fields:
   ```json
   {"type": "MESSAGE", "username": "Test"}
   ```

**Expected Results:**
- Server logs errors but doesn't crash
- Client receives error messages
- Connection remains open (or closes on critical error)

---

## Wireshark Packet Analysis

### Capturing Chat Traffic

**Start capture:**

1. Open Wireshark
2. Select capture interface (e.g., Loopback for localhost)
3. Apply filter: `tcp.port == 5555`
4. Start capture
5. Run chat server and clients
6. Stop capture

**Wireshark Filters:**

```
# All chat traffic
tcp.port == 5555

# Only from server to client
tcp.srcport == 5555

# Only from client to server
tcp.dstport == 5555

# TCP handshake packets
tcp.flags.syn == 1

# TCP data packets (PSH flag)
tcp.flags.push == 1

# Connection termination
tcp.flags.fin == 1 or tcp.flags.reset == 1

# Specific client (replace IP)
ip.addr == 127.0.0.1 and tcp.port == 5555
```

### Analyzing TCP Three-Way Handshake

**Look for:**
1. **SYN** (Client → Server): Client initiates connection
2. **SYN-ACK** (Server → Client): Server acknowledges
3. **ACK** (Client → Server): Client confirms

**In Wireshark:**
- Apply filter: `tcp.flags.syn == 1`
- Observe sequence numbers
- Note Round-Trip Time (RTT)

### Analyzing Message Flow

**Identify message boundaries:**
1. Follow TCP stream: Right-click packet → Follow → TCP Stream
2. Look for newline delimiters (`\n`)
3. Identify JSON message structure

**Observe:**
- Message framing (each message ends with `\n`)
- Multiple messages in one TCP segment
- Messages split across segments

### Analyzing Connection Termination

**Four-way termination:**
1. **FIN** (Client → Server): Client wants to close
2. **ACK** (Server → Client): Server acknowledges
3. **FIN** (Server → Client): Server closes its side
4. **ACK** (Client → Server): Client acknowledges

**Or RST for abrupt close**

### Key Metrics to Observe

| Metric | What to Look For |
|--------|------------------|
| RTT | Round-trip time for ACKs |
| Throughput | Bytes/sec transferred |
| Retransmissions | tcp.analysis.retransmission |
| Window Size | TCP flow control in action |
| Sequence Numbers | Data ordering |

### Export Packet Capture

```bash
# Save capture
# File → Save As → chat_capture.pcapng

# Or use tcpdump
sudo tcpdump -i any -w chat_capture.pcap port 5555
```

### Analyze Saved Capture

```bash
# View with tshark (command-line Wireshark)
tshark -r chat_capture.pcap -Y "tcp.port == 5555"

# Extract TCP streams
tshark -r chat_capture.pcap -z follow,tcp,ascii,0
```

---

## Network Simulation

### Latency Simulation (Linux)

**Add latency with `tc` (traffic control):**

```bash
# Add 100ms delay
sudo tc qdisc add dev lo root netem delay 100ms

# Add variable delay (100ms ± 10ms)
sudo tc qdisc add dev lo root netem delay 100ms 10ms

# View settings
sudo tc qdisc show dev lo

# Remove delay
sudo tc qdisc del dev lo root
```

**Test impact:**
- Run chat application
- Observe delayed message delivery
- Measure RTT in Wireshark

### Packet Loss Simulation

```bash
# Add 10% packet loss
sudo tc qdisc add dev lo root netem loss 10%

# Add 5% packet loss with correlation
sudo tc qdisc add dev lo root netem loss 5% 25%

# Remove
sudo tc qdisc del dev lo root
```

**Observe:**
- TCP retransmissions in Wireshark
- Increased latency due to retransmissions
- Application remains functional (TCP reliability)

### Bandwidth Limitation

```bash
# Limit to 1 Mbps
sudo tc qdisc add dev lo root tbf rate 1mbit burst 32kbit latency 400ms

# Remove
sudo tc qdisc del dev lo root
```

### Combined Network Conditions

```bash
# Simulate poor network: 200ms delay, 5% loss, 1 Mbps
sudo tc qdisc add dev lo root netem delay 200ms 20ms loss 5% rate 1mbit

# Remove
sudo tc qdisc del dev lo root
```

### Windows Network Simulation

Use **Clumsy** (GUI tool):
1. Download from [clumsy.jagt.github.io](https://jagt.github.io/clumsy/)
2. Run as Administrator
3. Set filter: `tcp.DstPort == 5555 or tcp.SrcPort == 5555`
4. Enable lag, drop, throttle, etc.

---

## Performance Testing

### Load Testing

**Test maximum concurrent clients:**

```python
# test_load.py
import socket
import threading

def connect_client(client_id):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect(('localhost', 5555))
    # Send JOIN
    join = '{"type":"JOIN","username":"client%d"}\n' % client_id
    sock.sendall(join.encode())
    # Keep connection open
    sock.recv(4096)
    sock.close()

threads = []
for i in range(50):  # Try 50 concurrent clients
    t = threading.Thread(target=connect_client, args=(i,))
    t.start()
    threads.append(t)

for t in threads:
    t.join()

print("All clients connected and disconnected")
```

### Throughput Testing

**Measure messages per second:**

```python
# Send 1000 messages and measure time
import time

start = time.time()
for i in range(1000):
    client.send_message(f"Message {i}")
end = time.time()

throughput = 1000 / (end - start)
print(f"Throughput: {throughput:.2f} messages/second")
```

### Resource Monitoring

```bash
# Monitor server process
top -p $(pgrep -f server.py)

# Or with more detail
htop -p $(pgrep -f server.py)

# Memory usage over time
while true; do
    ps -p $(pgrep -f server.py) -o %mem,rss
    sleep 5
done
```

---

## Debugging Guide

### Common Issues

**1. "Address already in use"**

```bash
# Find process using port
netstat -ano | findstr :5555  # Windows
lsof -i :5555                # Linux/Mac

# Kill process
taskkill /PID <PID> /F       # Windows
kill -9 <PID>                # Linux/Mac
```

**2. Client can't connect**

- Check server is running
- Verify correct host/port
- Check firewall settings
- Test with telnet: `telnet localhost 5555`

**3. Messages not received**

- Check client receive thread is running
- Verify message format is correct
- Check server logs for errors
- Use Wireshark to see if data is transmitted

**4. Server crashes on client disconnect**

- Check for unhandled exceptions in client handler
- Ensure proper cleanup in finally blocks
- Review threading synchronization

### Debug Logging

**Enable debug logging:**

```python
# In config.py or environment
CHAT_LOG_LEVEL = 'DEBUG'
```

**Or temporarily in code:**

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Python Debugger

```python
# Add breakpoint
import pdb; pdb.set_trace()

# Or in Python 3.7+
breakpoint()

# Common commands:
# n - next line
# s - step into function
# c - continue
# l - list code
# p <var> - print variable
# q - quit
```

### Network Debugging Tools

```bash
# Check if port is open
nc -zv localhost 5555

# Connect with netcat
nc localhost 5555

# Monitor network connections
watch 'netstat -an | grep 5555'

# Packet capture
sudo tcpdump -i any -n port 5555 -A
```

---

## Test Log Template

Document your tests:

```markdown
# Test Log

## Test Information
- **Date:** 2024-01-15
- **Tester:** Your Name
- **Environment:** Windows 10, Python 3.9

## Test Results

### Test 1: Basic Messaging
- **Status:** PASS
- **Notes:** Messages delivered successfully, formatting correct

### Test 2: Multiple Clients
- **Status:** PASS
- **Clients:** 5 concurrent
- **Notes:** All messages broadcast correctly, no lag

### Test 3: Packet Loss Simulation
- **Status:** PASS
- **Configuration:** 10% packet loss with tc netem
- **Notes:** TCP retransmissions visible in Wireshark, messages still delivered

### Test 4: Malformed Input
- **Status:** FAIL
- **Issue:** Server crashes on invalid JSON
- **Fix Required:** Add try-except around JSON parsing

## Wireshark Observations
- Average RTT: 2ms (localhost)
- No retransmissions under normal conditions
- Message boundaries clear at newlines

## Recommendations
- Add input rate limiting
- Improve error messages
- Add automatic reconnection in client
```

---

## Conclusion

This testing guide provides comprehensive coverage:
- Automated unit/integration tests
- Manual functional tests
- Network analysis with Wireshark
- Realistic network simulation
- Performance and load testing

Use these techniques to verify correctness, understand TCP behavior, and demonstrate networking concepts for academic assignments.
