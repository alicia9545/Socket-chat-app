# Message Protocol Specification

## Overview

The TCP Chat Application uses a **newline-delimited JSON** protocol for all client-server communication. This provides clear message boundaries while maintaining human readability and ease of parsing.

## Protocol Format

Each message consists of:
1. A JSON object containing message metadata and content
2. A newline character (`\n`) as the message delimiter

```
<JSON_OBJECT>\n
```

## Message Framing

### Why Newline-Delimited JSON?

TCP is a **stream-oriented protocol** without built-in message boundaries. Data sent in separate `send()` calls may be:
- **Combined**: Multiple messages arrive in a single `recv()` call
- **Split**: One message arrives across multiple `recv()` calls

Newline delimiters provide explicit message boundaries, allowing the receiver to:
1. Buffer incoming data
2. Split on newline characters
3. Parse each complete JSON object

### Implementation

**Sending:**
```python
message = {"type": "MESSAGE", "username": "Alice", "content": "Hello"}
socket.send((json.dumps(message) + '\n').encode('utf-8'))
```

**Receiving:**
```python
buffer = ""
while True:
    data = socket.recv(4096).decode('utf-8')
    buffer += data
    
    while '\n' in buffer:
        line, buffer = buffer.split('\n', 1)
        message = json.loads(line)
        process_message(message)
```

## Message Types

### 1. JOIN

Sent when a client connects and provides a username.

**Direction**: Client → Server → All Clients (broadcast)

**Format:**
```json
{
    "type": "JOIN",
    "username": "Alice",
    "timestamp": "2024-01-15T10:30:17.123456"
}
```

**Fields:**
- `type` (string): Always "JOIN"
- `username` (string): User's chosen nickname (1-20 characters)
- `timestamp` (string): ISO 8601 format timestamp

**Server Behavior:**
- Validates username (not empty, not duplicate, valid characters)
- Adds user to active users list
- Broadcasts JOIN message to all connected clients
- Sends USER_LIST to new client

**Client Display:**
```
[10:30:17] Alice joined the chat
```

### 2. MESSAGE

Sent when a user sends a chat message.

**Direction**: Client → Server → All Clients (broadcast)

**Format:**
```json
{
    "type": "MESSAGE",
    "username": "Alice",
    "content": "Hello everyone!",
    "timestamp": "2024-01-15T10:30:25.654321"
}
```

**Fields:**
- `type` (string): Always "MESSAGE"
- `username` (string): Sender's username
- `content` (string): Message text (1-1000 characters)
- `timestamp` (string): ISO 8601 format timestamp

**Server Behavior:**
- Validates message content (not empty, within length limit)
- Sanitizes content (removes control characters)
- Broadcasts to all connected clients including sender

**Client Display:**
```
[10:30:25] Alice: Hello everyone!
```

### 3. LEAVE

Sent when a client disconnects (gracefully or detected by server).

**Direction**: Server → All Clients (broadcast)

**Format:**
```json
{
    "type": "LEAVE",
    "username": "Alice",
    "timestamp": "2024-01-15T10:35:00.789012"
}
```

**Fields:**
- `type` (string): Always "LEAVE"
- `username` (string): User who left
- `timestamp` (string): ISO 8601 format timestamp

**Server Behavior:**
- Removes user from active users list
- Closes client socket
- Broadcasts LEAVE message to remaining clients

**Client Display:**
```
[10:35:00] Alice left the chat
```

### 4. ERROR

Sent by server to notify client of an error.

**Direction**: Server → Client (unicast)

**Format:**
```json
{
    "type": "ERROR",
    "message": "Username already taken",
    "timestamp": "2024-01-15T10:30:10.111111"
}
```

**Fields:**
- `type` (string): Always "ERROR"
- `message` (string): Human-readable error description
- `timestamp` (string): ISO 8601 format timestamp

**Common Error Messages:**
- "Username already taken"
- "Invalid username format"
- "Message too long"
- "Invalid message format"
- "Server is full"

**Client Display:**
```
[ERROR] Username already taken
```

### 5. USER_LIST

Sent by server to provide list of currently connected users.

**Direction**: Server → Client (unicast or broadcast)

**Format:**
```json
{
    "type": "USER_LIST",
    "users": ["Alice", "Bob", "Charlie"],
    "count": 3,
    "timestamp": "2024-01-15T10:30:30.222222"
}
```

**Fields:**
- `type` (string): Always "USER_LIST"
- `users` (array): List of usernames currently online
- `count` (integer): Number of users (redundant but convenient)
- `timestamp` (string): ISO 8601 format timestamp

**Server Behavior:**
- Sent to new client after successful JOIN
- Optionally sent periodically or on request

**Client Display:**
```
[10:30:30] Online users (3): Alice, Bob, Charlie
```

## Connection Lifecycle

### 1. Client Connection

```
Client                           Server
  |                                |
  |------ TCP Connect ----------->|
  |<----- TCP Accept -------------|
  |                                |
  |------ JOIN message ---------->|
  |                                |
  |          (Server validates)    |
  |                                |
  |<----- USER_LIST --------------|
  |<----- JOIN broadcast ---------|
  |                                |
```

### 2. Active Chat

```
Client A              Server              Client B
  |                     |                     |
  |----- MESSAGE ------>|                     |
  |                     |---- MESSAGE ------->|
  |<---- MESSAGE -------|                     |
  |                     |<---- MESSAGE -------|
  |<---- MESSAGE -------|                     |
  |                     |---- MESSAGE ------->|
```

### 3. Client Disconnection

```
Client                           Server
  |                                |
  |------ TCP Close ------------->|
  |   OR                           |
  |  (Connection lost)             |
  |                                |
  |           (Server detects)     |
  |                                |
  |          Broadcast LEAVE ------|--> All Clients
  |                                |
```

## Validation Rules

### Username Validation

- **Length**: 1-20 characters
- **Characters**: Alphanumeric, underscore, hyphen only: `[a-zA-Z0-9_-]+`
- **Uniqueness**: No two connected clients can have same username
- **Reserved**: Cannot be "server", "admin", "system" (case-insensitive)

**Invalid Examples:**
- "" (empty)
- "a" (too short, minimum 1 is allowed but recommended 2+)
- "ThisUsernameIsWayTooLongForTheSystem" (exceeds 20 characters)
- "alice bob" (contains space)
- "alice@home" (contains invalid character @)

### Message Content Validation

- **Length**: 1-1000 characters
- **Content**: Any printable characters
- **Sanitization**: Remove ASCII control characters (0x00-0x1F) except newlines (which are encoded in JSON)

**Invalid Examples:**
- "" (empty)
- (string with 1001+ characters)

### JSON Validation

- Must be valid JSON
- Must contain "type" field
- Type-specific required fields must be present
- Unknown fields are ignored (forward compatibility)

## Error Handling

### Malformed JSON

**Received:**
```
{invalid json\n
```

**Server Response:**
```json
{"type": "ERROR", "message": "Invalid message format", "timestamp": "..."}
```

**Server Action**: Log error, do not disconnect client

### Missing Required Fields

**Received:**
```json
{"type": "MESSAGE", "username": "Alice"}
```
(missing "content" field)

**Server Response:**
```json
{"type": "ERROR", "message": "Missing required field: content", "timestamp": "..."}
```

### Unknown Message Type

**Received:**
```json
{"type": "UNKNOWN_TYPE", "data": "..."}
```

**Server Response:**
```json
{"type": "ERROR", "message": "Unknown message type: UNKNOWN_TYPE", "timestamp": "..."}
```

### Connection Errors

If client disconnects unexpectedly (socket error, timeout):
- Server broadcasts LEAVE message
- Server logs disconnection event
- Other clients continue normally

## Performance Considerations

### Message Size

- Maximum single message: 1000 characters content + ~100 bytes overhead = ~1100 bytes
- With UTF-8 encoding, may be up to 4400 bytes
- Well within typical TCP MSS (Maximum Segment Size) of 1460 bytes for most messages

### Buffer Size

- Recommended receive buffer: 4096 bytes
- Can accommodate multiple small messages or one large message
- Buffer management required to handle message boundaries

### Throughput

- Each message requires one TCP round-trip for delivery
- Server broadcasts sequentially (not parallel)
- For N clients, one message results in N sends
- Typical latency: <10ms on local network, <100ms on internet

## Security Considerations

**Current Implementation:**

This is an educational protocol without security features:
- **No encryption**: All messages sent in plaintext
- **No authentication**: Any username can be claimed
- **No authorization**: All users can message all users
- **No rate limiting**: Clients can flood the server

**Production Enhancements:**

For a production system, add:
1. **TLS encryption** for transport security
2. **Authentication** with passwords or tokens
3. **Authorization** for private rooms or direct messages
4. **Rate limiting** to prevent spam
5. **Input sanitization** to prevent injection attacks
6. **Message signing** to prevent impersonation

## Extensibility

The protocol can be extended with new message types:

### PRIVATE_MESSAGE (not implemented)
```json
{
    "type": "PRIVATE_MESSAGE",
    "from": "Alice",
    "to": "Bob",
    "content": "Secret message",
    "timestamp": "2024-01-15T10:40:00.000000"
}
```

### ROOM_JOIN (not implemented)
```json
{
    "type": "ROOM_JOIN",
    "username": "Alice",
    "room": "general",
    "timestamp": "2024-01-15T10:40:00.000000"
}
```

### TYPING_INDICATOR (not implemented)
```json
{
    "type": "TYPING",
    "username": "Alice",
    "is_typing": true,
    "timestamp": "2024-01-15T10:40:00.000000"
}
```

## Examples

### Complete Conversation

**Client A connects:**
```json
{"type": "JOIN", "username": "Alice", "timestamp": "2024-01-15T10:00:00.000000"}
```

**Client A receives user list:**
```json
{"type": "USER_LIST", "users": ["Alice"], "count": 1, "timestamp": "2024-01-15T10:00:00.100000"}
```

**Client B connects:**
```json
{"type": "JOIN", "username": "Bob", "timestamp": "2024-01-15T10:00:30.000000"}
```

**Both clients receive:**
```json
{"type": "JOIN", "username": "Bob", "timestamp": "2024-01-15T10:00:30.000000"}
```

**Alice sends message:**
```json
{"type": "MESSAGE", "username": "Alice", "content": "Hi Bob!", "timestamp": "2024-01-15T10:01:00.000000"}
```

**Both clients receive:**
```json
{"type": "MESSAGE", "username": "Alice", "content": "Hi Bob!", "timestamp": "2024-01-15T10:01:00.000000"}
```

**Bob replies:**
```json
{"type": "MESSAGE", "username": "Bob", "content": "Hello Alice!", "timestamp": "2024-01-15T10:01:15.000000"}
```

**Both clients receive:**
```json
{"type": "MESSAGE", "username": "Bob", "content": "Hello Alice!", "timestamp": "2024-01-15T10:01:15.000000"}
```

**Bob disconnects:**

**Alice receives:**
```json
{"type": "LEAVE", "username": "Bob", "timestamp": "2024-01-15T10:05:00.000000"}
```

## Conclusion

This newline-delimited JSON protocol provides:
- **Simplicity**: Easy to implement and debug
- **Robustness**: Clear message boundaries handle TCP streaming
- **Extensibility**: New message types can be added
- **Human-readable**: JSON makes inspection and testing easy

The protocol effectively demonstrates fundamental networking concepts while maintaining educational clarity and practical functionality.
