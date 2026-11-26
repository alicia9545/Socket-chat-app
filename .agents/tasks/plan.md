# Implementation Plan: Multi-User TCP Chat Application

## Project Overview
This plan outlines the step-by-step implementation of a complete TCP chat application with server, client, UDP comparison tools, cloud deployment configuration, and comprehensive documentation for a university networking assignment.

## Prerequisites
- Python 3.8+ installed
- Git for version control
- Text editor/IDE
- Docker Desktop (for containerization)
- AWS account (for cloud deployment, free tier eligible)
- Basic understanding of TCP/IP networking

---

## Implementation Plan

- [ ] 1. **Create project structure and foundational files**
      Create the complete directory structure, .gitignore, requirements.txt, and README.md skeleton.
      Files to create:
      - .gitignore
      - requirements.txt
      - README.md (skeleton)
      - Directory structure: server/, client/, udp_comparison/, tests/, deployment/, docs/
      Verify: Run `dir /s /b` (Windows) to confirm all directories exist

- [ ] 2. **Implement message protocol specification and utilities**
      Define the JSON message protocol with types (JOIN, MESSAGE, LEAVE, ERROR, USER_LIST) and create protocol documentation.
      Files to create:
      - docs/MESSAGE_PROTOCOL.md
      - server/protocol.py (message validation and serialization utilities)
      Verify: Run `python server/protocol.py` (should include self-test/example usage)

- [ ] 3. **Implement server configuration and logging utilities**
      Create configuration management and structured logging system for server operations.
      Files to create:
      - server/config.py (port, host, max clients, timeout settings)
      - server/logger.py (timestamped logging with levels)
      Verify: Run `python server/logger.py` (should demonstrate logging capabilities)

- [ ] 4. **Implement TCP server core with connection handling**
      Build the main TCP server with socket creation, binding, listening, and accept loop using threading for concurrent clients.
      Files to create:
      - server/server.py (main server implementation with connection lifecycle)
      - server/client_handler.py (per-client connection thread handler)
      Verify: Run `python server/server.py` and confirm server starts, listens on configured port without errors

- [ ] 5. **Implement message framing and buffer management**
      Add newline-delimited JSON parsing with buffer accumulation to handle partial messages and multiple messages in single TCP read.
      Files to modify:
      - server/client_handler.py (add receive_message method with buffer management)
      - server/protocol.py (add frame_message and parse_frames functions)
      Verify: Run unit test `python tests/test_message_framing.py` (create test for split/combined messages)

- [ ] 6. **Implement server broadcast and user management**
      Add user registry, broadcast functionality to all connected clients, and handle JOIN/LEAVE messages.
      Files to modify:
      - server/server.py (add clients dict, broadcast method, user management)
      - server/client_handler.py (integrate JOIN/LEAVE handling)
      Verify: Start server, connect with telnet on two terminals, verify connection logs show multiple clients

- [ ] 7. **Implement TCP client with send/receive threads**
      Create client application with separate threads for sending user input and receiving server messages.
      Files to create:
      - client/client.py (main client with threading, socket connection, username prompt)
      Verify: Run `python client/client.py`, connect to server, verify bidirectional communication

- [ ] 8. **Implement client message display and formatting**
      Add timestamp formatting, message display with username, and handle special message types (JOIN, LEAVE, ERROR).
      Files to modify:
      - client/client.py (add format_message, display_message methods)
      Verify: Run client, send messages, verify format matches `[HH:MM:SS] username: message`

- [ ] 9. **Implement error handling and graceful disconnection**
      Add comprehensive error handling for network errors, invalid input, server shutdown, and client disconnection scenarios.
      Files to modify:
      - server/server.py (add shutdown handler, cleanup on KeyboardInterrupt)
      - server/client_handler.py (handle socket errors, broken connections)
      - client/client.py (handle connection refused, server disconnect, reconnection logic)
      Verify: Run server and client, test Ctrl+C on server, verify clients detect disconnection gracefully

- [ ] 10. **Implement input validation and message sanitization**
       Add validation for usernames (length, characters), message content (length limits), and malformed JSON handling.
       Files to modify:
       - server/protocol.py (add validate_username, validate_message, sanitize_input functions)
       - server/client_handler.py (validate before broadcast)
       - client/client.py (validate before send)
       Verify: Run `python tests/test_server.py` with test cases for invalid usernames, oversized messages, malformed JSON

- [ ] 11. **Implement UDP sender for comparison study**
       Create UDP sender that transmits 100 numbered messages to demonstrate UDP behavior.
       Files to create:
       - udp_comparison/udp_sender.py (send numbered messages with timestamps)
       Verify: Run `python udp_comparison/udp_sender.py --host localhost --port 5556` without errors

- [ ] 12. **Implement UDP receiver with statistics tracking**
       Create UDP receiver that counts received messages, tracks order, calculates packet loss and latency.
       Files to create:
       - udp_comparison/udp_receiver.py (receive, track statistics, output summary)
       Verify: Run receiver in one terminal, sender in another, verify statistics output shows counts and order

- [ ] 13. **Implement UDP vs TCP comparison test script**
       Create automated test that runs TCP baseline and UDP test, compares results in table format.
       Files to create:
       - udp_comparison/comparison_test.py (orchestrate tests, generate comparison report)
       Verify: Run `python udp_comparison/comparison_test.py`, verify generates comparison table with packet loss, order, latency

- [ ] 14. **Create comprehensive test suite**
       Implement unit and integration tests for message framing, concurrent clients, protocol validation, and reconnection scenarios.
       Files to create:
       - tests/test_server.py (server lifecycle, user management, broadcast)
       - tests/test_message_framing.py (partial messages, multiple messages, buffer management)
       - tests/test_concurrent_clients.py (3+ clients, simultaneous messaging, join/leave during chat)
       - tests/test_protocol.py (validation functions, message serialization)
       Verify: Run `python -m pytest tests/` and confirm all tests pass

- [ ] 15. **Create Docker configuration for containerized deployment**
       Build Dockerfile and docker-compose.yml for easy server deployment with environment-based configuration.
       Files to create:
       - deployment/Dockerfile (Python base, copy code, expose port, CMD server)
       - deployment/docker-compose.yml (server service, port mapping, environment variables)
       - deployment/.env.example (template for configuration)
       Verify: Run `docker-compose -f deployment/docker-compose.yml build` successfully builds image

- [ ] 16. **Create AWS deployment documentation and configuration**
       Document EC2 instance setup, security group configuration, deployment steps, and cost estimates.
       Files to create:
       - deployment/aws_deploy.md (step-by-step EC2 setup, SSH access, app deployment)
       - deployment/security_groups.json (inbound rules: TCP 5555 from 0.0.0.0/0, SSH from your IP)
       - deployment/startup.sh (script to install Python, clone repo, run server)
       Verify: Review documentation for completeness, verify JSON is valid with `python -m json.tool deployment/security_groups.json`

- [ ] 17. **Create architecture documentation with diagrams**
       Document system architecture, component interaction, message flow, and network topology.
       Files to create:
       - docs/ARCHITECTURE.md (component diagram, client-server interaction, threading model)
       - docs/DEPLOYMENT_GUIDE.md (local, Docker, and AWS deployment instructions)
       Verify: Review documentation, ensure all technical decisions are explained

- [ ] 18. **Create testing and experimentation guide**
       Document how to use Wireshark for packet capture, network simulation with tc/netem, and test scenarios.
       Files to create:
       - docs/TESTING_GUIDE.md (Wireshark filters, packet capture commands, test scenarios)
       - docs/EXPERIMENTS.md (network simulation: latency, packet loss, bandwidth limits)
       Verify: Review documentation for clarity and completeness

- [ ] 19. **Implement optional GUI client (bonus feature)**
       Create a simple Tkinter-based GUI client for enhanced user experience.
       Files to create:
       - client/client_gui.py (Tkinter interface with message display area, input field, send button)
       Verify: Run `python client/client_gui.py`, verify GUI opens and connects to server

- [ ] 20. **Complete README.md with setup and usage instructions**
       Write comprehensive README with project overview, features, setup instructions, usage examples, and troubleshooting.
       Files to modify:
       - README.md (add all sections: Overview, Features, Installation, Usage, Testing, Deployment, Contributing)
       Verify: Review README for completeness, test all commands listed in setup instructions

- [ ] 21. **Create template report structure for academic submission**
       Provide a template document structure for the assignment report with sections for each requirement.
       Files to create:
       - docs/REPORT_TEMPLATE.md (sections: Introduction, Architecture, Implementation, Testing, Results, Conclusion)
       Verify: Review template covers all assignment requirements

- [ ] 22. **Final integration testing and documentation review**
       Run complete end-to-end tests with multiple clients, UDP comparison, verify all documentation is accurate and complete.
       Test scenarios:
       - Start server, connect 3+ clients simultaneously
       - Test client joining while others are chatting
       - Test malformed input handling
       - Test graceful shutdown and reconnection
       - Run UDP comparison and verify results
       - Build Docker image and test containerized deployment
       Verify: All test scenarios pass, documentation matches actual behavior, all files in requirements are created

---

## Implementation Order Rationale

1. **Foundation First (Steps 1-3)**: Establish project structure, dependencies, and core utilities before writing application logic
2. **Server Before Client (Steps 4-6)**: Server is the central component; implement and test it first
3. **Client Integration (Steps 7-8)**: Build client once server is functional to enable end-to-end testing
4. **Robustness (Steps 9-10)**: Add error handling and validation after basic functionality works
5. **UDP Comparison (Steps 11-13)**: Independent from TCP chat, can be built after core functionality
6. **Testing (Step 14)**: Formalize tests once all features are implemented
7. **Deployment (Steps 15-16)**: Package and deploy after application is complete and tested
8. **Documentation (Steps 17-21)**: Document throughout but finalize after implementation is complete
9. **Integration Verification (Step 22)**: Final validation before submission

## Key Dependencies

- **Step 5 depends on Steps 2, 4**: Message framing requires protocol definition and server structure
- **Step 6 depends on Steps 4, 5**: Broadcast requires server core and message handling
- **Step 7 depends on Steps 2, 6**: Client requires protocol and functional server
- **Step 9 depends on Steps 6, 7**: Error handling requires complete server and client
- **Step 14 depends on Steps 1-10**: Tests require all core functionality
- **Step 15 depends on Steps 1-10**: Docker deployment requires working application
- **Step 22 depends on all previous steps**: Final verification requires complete implementation

## Testing Approach

Each step includes inline verification to catch issues early. The formal test suite (Step 14) covers:

1. **Unit Tests**: Protocol validation, message framing, configuration
2. **Integration Tests**: Client-server communication, concurrent connections
3. **System Tests**: End-to-end scenarios with multiple clients
4. **Comparison Tests**: TCP vs UDP behavior analysis

## Success Criteria

The implementation is complete when:
- ✅ Server accepts 3+ concurrent clients
- ✅ Messages are correctly framed and delivered to all clients
- ✅ Clients can join/leave without disrupting others
- ✅ Error handling prevents crashes from invalid input
- ✅ UDP comparison demonstrates packet loss and ordering differences
- ✅ Docker image builds and runs successfully
- ✅ AWS deployment documentation is complete and tested
- ✅ All tests pass
- ✅ Documentation is comprehensive and accurate

## Estimated Timeline

- **Core TCP Chat (Steps 1-10)**: 8-12 hours
- **UDP Comparison (Steps 11-13)**: 2-3 hours
- **Testing (Step 14)**: 3-4 hours
- **Deployment (Steps 15-16)**: 2-3 hours
- **Documentation (Steps 17-21)**: 4-5 hours
- **Final Verification (Step 22)**: 2-3 hours
- **Total**: 21-30 hours

## Notes for Implementation

- Use Python 3.8+ features for type hints and modern syntax
- Keep educational clarity in mind: comment complex networking concepts
- Follow PEP 8 style guidelines
- Use environment variables for all configuration (never hardcode)
- Log all significant events for debugging and demonstration
- Test frequently during implementation
- Commit working code at each step completion
