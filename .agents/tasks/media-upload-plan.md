# Media Upload and Storage Implementation Plan

## Project Context

**Current State:**
- TCP chat server at `server/server.py` with thread-per-client architecture
- Newline-delimited JSON protocol (`server/protocol.py`)
- Client at `client/client.py` with send/receive threads
- GUI client at `client/client_gui.py` using Tkinter
- Testing framework: pytest (see `tests/`)
- Build/Test commands: `pytest tests/` for all tests
- No external dependencies beyond pytest (pure Python sockets)

**Key Patterns Observed:**
- Protocol message types defined in `MESSAGE_TYPES` list in `protocol.py`
- Messages created using `create_message()` and framed with `frame_message()`
- Server broadcasts messages via `broadcast()` method
- ClientHandler manages per-client connections with buffer management
- Configuration centralized in `server/config.py`
- Tests follow pattern: `test_<module>.py` with individual test functions

## Design Decisions

### 1. Chunked Transfer Protocol
**Decision:** Use 4KB chunks with sequential numbering and SHA256 checksums.
**Rationale:** TCP message framing uses newline-delimited JSON. Large files cannot fit in single messages. Chunking allows files to be transmitted incrementally while maintaining the existing protocol structure. 4KB chunks balance message overhead with progress granularity.

### 2. Media Metadata Storage
**Decision:** Store metadata in JSON file (`server/media_metadata.json`) with file locking for thread safety.
**Rationale:** Keeps the educational nature of the project (no database dependency). JSON is consistent with existing protocol. File locking prevents race conditions with concurrent uploads.

### 3. File Storage Organization
**Decision:** Store files in `media/{type}/` subdirectories with UUID-based filenames.
**Rationale:** UUID prevents filename collisions. Type-based subdirectories enable easy browsing and cleanup. Original filenames preserved in metadata for display purposes.

### 4. Upload Flow
**Decision:** Request-approve-chunk-complete pattern with upload IDs.
**Rationale:** Server validates file type/size before accepting upload. Upload ID associates chunks with specific uploads. Explicit complete message triggers checksum verification.

### 5. Security Validation
**Decision:** Whitelist-based extension checking, MIME type validation, size limits, path sanitization.
**Rationale:** Prevents malicious uploads (executables, path traversal). Educational project should demonstrate basic security practices without complex scanning libraries.

### 6. GUI Integration
**Decision:** Add file picker button and media message display with download capabilities.
**Rationale:** Integrates seamlessly with existing Tkinter GUI. File picker uses built-in `filedialog`. Download buttons trigger file retrieval and local save.

---

## Implementation Plan

- [ ] 1. **Create media directory structure and configuration**
      - Create `media/` directory with subdirectories: `images/`, `videos/`, `documents/`, `other/`
      - Add `.gitkeep` files to preserve empty directories in git
      - Extend `server/config.py` with media-related configuration: `MEDIA_DIR`, `MAX_FILE_SIZE`, `ALLOWED_EXTENSIONS`, `CHUNK_SIZE`, `MIME_TYPES` mapping
      - Files: `media/images/.gitkeep`, `media/videos/.gitkeep`, `media/documents/.gitkeep`, `media/other/.gitkeep`, `server/config.py`
      - Verify: Check directories exist with `dir media /B` and config loads with `python server/config.py`

- [ ] 2. **Extend protocol with media message types**
      - Add new message types to `MESSAGE_TYPES` list: `MEDIA_UPLOAD_REQUEST`, `MEDIA_UPLOAD_APPROVE`, `MEDIA_CHUNK`, `MEDIA_COMPLETE`, `MEDIA_MESSAGE`, `MEDIA_DOWNLOAD_REQUEST`, `MEDIA_DOWNLOAD_RESPONSE`
      - Create validation functions: `validate_media_upload_request()`, `validate_media_chunk()`, `validate_file_extension()`, `validate_mime_type()`
      - Add file size constants and allowed extensions to protocol module
      - Files: `server/protocol.py`
      - Verify: Run `pytest tests/test_protocol.py` and ensure existing tests pass, then run `python server/protocol.py` to test message creation

- [ ] 3. **Create media handler module**
      - Create `server/media_handler.py` with `MediaHandler` class
      - Implement methods: `start_upload()` (validate and create upload session), `receive_chunk()` (store chunk data), `complete_upload()` (reassemble and verify checksum), `get_media_info()` (retrieve metadata), `prepare_download()` (read file in chunks)
      - Implement metadata management: `_load_metadata()`, `_save_metadata()`, `_generate_media_id()` (UUID-based)
      - Add file operations: `_determine_category()` (map extension to subdirectory), `_sanitize_filename()` (prevent path traversal)
      - Use `threading.Lock` for thread-safe metadata file access
      - Files: `server/media_handler.py`
      - Verify: Run `python server/media_handler.py` for basic unit tests (create test cases in main block), ensure directories created on init

- [ ] 4. **Integrate media handler into server**
      - Initialize `MediaHandler` in `ChatServer.__init__()`
      - Add media message routing in `_handle_client_message()`: handle `MEDIA_UPLOAD_REQUEST`, `MEDIA_CHUNK`, `MEDIA_COMPLETE`, `MEDIA_DOWNLOAD_REQUEST`
      - Implement `_handle_media_upload_request()`: validate request, call `media_handler.start_upload()`, send `MEDIA_UPLOAD_APPROVE` or `ERROR`
      - Implement `_handle_media_chunk()`: call `media_handler.receive_chunk()`, track progress
      - Implement `_handle_media_complete()`: call `media_handler.complete_upload()`, verify checksum, broadcast `MEDIA_MESSAGE` on success
      - Implement `_handle_media_download_request()`: retrieve file, send chunks via `MEDIA_DOWNLOAD_RESPONSE` messages
      - Files: `server/server.py`, `server/client_handler.py`
      - Verify: Start server with `python server/server.py` and check for media handler initialization in logs

- [ ] 5. **Add upload functionality to CLI client**
      - Add `/upload <filepath>` command parsing in `_send_thread()`
      - Implement `_upload_file()` method: read file, calculate SHA256, send `MEDIA_UPLOAD_REQUEST`
      - Implement `_send_file_chunks()`: split file into 4KB chunks, send as `MEDIA_CHUNK` messages with sequence numbers
      - Add upload progress display: show percentage and bytes transferred
      - Handle upload approval and completion responses
      - Add download directory creation: `downloads/` in client directory
      - Files: `client/client.py`
      - Verify: Run client with `python client/client.py`, attempt `/upload` command (even without file, should show proper error handling)

- [ ] 6. **Add download functionality to CLI client**
      - Add `/download <media_id>` command parsing in `_send_thread()`
      - Implement `_download_file()` method: send `MEDIA_DOWNLOAD_REQUEST`, receive `MEDIA_DOWNLOAD_RESPONSE` chunks
      - Implement chunk reassembly: collect chunks by sequence number, write to file when complete
      - Add download progress display
      - Handle incoming `MEDIA_MESSAGE` notifications in `_display_message()`: show media availability with format `[HH:MM:SS] username sent {type}: filename (size) [ID: media_id]`
      - Files: `client/client.py`
      - Verify: Run client with `python client/client.py` and verify new message types display correctly (can test with mock messages)

- [ ] 7. **Enhance GUI client with file upload**
      - Add "Upload File" button to GUI below the send button
      - Implement `_upload_file_dialog()`: use `filedialog.askopenfilename()` to select file
      - Implement `_upload_file()`: read file, send upload request, send chunks with progress updates
      - Add progress bar widget (`ttk.Progressbar`) for upload indication
      - Display upload status in chat area: "Uploading: filename... 50%"
      - Files: `client/client_gui.py`
      - Verify: Run GUI client with `python client/client_gui.py` and verify button appears and file dialog opens

- [ ] 8. **Enhance GUI client with media display and download**
      - Modify `handle_message()` to process `MEDIA_MESSAGE` type
      - Display media messages with clickable download button/link using `tk.Button` embedded in text widget
      - Implement `_download_media()`: send download request, receive chunks, save to `downloads/` directory
      - Add download progress bar
      - Optional: Display image thumbnails using `PIL/Pillow` for image files (only if already in requirements)
      - Show success notification when download completes: use `messagebox.showinfo()`
      - Files: `client/client_gui.py`
      - Verify: Run GUI client with `python client/client_gui.py` and verify media messages display with download capability

- [ ] 9. **Create comprehensive media upload tests**
      - Create `tests/test_media_upload.py` following existing test patterns
      - Test file upload request validation: valid requests, invalid file types, oversized files
      - Test chunk transmission: single chunk, multiple chunks, out-of-order chunks
      - Test file reassembly: verify checksum calculation and validation
      - Test metadata storage: create, retrieve, concurrent access
      - Test download functionality: request file, receive chunks, reassemble
      - Test concurrent uploads: multiple clients uploading simultaneously
      - Test error cases: missing chunks, checksum mismatch, invalid media ID
      - Files: `tests/test_media_upload.py`
      - Verify: Run `pytest tests/test_media_upload.py -v` and ensure all tests pass

- [ ] 10. **Update documentation**
       - Update `docs/MESSAGE_PROTOCOL.md`: add media message type specifications with JSON examples, field descriptions, validation rules
       - Update `docs/ARCHITECTURE.md`: add media storage section with component diagram, data flow for uploads/downloads, security considerations
       - Update `README.md`: add media upload feature description, usage instructions for `/upload` and `/download` commands, GUI file picker instructions, example session
       - Update `docs/TESTING_GUIDE.md`: add media upload test scenarios, Wireshark filtering for media traffic, verification procedures
       - Add security note: document file type restrictions, size limits, sanitization measures
       - Files: `docs/MESSAGE_PROTOCOL.md`, `docs/ARCHITECTURE.md`, `README.md`, `docs/TESTING_GUIDE.md`
       - Verify: Review documentation for completeness, ensure examples are accurate, check markdown formatting renders correctly

- [ ] 11. **End-to-end integration testing**
       - Start server: `python server/server.py`
       - Connect two CLI clients in separate terminals
       - Upload a small test file (e.g., test.txt) from client 1 using `/upload test.txt`
       - Verify client 2 receives media notification
       - Download file on client 2 using `/download <media_id>`
       - Verify downloaded file matches original (compare checksums)
       - Test with GUI client: upload and download using buttons
       - Test error cases: upload invalid file type, upload oversized file, download non-existent media ID
       - Verify server logs show all operations
       - Verify metadata file created and populated correctly
       - Files: N/A (integration testing)
       - Verify: All upload/download operations complete successfully, files stored in correct directories, metadata accurate, checksums match

- [ ] 12. **Update requirements.txt if needed**
       - Check if any new dependencies were added during implementation
       - If image thumbnail preview added to GUI, add `Pillow` to requirements
       - Ensure `pytest` and testing dependencies remain
       - Files: `requirements.txt`
       - Verify: Run `pip install -r requirements.txt` in fresh virtual environment and ensure all dependencies install correctly

---

## Verification Commands

**Run all tests:**
```bash
pytest tests/ -v
```

**Run media-specific tests:**
```bash
pytest tests/test_media_upload.py -v
```

**Start server:**
```bash
cd server
python server.py
```

**Start CLI client:**
```bash
cd client
python client.py
```

**Start GUI client:**
```bash
cd client
python client_gui.py
```

**Check media directory structure:**
```bash
dir media /S /B
```

**Verify metadata file:**
```bash
type server\media_metadata.json
```

## Expected Outcomes

After implementation:
1. Users can upload files using `/upload <filepath>` in CLI or "Upload File" button in GUI
2. Files are chunked, transmitted, and reassembled with checksum verification
3. All connected clients receive media availability notifications
4. Users can download files using `/download <media_id>` in CLI or download buttons in GUI
5. Files stored in organized directory structure with UUID-based filenames
6. Metadata tracked in JSON file with thread-safe access
7. Security validations prevent malicious uploads
8. All existing tests continue to pass
9. New media functionality fully tested
10. Documentation updated with complete protocol specification and usage examples

## Notes

- **Backward Compatibility:** All existing message types (JOIN, MESSAGE, LEAVE, ERROR, USER_LIST) remain unchanged. New message types are additive.
- **Thread Safety:** Use `threading.Lock` for metadata file access to prevent race conditions during concurrent uploads.
- **Error Handling:** All media operations should fail gracefully with appropriate ERROR messages sent to clients.
- **File Size Limit:** Default 10MB limit defined in config. Adjustable via configuration.
- **Chunk Size:** 4KB chunks fit well within typical TCP MSS and existing buffer management.
- **Testing Strategy:** Unit tests for protocol/validation, integration tests for upload/download flow, manual testing for GUI components.
- **Security:** Educational implementation focuses on basic validation. Production would require additional measures (virus scanning, rate limiting, user quotas).
