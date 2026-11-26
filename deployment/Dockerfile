# TCP Chat Server Docker Image
# Multi-stage build for minimal final image

FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Copy server code
COPY server/ ./server/

# Expose the chat server port
EXPOSE 5555

# Set environment variables (can be overridden at runtime)
ENV CHAT_HOST=0.0.0.0
ENV CHAT_PORT=5555
ENV CHAT_MAX_CLIENTS=10
ENV CHAT_LOG_LEVEL=INFO

# Create non-root user for security
RUN useradd -m -u 1000 chatuser && \
    chown -R chatuser:chatuser /app

USER chatuser

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import socket; s = socket.socket(); s.connect(('localhost', 5555)); s.close()" || exit 1

# Run the server
CMD ["python", "server/server.py"]
