# Multi-User TCP Chat Application

A complete TCP-based chat application demonstrating client-server networking concepts, concurrent connection handling, message framing, and protocol design for university networking coursework.

## Features

- **Multi-Client TCP Server**: Supports concurrent client connections using threading
- **Real-Time Group Chat**: Messages broadcast to all connected clients instantly
- **Robust Message Framing**: Newline-delimited JSON protocol handles partial and combined messages
- **Connection Management**: Graceful handling of joins, leaves, and unexpected disconnections
- **Input Validation**: Username and message sanitization with error handling
- **UDP Comparison Tools**: Demonstrate TCP reliability vs UDP speed with packet loss analysis
- **Cloud-Ready**: Docker containerization and AWS deployment documentation
- **Comprehensive Testing**: Unit and integration tests for reliability

## Architecture

```
┌─────────┐     ┌─────────┐     ┌─────────┐
│ Client1 │     │ Client2 │     │ Client3 │
└────┬────┘     └────┬────┘     └────┬────┘
     │               │               │
     └───────TCP─────┴───────TCP─────┘
                     │
              ┌──────▼──────┐
              │  TCP Server │
              │  (Port 5555)│
              └─────────────┘
```

Each client maintains two threads:
- **Send Thread**: Reads user input and sends to server
- **Receive Thread**: Listens for incoming messages and displays them

The server uses a thread-per-client model for concurrent connection handling.

## Project Structure

```
tcp-chat-app/
├── server/
│   ├── server.py           # Main TCP server
│   ├── client_handler.py   # Per-client connection handler
│   ├── config.py           # Server configuration
│   ├── logger.py           # Logging utilities
│   └── protocol.py         # Message protocol utilities
├── client/
│   ├── client.py           # TCP client
│   └── client_gui.py       # Optional GUI client (Tkinter)
├── udp_comparison/
│   ├── udp_sender.py       # UDP message sender
│   ├── udp_receiver.py     # UDP message receiver
│   └── comparison_test.py  # TCP vs UDP comparison
├── tests/
│   ├── test_server.py              # Server tests
│   ├── test_message_framing.py     # Protocol tests
│   ├── test_concurrent_clients.py  # Multi-client tests
│   └── test_protocol.py            # Validation tests
├── deployment/
│   ├── Dockerfile          # Container configuration
│   ├── docker-compose.yml  # Docker orchestration
│   ├── aws_deploy.md       # AWS deployment guide
│   ├── security_groups.json # AWS security rules
│   └── startup.sh          # Server startup script
├── docs/
│   ├── ARCHITECTURE.md     # System design documentation
│   ├── MESSAGE_PROTOCOL.md # Protocol specification
│   ├── DEPLOYMENT_GUIDE.md # Deployment instructions
│   ├── TESTING_GUIDE.md    # Testing and Wireshark guide
│   ├── EXPERIMENTS.md      # Network simulation experiments
│   └── REPORT_TEMPLATE.md  # Academic report template
├── README.md
├── requirements.txt
└── .gitignore
```

## Installation

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- Git

### Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd mr thomas
```

2. (Optional) Create a virtual environment:
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Starting the Server

```bash
cd server
python server.py
```

The server will start on `localhost:5555` by default. Configuration can be modified in `server/config.py`.

**Server output:**
```
[2024-01-15 10:30:00] INFO: Server started on 0.0.0.0:5555
[2024-01-15 10:30:15] INFO: Client connected from 127.0.0.1:52341
[2024-01-15 10:30:17] INFO: User 'Alice' joined the chat
```

### Connecting a Client

Open a new terminal and run:

```bash
cd client
python client.py
```

You'll be prompted to enter a username, then you can start chatting.

**Client experience:**
```
Enter your username: Alice
Connected to server at localhost:5555
[10:30:17] Alice joined the chat
> Hello everyone!
[10:30:25] Alice: Hello everyone!
[10:30:30] Bob: Hi Alice!
```

### Running Multiple Clients

Open multiple terminals and run `python client.py` in each. All clients will see messages from all other clients in real-time.

### UDP Comparison Test

To demonstrate TCP vs UDP differences:

**Terminal 1 - Start UDP receiver:**
```bash
cd udp_comparison
python udp_receiver.py
```

**Terminal 2 - Run comparison test:**
```bash
cd udp_comparison
python comparison_test.py
```

This will send 100 messages via both TCP and UDP, then display a comparison table showing packet loss, ordering, and latency differences.

### Optional GUI Client

For a graphical interface:

```bash
cd client
python client_gui.py
```

## Configuration

Edit `server/config.py` to customize:

- `HOST`: Server IP address (default: `0.0.0.0` for all interfaces)
- `PORT`: Server port (default: `5555`)
- `MAX_CLIENTS`: Maximum concurrent connections (default: `10`)
- `BUFFER_SIZE`: TCP receive buffer size (default: `4096`)
- `MESSAGE_MAX_LENGTH`: Maximum message length (default: `1000`)
- `USERNAME_MAX_LENGTH`: Maximum username length (default: `20`)

## Message Protocol

The application uses **newline-delimited JSON** for message framing. Each message is a JSON object terminated by `\n`.

### Message Types

**JOIN**: Sent when a user connects
```json
{"type": "JOIN", "username": "Alice", "timestamp": "2024-01-15T10:30:17"}
```

**MESSAGE**: Regular chat message
```json
{"type": "MESSAGE", "username": "Alice", "content": "Hello!", "timestamp": "2024-01-15T10:30:25"}
```

**LEAVE**: Sent when a user disconnects
```json
{"type": "LEAVE", "username": "Alice", "timestamp": "2024-01-15T10:35:00"}
```

**ERROR**: Server error notification
```json
{"type": "ERROR", "message": "Invalid username", "timestamp": "2024-01-15T10:30:10"}
```

**USER_LIST**: List of connected users
```json
{"type": "USER_LIST", "users": ["Alice", "Bob", "Charlie"], "timestamp": "2024-01-15T10:30:30"}
```

See `docs/MESSAGE_PROTOCOL.md` for complete specification.

## Testing

### Run All Tests

```bash
pytest tests/
```

### Run Specific Test Suite

```bash
pytest tests/test_message_framing.py
pytest tests/test_concurrent_clients.py
pytest tests/test_server.py
pytest tests/test_protocol.py
```

### Manual Testing Scenarios

1. **Multiple Clients**: Start server, connect 3+ clients, send messages
2. **Client Joining**: Have 2 clients chatting, connect a 3rd client
3. **Graceful Disconnection**: Close a client, verify others notified
4. **Server Shutdown**: Press Ctrl+C on server, verify clients disconnect gracefully
5. **Malformed Input**: Send invalid JSON, verify error handling
6. **Message Framing**: Send very long messages, verify correct splitting

See `docs/TESTING_GUIDE.md` for detailed test scenarios and Wireshark packet analysis.

## Deployment

### Docker Deployment

Build and run with Docker Compose:

```bash
cd deployment
docker-compose up --build
```

The server will be accessible on port 5555.

### AWS EC2 Deployment

See `deployment/aws_deploy.md` for step-by-step instructions:

1. Launch t2.micro instance (Free Tier eligible)
2. Configure security group (TCP 5555, SSH 22)
3. Install Python and dependencies
4. Run server with startup script
5. Connect clients to public IP

**Estimated cost**: $0 on AWS Free Tier

### Manual Deployment

On any Linux server:

```bash
# Install Python 3.8+
sudo apt update && sudo apt install python3 python3-pip

# Clone repository
git clone <repository-url>
cd mr thomas

# Install dependencies
pip3 install -r requirements.txt

# Run server
cd server
python3 server.py
```

## Network Experiments

### Packet Capture with Wireshark

Capture TCP chat traffic:

```bash
# Windows
# Start Wireshark, filter: tcp.port == 5555

# Linux
sudo tcpdump -i any -w chat_capture.pcap port 5555
```

### Network Simulation

Simulate network conditions with `tc` (Linux):

```bash
# Add 100ms latency
sudo tc qdisc add dev lo root netem delay 100ms

# Add 10% packet loss
sudo tc qdisc add dev lo root netem loss 10%

# Reset
sudo tc qdisc del dev lo root
```

See `docs/EXPERIMENTS.md` for detailed experiment procedures.

## Troubleshooting

### "Address already in use" Error

```bash
# Windows: Find and kill process using port 5555
netstat -ano | findstr :5555
taskkill /PID <PID> /F

# Linux/Mac
lsof -ti:5555 | xargs kill -9
```

### Connection Refused

- Verify server is running: Check terminal for "Server started" message
- Check firewall: Ensure port 5555 is open
- Verify IP address: Use `localhost` or `127.0.0.1` for local testing

### Client Not Receiving Messages

- Check network connectivity
- Verify server is broadcasting (check server logs)
- Ensure client receive thread is running (no errors in terminal)

### Docker Container Not Accessible

- Verify port mapping: `docker ps` should show `0.0.0.0:5555->5555/tcp`
- Check container logs: `docker logs <container_id>`
- Ensure firewall allows Docker bridge network

## Academic Use

This project demonstrates the following networking concepts:

- TCP three-way handshake and connection lifecycle
- Socket programming with bind, listen, accept, connect
- Multi-threaded server architecture
- Message framing and protocol design
- Buffer management for stream-oriented protocols
- UDP vs TCP tradeoffs (reliability, ordering, overhead)
- Network packet analysis with Wireshark
- Client-server architecture patterns

Suitable for networking courses covering:
- Socket programming
- Application layer protocols
- Transport layer (TCP/UDP)
- Concurrent server design
- Network analysis and troubleshooting

## Documentation

- **Architecture**: `docs/ARCHITECTURE.md` - System design and component interaction
- **Protocol**: `docs/MESSAGE_PROTOCOL.md` - Message format specification
- **Deployment**: `docs/DEPLOYMENT_GUIDE.md` - Local, Docker, and cloud deployment
- **Testing**: `docs/TESTING_GUIDE.md` - Test scenarios and Wireshark analysis
- **Experiments**: `docs/EXPERIMENTS.md` - Network simulation procedures
- **Report Template**: `docs/REPORT_TEMPLATE.md` - Academic submission structure

## Contributing

This is an educational project. Suggestions for improvements:

1. Implement private messaging (direct messages between users)
2. Add chat rooms/channels
3. Implement message history persistence
4. Add authentication and encryption (TLS)
5. Create a web-based client using WebSockets
6. Add file transfer capability
7. Implement typing indicators
8. Add emoji and markdown support

## License

This project is provided for educational purposes. Use and modify freely for academic assignments.

## Acknowledgments

Developed for university networking coursework demonstrating TCP/IP concepts, socket programming, and distributed system design.

---

**Author**: University Networking Student  
**Course**: Computer Networks  
**Assignment**: TCP Chat Application with Cloud Deployment  
**Date**: 2024
