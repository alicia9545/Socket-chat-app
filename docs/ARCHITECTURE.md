# System Architecture

## Overview

The TCP Chat Application implements a client-server architecture using TCP sockets for reliable message delivery. The system consists of a central server that manages multiple concurrent client connections and broadcasts messages to all connected clients.

## Architecture Diagram

```
┌──────────────────────────────────────────────────────────────┐
│                      CLIENT TIER                              │
├──────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐     │
│  │  Client 1   │    │  Client 2   │    │  Client 3   │     │
│  │             │    │             │    │             │     │
│  │ ┌─────────┐ │    │ ┌─────────┐ │    │ ┌─────────┐ │     │
│  │ │Send     │ │    │ │Send     │ │    │ │Send     │ │     │
│  │ │Thread   │ │    │ │Thread   │ │    │ │Thread   │ │     │
│  │ └─────────┘ │    │ └─────────┘ │    │ └─────────┘ │     │
│  │ ┌─────────┐ │    │ ┌─────────┐ │    │ ┌─────────┐ │     │
│  │ │Receive  │ │    │ │Receive  │ │    │ │Receive  │ │     │
│  │ │Thread   │ │    │ │Thread   │ │    │ │Thread   │ │     │
│  │ └─────────┘ │    │ └─────────┘ │    │ └─────────┘ │     │
│  └──────┬──────┘    └──────┬──────┘    └──────┬──────┘     │
│         │                  │                   │             │
└─────────┼──────────────────┼───────────────────┼─────────────┘
          │                  │                   │
          │   TCP Socket     │   TCP Socket      │   TCP Socket
          │   Connection     │   Connection      │   Connection
          │                  │                   │
┌─────────┼──────────────────┼───────────────────┼─────────────┐
│         │                  │                   │             │
│         ▼                  ▼                   ▼             │
│  ┌────────────────────────────────────────────────┐         │
│  │          SERVER ACCEPT THREAD                   │         │
│  │        (Main thread - listens on port)         │         │
│  └───┬────────────────┬───────────────┬───────────┘         │
│      │                │               │                     │
│      ▼                ▼               ▼                     │
│  ┌────────┐      ┌────────┐      ┌────────┐               │
│  │Handler │      │Handler │      │Handler │               │
│  │Thread 1│      │Thread 2│      │Thread 3│               │
│  └───┬────┘      └───┬────┘      └───┬────┘               │
│      │               │               │                     │
│      └───────────────┼───────────────┘                     │
│                      │                                     │
│               ┌──────▼──────┐                              │
│               │   Broadcast │                              │
│               │   Function  │                              │
│               └──────┬──────┘                              │
│                      │                                     │
│               ┌──────▼──────┐                              │
│               │   User      │                              │
│               │   Registry  │                              │
│               │   (Dict)    │                              │
│               └─────────────┘                              │
│                                                            │
│                     SERVER TIER                            │
└────────────────────────────────────────────────────────────┘
```

## Components

### Client Side

#### ChatClient (`client/client.py`)

**Responsibilities:**
- Connect to server via TCP socket
- Manage user authentication (username)
- Send messages from user input
- Receive and display messages from server
- Handle disconnections gracefully

**Threading Model:**
- **Main Thread**: Initializes connection, handles user input
- **Receive Thread**: Dedicated thread for receiving messages (non-blocking)
- **Send Thread**: Main thread also acts as send thread for user input

**Key Methods:**
- `connect()`: Establish TCP connection to server
- `join()`: Send JOIN message with username
- `_send_thread()`: Read stdin and send messages
- `_receive_thread()`: Listen for server messages
- `_display_message()`: Format and print received messages

**Buffer Management:**
- Maintains receive buffer for incomplete messages
- Accumulates data until newline delimiter found
- Parses complete JSON messages

### Server Side

#### ChatServer (`server/server.py`)

**Responsibilities:**
- Accept incoming TCP connections
- Manage connected clients
- Validate usernames and messages
- Broadcast messages to all clients
- Handle client disconnections
- Graceful shutdown on signals (SIGINT, SIGTERM)

**Threading Model:**
- **Main Accept Thread**: Listens for new connections (`accept()` loop)
- **Client Handler Threads**: One thread per connected client

**Key Data Structures:**
- `clients: Dict[str, ClientHandler]`: Maps username to handler
- `clients_lock: Lock`: Thread-safe access to client dictionary

**Key Methods:**
- `start()`: Initialize server socket and start accept loop
- `_accept_loop()`: Accept new client connections
- `_handle_join()`: Register new user
- `_handle_chat_message()`: Process and broadcast messages
- `broadcast()`: Send message to all connected clients
- `shutdown()`: Clean shutdown of server

#### ClientHandler (`server/client_handler.py`)

**Responsibilities:**
- Manage individual client connection
- Receive data from client socket
- Parse messages with proper framing
- Validate incoming messages
- Send messages to client
- Cleanup on disconnection

**Threading:**
- Runs in dedicated daemon thread
- Loops on `socket.recv()` calls
- Processes complete messages
- Triggers callbacks to server

**Buffer Management:**
- Accumulates received bytes in string buffer
- Splits on newline delimiter
- Parses each complete JSON object
- Maintains partial message across receive calls

**Key Methods:**
- `start()`: Start handler thread
- `_run()`: Main receive loop
- `_handle_message()`: Process received message
- `send_message()`: Send message to this client
- `_cleanup()`: Close socket and notify server

### Protocol Layer

#### Protocol (`server/protocol.py`)

**Responsibilities:**
- Define message structure and types
- Create protocol messages
- Frame messages (add newline delimiter)
- Parse framed messages from buffer
- Validate usernames and message content
- Sanitize user input

**Key Functions:**
- `create_message()`: Create typed message dictionary
- `frame_message()`: Convert message to bytes with delimiter
- `parse_frames()`: Extract complete messages from buffer
- `validate_username()`: Check username rules
- `validate_message()`: Validate complete message
- `sanitize_content()`: Remove control characters

**Message Types:**
- `JOIN`: User connection
- `MESSAGE`: Chat message
- `LEAVE`: User disconnection
- `ERROR`: Error notification
- `USER_LIST`: Connected users list

## Data Flow

### Message Send Flow

1. User types message in client
2. Client creates MESSAGE dictionary
3. Client calls `frame_message()` to add newline
4. Client sends via `socket.sendall()`
5. Server receives in `ClientHandler._run()`
6. Server accumulates in buffer
7. Server calls `parse_frames()` to extract complete messages
8. Server validates message
9. Server calls `broadcast()` to send to all clients
10. Each client receives message in receive thread
11. Each client parses and displays message

### Connection Flow

1. **Client initiates connection:**
   - Creates TCP socket
   - Calls `connect(host, port)`
   - TCP three-way handshake occurs

2. **Server accepts connection:**
   - `accept()` returns new socket
   - Creates `ClientHandler` for this connection
   - Starts handler thread

3. **User joins:**
   - Client prompts for username
   - Client sends JOIN message
   - Server validates username
   - Server registers user in `clients` dict
   - Server broadcasts JOIN to all clients

4. **Active communication:**
   - Messages flow bidirectionally
   - Server broadcasts each message

5. **Disconnection:**
   - Client sends LEAVE or connection lost
   - Server detects disconnection
   - Server removes from `clients` dict
   - Server broadcasts LEAVE to remaining clients

## Concurrency Model

### Server Threading

- **Thread-per-client model**: Each connected client has dedicated thread
- **Benefits**: 
  - Simple to implement and understand
  - Blocking I/O is acceptable (each thread can block independently)
  - Natural isolation between clients
- **Limitations**:
  - Thread overhead limits scalability (~100-1000 clients)
  - Context switching overhead
  - Memory overhead (each thread has stack)

**Alternative approaches** (not implemented):
- `select()` / `poll()` / `epoll()`: Single-threaded with multiplexing
- Thread pool: Limited threads, tasks queued
- Async I/O: `asyncio` for single-threaded concurrency

### Thread Safety

**Protected Resources:**
- `clients` dictionary: Protected by `clients_lock` (mutex)
- Server socket: Only accessed by main thread
- Client sockets: Only accessed by owning ClientHandler

**Critical Sections:**
- Adding client: `with clients_lock`
- Removing client: `with clients_lock`
- Broadcasting: `with clients_lock` (iteration over dict)
- Getting user list: `with clients_lock`

## Message Framing Design

### Problem: TCP is Stream-Oriented

TCP provides a continuous byte stream without message boundaries. Data sent in separate `send()` calls may arrive:
- **Combined**: Multiple messages in single `recv()`
- **Split**: One message across multiple `recv()` calls

### Solution: Newline-Delimited JSON

Each message is JSON object + `\n`:
```
{"type":"MESSAGE","username":"Alice","content":"Hello"}\n
```

### Buffer Management Algorithm

```python
buffer = ""  # Accumulator for incomplete data

while True:
    data = socket.recv(4096)
    buffer += data.decode('utf-8')
    
    # Extract complete messages
    while '\n' in buffer:
        line, buffer = buffer.split('\n', 1)
        message = json.loads(line)
        process(message)
    
    # Partial message remains in buffer for next iteration
```

**Key Properties:**
- Handles partial messages: Incomplete data stays in buffer
- Handles multiple messages: Loop extracts all complete messages
- Handles empty lines: Skip blank lines
- Handles malformed JSON: Try/except around parse

## Error Handling

### Client Errors

| Error | Handling |
|-------|----------|
| Connection refused | Display error, exit gracefully |
| Server disconnect | Notify user, clean up, exit |
| Invalid username | Prompt again |
| Socket timeout | Reconnect or exit |
| JSON parse error | Log error, continue receiving |

### Server Errors

| Error | Handling |
|-------|----------|
| Duplicate username | Send ERROR message, reject JOIN |
| Malformed message | Send ERROR, don't disconnect client |
| Client disconnect | Remove from registry, broadcast LEAVE |
| Socket error | Log error, clean up client handler |
| Port already in use | Log critical error, exit |
| Max clients reached | Send ERROR, close connection |

### Graceful Shutdown

**Server:**
1. Catch SIGINT (Ctrl+C) and SIGTERM
2. Stop accepting new connections
3. Close all client connections
4. Close server socket
5. Exit cleanly

**Client:**
1. Catch KeyboardInterrupt or `/quit` command
2. Send LEAVE message
3. Close socket
4. Exit cleanly

## Performance Characteristics

### Latency

- **Local (localhost)**: <1ms typical
- **LAN**: 1-10ms typical
- **Internet**: 20-200ms typical

**Factors:**
- Network distance and quality
- Server processing time (minimal)
- TCP overhead (3-way handshake, ACKs)

### Throughput

**Message broadcasting**:
- Server sends sequentially to each client
- N clients = N `send()` calls per message
- Not optimized for high throughput

**Typical rates:**
- 1000+ messages/second on localhost
- Limited by network bandwidth and latency on WAN

### Scalability

**Current Implementation:**
- Thread-per-client limits to ~100-1000 clients
- Python GIL limits CPU parallelism
- Memory: ~1-2 MB per client (thread stack + buffers)

**Optimization Options:**
- Use `select` / `epoll` for I/O multiplexing
- Implement connection pooling
- Use C/C++ for performance-critical parts
- Horizontal scaling with multiple servers + message broker

## Security Considerations

**Current Implementation** (Educational - Not Production):
- ❌ No encryption (plaintext)
- ❌ No authentication (any username)
- ❌ No rate limiting (flood vulnerability)
- ❌ No input sanitization beyond basic filtering
- ❌ No authorization (all users see all messages)

**Production Enhancements:**
- ✅ TLS/SSL encryption
- ✅ User authentication (passwords, tokens)
- ✅ Rate limiting and flood protection
- ✅ Input validation and sanitization
- ✅ Access control lists
- ✅ Logging and monitoring
- ✅ DDoS protection

## Extension Points

The architecture supports these extensions:

1. **Private Messaging**: Add `PRIVATE_MESSAGE` type, modify broadcast logic
2. **Chat Rooms**: Add room concept, track user-room membership
3. **Persistent History**: Add database layer, store messages
4. **File Transfer**: Add `FILE_DATA` message type, chunking logic
5. **Typing Indicators**: Add `TYPING` message type
6. **User Presence**: Track online/away/offline status
7. **Message Encryption**: Add E2E encryption with key exchange
8. **Web Client**: Add WebSocket server, translate protocol

## Comparison with UDP

| Aspect | TCP (This Implementation) | UDP |
|--------|--------------------------|-----|
| Connection | Required (3-way handshake) | Connectionless |
| Reliability | Guaranteed delivery | Best-effort |
| Ordering | In-order | Unordered |
| Duplicate Detection | Yes | No |
| Flow Control | Yes (window) | No |
| Congestion Control | Yes | No |
| Overhead | Higher (20+ bytes header) | Lower (8 bytes header) |
| Use Case | Chat, reliable messaging | Streaming, gaming |

**Why TCP for Chat:**
- Messages must arrive reliably
- Order matters for conversation flow
- Connection state is desired (presence)
- Latency is acceptable for text chat

## Testing Strategy

### Unit Tests
- Protocol validation
- Message framing/parsing
- Username validation

### Integration Tests
- Client-server communication
- Multiple concurrent clients
- Join/leave scenarios

### System Tests
- End-to-end message flow
- Network simulation (latency, loss)
- Load testing (many clients)

### Manual Tests
- Wireshark packet capture
- Network condition simulation
- User experience testing

## Conclusion

This architecture demonstrates fundamental networking concepts:
- Client-server model
- TCP socket programming
- Message framing for stream protocols
- Concurrent connection handling
- Thread safety in multi-threaded servers

The design prioritizes clarity and educational value while maintaining practical functionality suitable for deployment and experimentation.
