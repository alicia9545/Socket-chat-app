"""
TCP Chat Client with GUI

Tkinter-based graphical chat client with message display area,
input field, and send button.
"""

import socket
import threading
import json
import os
import hashlib
import base64
from datetime import datetime
import tkinter as tk
from tkinter import scrolledtext, messagebox, simpledialog, filedialog, ttk
from typing import Dict
import sys


class ChatGUI:
    """GUI Chat Client using Tkinter"""
    
    def __init__(self, root):
        """Initialize the GUI"""
        self.root = root
        self.root.title("TCP Chat Client")
        self.root.geometry("600x500")
        
        self.socket = None
        self.username = None
        self.running = False
        self.buffer = ""
        
        # Media functionality
        self.chunk_size = 4096
        self.downloads_dir = "downloads"
        self.active_downloads: Dict[str, Dict] = {}
        os.makedirs(self.downloads_dir, exist_ok=True)
        
        # Configure grid weights for resizing
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1)
        
        self.setup_ui()
        
        # Connect on startup
        self.root.after(100, self.connect_to_server)
    
    def setup_ui(self):
        """Create the user interface"""
        # Main frame
        main_frame = tk.Frame(self.root)
        main_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        main_frame.grid_rowconfigure(0, weight=1)
        main_frame.grid_columnconfigure(0, weight=1)
        
        # Chat display area (scrollable text)
        self.chat_display = scrolledtext.ScrolledText(
            main_frame,
            wrap=tk.WORD,
            width=60,
            height=20,
            state=tk.DISABLED,
            font=("Consolas", 10)
        )
        self.chat_display.grid(row=0, column=0, columnspan=2, sticky="nsew", pady=(0, 10))
        
        # Configure text tags for styling
        self.chat_display.tag_config("system", foreground="blue")
        self.chat_display.tag_config("error", foreground="red")
        self.chat_display.tag_config("self", foreground="green")
        
        # Input frame
        input_frame = tk.Frame(main_frame)
        input_frame.grid(row=1, column=0, columnspan=2, sticky="ew")
        input_frame.grid_columnconfigure(0, weight=1)
        
        # Message input field
        self.message_input = tk.Entry(
            input_frame,
            font=("Arial", 11)
        )
        self.message_input.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        self.message_input.bind("<Return>", lambda e: self.send_message())
        
        # Send button
        self.send_button = tk.Button(
            input_frame,
            text="Send",
            command=self.send_message,
            width=10,
            bg="#4CAF50",
            fg="white",
            font=("Arial", 10, "bold")
        )
        self.send_button.grid(row=0, column=1)
        
        # Status bar
        self.status_label = tk.Label(
            main_frame,
            text="Not connected",
            anchor=tk.W,
            relief=tk.SUNKEN,
            bg="#f0f0f0"
        )
        self.status_label.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))
    
    def connect_to_server(self):
        """Connect to chat server"""
        # Get server details
        host = simpledialog.askstring("Server", "Enter server host:", initialvalue="localhost")
        if not host:
            self.root.destroy()
            return
        
        port = simpledialog.askinteger("Server", "Enter server port:", initialvalue=5555)
        if not port:
            self.root.destroy()
            return
        
        # Get username
        self.username = simpledialog.askstring("Username", "Enter your username:")
        if not self.username:
            self.root.destroy()
            return
        
        # Connect
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((host, port))
            
            self.display_message(f"Connected to {host}:{port}", "system")
            self.update_status(f"Connected as {self.username}")
            self.root.title(f"TCP Chat - {self.username}")
            
            # Send JOIN message
            self.send_join()
            
            # Start receive thread
            self.running = True
            receive_thread = threading.Thread(target=self.receive_messages, daemon=True)
            receive_thread.start()
            
            # Focus on input field
            self.message_input.focus()
        
        except Exception as e:
            messagebox.showerror("Connection Error", f"Failed to connect: {e}")
            self.root.destroy()
    
    def send_join(self):
        """Send JOIN message to server"""
        join_msg = {
            "type": "JOIN",
            "username": self.username,
            "timestamp": datetime.now().isoformat()
        }
        self.send_to_server(join_msg)
    
    def send_to_server(self, message_dict):
        """Send message to server"""
        try:
            json_str = json.dumps(message_dict) + '\n'
            self.socket.sendall(json_str.encode('utf-8'))
        except Exception as e:
            self.display_message(f"Send error: {e}", "error")
    
    def send_message(self):
        """Send chat message"""
        message_text = self.message_input.get().strip()
        
        if not message_text:
            return
        
        # Clear input
        self.message_input.delete(0, tk.END)
        
        # Check for /quit command
        if message_text == "/quit":
            self.disconnect()
            return
        
        # Send message
        chat_msg = {
            "type": "MESSAGE",
            "username": self.username,
            "content": message_text,
            "timestamp": datetime.now().isoformat()
        }
        
        self.send_to_server(chat_msg)
    
    def receive_messages(self):
        """Receive messages from server (runs in thread)"""
        while self.running:
            try:
                data = self.socket.recv(4096)
                
                if not data:
                    self.running = False
                    self.root.after(0, lambda: self.display_message("Server closed connection", "error"))
                    break
                
                # Add to buffer
                self.buffer += data.decode('utf-8')
                
                # Parse complete messages
                while '\n' in self.buffer:
                    line, self.buffer = self.buffer.split('\n', 1)
                    
                    if line.strip():
                        try:
                            message = json.loads(line)
                            # Update GUI from main thread
                            self.root.after(0, lambda m=message: self.handle_message(m))
                        except json.JSONDecodeError as e:
                            pass
            
            except Exception as e:
                if self.running:
                    self.root.after(0, lambda: self.display_message(f"Connection error: {e}", "error"))
                break
    
    def handle_message(self, message):
        """Process received message"""
        msg_type = message.get("type")
        
        if msg_type == "JOIN":
            username = message.get("username")
            if username == self.username:
                self.display_message(f"You joined the chat", "system")
            else:
                self.display_message(f"{username} joined the chat", "system")
        
        elif msg_type == "MESSAGE":
            username = message.get("username")
            content = message.get("content")
            timestamp = self.format_time(message.get("timestamp"))
            
            if username == self.username:
                self.display_message(f"[{timestamp}] You: {content}", "self")
            else:
                self.display_message(f"[{timestamp}] {username}: {content}")
        
        elif msg_type == "LEAVE":
            username = message.get("username")
            self.display_message(f"{username} left the chat", "system")
        
        elif msg_type == "ERROR":
            error_msg = message.get("message")
            self.display_message(f"Error: {error_msg}", "error")
        
        elif msg_type == "USER_LIST":
            users = message.get("users", [])
            count = message.get("count", len(users))
            self.display_message(f"Online users ({count}): {', '.join(users)}", "system")
    
    def display_message(self, message, tag=None):
        """Display message in chat area"""
        self.chat_display.config(state=tk.NORMAL)
        
        if tag:
            self.chat_display.insert(tk.END, message + "\n", tag)
        else:
            self.chat_display.insert(tk.END, message + "\n")
        
        self.chat_display.see(tk.END)  # Auto-scroll to bottom
        self.chat_display.config(state=tk.DISABLED)
    
    def format_time(self, timestamp):
        """Format timestamp for display"""
        if not timestamp:
            return datetime.now().strftime('%H:%M:%S')
        
        try:
            dt = datetime.fromisoformat(timestamp)
            return dt.strftime('%H:%M:%S')
        except:
            return datetime.now().strftime('%H:%M:%S')
    
    def update_status(self, text):
        """Update status bar"""
        self.status_label.config(text=text)
    
    def disconnect(self):
        """Disconnect from server"""
        self.running = False
        
        if self.socket:
            # Send LEAVE message
            leave_msg = {
                "type": "LEAVE",
                "username": self.username,
                "timestamp": datetime.now().isoformat()
            }
            try:
                self.send_to_server(leave_msg)
            except:
                pass
            
            # Close socket
            try:
                self.socket.close()
            except:
                pass
        
        self.display_message("Disconnected from server", "system")
        self.update_status("Disconnected")
        
        # Close window
        self.root.after(1000, self.root.destroy)
    
    def on_closing(self):
        """Handle window close"""
        if messagebox.askokcancel("Quit", "Do you want to quit?"):
            self.disconnect()


def main():
    """Main entry point"""
    root = tk.Tk()
    app = ChatGUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()
