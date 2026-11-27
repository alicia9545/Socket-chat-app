#!/bin/bash
# Startup script for TCP Chat Server on Linux

set -e

echo "=================================="
echo "TCP Chat Server Startup Script"
echo "=================================="
echo ""

# Check Python version
echo "Checking Python version..."
python3 --version || {
    echo "Error: Python 3 not found. Installing..."
    sudo apt-get update
    sudo apt-get install -y python3 python3-pip
}

# Navigate to project directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
cd "$PROJECT_DIR"

echo "Project directory: $PROJECT_DIR"
echo ""

# Install dependencies (if any)
if [ -f "requirements.txt" ]; then
    echo "Installing dependencies..."
    pip3 install -r requirements.txt
fi

# Check if running in screen/tmux
if [ -z "$STY" ] && [ -z "$TMUX" ]; then
    echo "Warning: Not running in screen or tmux"
    echo "Server will stop when SSH session ends"
    echo ""
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo ""
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Cancelled. Start with: screen -S chatserver bash startup.sh"
        exit 1
    fi
fi

# Set environment variables if .env exists
if [ -f ".env" ]; then
    echo "Loading environment from .env"
    export $(cat .env | grep -v '^#' | xargs)
fi

# Start server
echo "Starting TCP Chat Server..."
echo "=================================="
echo ""

cd server
python3 server.py
