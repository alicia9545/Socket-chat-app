

import socket
import threading
import json
from datetime import datetime
import tkinter as tk
from tkinter import scrolledtext, messagebox, simpledialog, font
import sys


class ModernChatGUI:
    """Modern chat client with WhatsApp-style UI"""
    
    def __init__(self, root):
        """Initialize the modern GUI"""
        self.root = root
        self.root.title("Chat Application")
        self.root.geometry("900x600")
        self.root.minsize(700, 500)
        
        # Color scheme (WhatsApp-inspired)
        self.bg_color = "#ECE5DD"  # Light beige background
        self.sidebar_color = "#2A2F32"  # Dark sidebar
        self.header_color = "#075E54"  # Teal header
        self.my_message_color = "#DCF8C6"  # Light green for sent messages
        self.their_message_color = "#FFFFFF"  # White for received messages
        self.text_color = "#000000"
        self.secondary_text = "#667781"
        
        self.socket = None
        self.username = None
        self.running = False
        self.buffer = ""
        self.online_users = []
        
        self.setup_ui()
        
        # Connect on startup
        self.root.after(100, self.connect_to_server)
    
    def setup_ui(self):
        """Create the modern user interface"""
        # Configure root grid
        self.root.configure(bg=self.bg_color)
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(1, weight=1)
        
        # Create sidebar
        self.create_sidebar()
        
        # Create main chat area
        self.create_chat_area()
    
    def create_sidebar(self):
        """Create left sidebar with user list"""
        sidebar = tk.Frame(self.root, bg=self.sidebar_color, width=250)
        sidebar.grid(row=0, column=0, sticky="ns")
        sidebar.grid_propagate(False)
        
        # Sidebar header
        header = tk.Frame(sidebar, bg=self.header_color, height=60)
        header.pack(fill=tk.X)
        
        title_label = tk.Label(
            header,
            text="💬 TCP Chat",
            font=("Segoe UI", 16, "bold"),
            bg=self.header_color,
            fg="white",
            pady=15
        )
        title_label.pack()
        
        # User info section
        user_frame = tk.Frame(sidebar, bg=self.sidebar_color)
        user_frame.pack(fill=tk.X, padx=15, pady=15)
        
        self.user_label = tk.Label(
            user_frame,
            text="👤 Not connected",
            font=("Segoe UI", 12),
            bg=self.sidebar_color,
            fg="white",
            anchor=tk.W
        )
        self.user_label.pack(fill=tk.X)
        
        # Separator
        separator = tk.Frame(sidebar, bg="#34393C", height=1)
        separator.pack(fill=tk.X, padx=10)
        
        # Online users label
        online_label = tk.Label(
            sidebar,
            text="Online Users",
            font=("Segoe UI", 10, "bold"),
            bg=self.sidebar_color,
            fg="#8696A0",
            anchor=tk.W,
            padx=15,
            pady=10
        )
        online_label.pack(fill=tk.X)
        
        # Users list
        users_frame = tk.Frame(sidebar, bg=self.sidebar_color)
        users_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        self.users_listbox = tk.Listbox(
            users_frame,
            bg=self.sidebar_color,
            fg="white",
            font=("Segoe UI", 11),
            selectbackground="#075E54",
            selectforeground="white",
            relief=tk.FLAT,
            highlightthickness=0,
            activestyle='none'
        )
        self.users_listbox.pack(fill=tk.BOTH, expand=True)
        
        # Footer
        footer = tk.Frame(sidebar, bg=self.sidebar_color, height=40)
        footer.pack(fill=tk.X, side=tk.BOTTOM)
        
        self.status_label = tk.Label(
            footer,
            text="● Offline",
            font=("Segoe UI", 9),
            bg=self.sidebar_color,
            fg="#8696A0",
            pady=10
        )
        self.status_label.pack()
    
    def create_chat_area(self):
        """Create main chat area"""
        chat_frame = tk.Frame(self.root, bg=self.bg_color)
        chat_frame.grid(row=0, column=1, sticky="nsew")
        chat_frame.grid_rowconfigure(1, weight=1)
        chat_frame.grid_columnconfigure(0, weight=1)
        
        # Chat header
        self.create_chat_header(chat_frame)
        
        # Messages area
        self.create_messages_area(chat_frame)
        
        # Input area
        self.create_input_area(chat_frame)
    
    def create_chat_header(self, parent):
        """Create chat header"""
        header = tk.Frame(parent, bg=self.header_color, height=60)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        
        # Group chat info
        info_frame = tk.Frame(header, bg=self.header_color)
        info_frame.pack(side=tk.LEFT, padx=20, pady=10)
        
        self.chat_title = tk.Label(
            info_frame,
            text="Group Chat",
            font=("Segoe UI", 14, "bold"),
            bg=self.header_color,
            fg="white"
        )
        self.chat_title.pack(anchor=tk.W)
        
        self.online_count = tk.Label(
            info_frame,
            text="0 members online",
            font=("Segoe UI", 9),
            bg=self.header_color,
            fg="#B2DFDB"
        )
        self.online_count.pack(anchor=tk.W)
    
    def create_messages_area(self, parent):
        """Create scrollable messages area"""
        # Messages container with custom canvas for message bubbles
        messages_container = tk.Frame(parent, bg=self.bg_color)
        messages_container.grid(row=1, column=0, sticky="nsew", padx=0, pady=0)
        messages_container.grid_rowconfigure(0, weight=1)
        messages_container.grid_columnconfigure(0, weight=1)
        
        # Canvas and scrollbar for messages
        self.canvas = tk.Canvas(messages_container, bg=self.bg_color, highlightthickness=0)
        scrollbar = tk.Scrollbar(messages_container, command=self.canvas.yview)
        
        self.messages_frame = tk.Frame(self.canvas, bg=self.bg_color)
        
        self.canvas.create_window((0, 0), window=self.messages_frame, anchor=tk.NW, tags="messages_frame")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        
        self.canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        
        # Bind canvas resize
        self.messages_frame.bind("<Configure>", self.on_messages_frame_configure)
        self.canvas.bind("<Configure>", self.on_canvas_configure)
    
    def on_messages_frame_configure(self, event):
        """Update scroll region when messages frame size changes"""
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        self.canvas.yview_moveto(1.0)  # Auto-scroll to bottom
    
    def on_canvas_configure(self, event):
        """Update messages frame width when canvas resizes"""
        self.canvas.itemconfig("messages_frame", width=event.width)
    
    def create_input_area(self, parent):
        """Create message input area"""
        input_container = tk.Frame(parent, bg="#F0F0F0", height=70)
        input_container.grid(row=2, column=0, sticky="ew")
        input_container.grid_propagate(False)
        input_container.grid_columnconfigure(0, weight=1)
        
        # Input frame
        input_frame = tk.Frame(input_container, bg="#FFFFFF", relief=tk.FLAT)
        input_frame.grid(row=0, column=0, sticky="ew", padx=15, pady=15)
        input_frame.grid_columnconfigure(0, weight=1)
        
        # Message input
        self.message_input = tk.Text(
            input_frame,
            height=1,
            font=("Segoe UI", 11),
            wrap=tk.WORD,
            relief=tk.FLAT,
            bg="#FFFFFF",
            fg=self.text_color,
            insertbackground=self.text_color
        )
        self.message_input.grid(row=0, column=0, sticky="ew", padx=15, pady=10)
        self.message_input.bind("<Return>", self.on_enter_press)
        self.message_input.bind("<Shift-Return>", lambda e: None)  # Allow Shift+Enter for newline
        
        # Send button
        self.send_button = tk.Button(
            input_frame,
            text="Send ➤",
            command=self.send_message,
            font=("Segoe UI", 11, "bold"),
            bg=self.header_color,
            fg="white",
            relief=tk.FLAT,
            cursor="hand2",
            padx=20,
            pady=10
        )
        self.send_button.grid(row=0, column=1, padx=(0, 15))
    
    def on_enter_press(self, event):
        """Handle Enter key press"""
        if not event.state & 0x1:  # If Shift is not pressed
            self.send_message()
            return "break"  # Prevent newline
        return None  # Allow Shift+Enter for newline
    
    def add_message_bubble(self, username, message, timestamp, is_self=False, is_system=False):
        """Add a message bubble to the chat"""
        # Container for alignment
        container = tk.Frame(self.messages_frame, bg=self.bg_color)
        container.pack(fill=tk.X, padx=10, pady=5)
        
        if is_system:
            # System message (centered)
            system_label = tk.Label(
                container,
                text=message,
                font=("Segoe UI", 9),
                bg="#D4E7F5",
                fg="#555555",
                padx=15,
                pady=5,
                relief=tk.FLAT
            )
            system_label.pack()
        else:
            # Message bubble frame
            bubble_frame = tk.Frame(container, bg=self.bg_color)
            
            if is_self:
                bubble_frame.pack(side=tk.RIGHT, anchor=tk.E)
                bubble_color = self.my_message_color
            else:
                bubble_frame.pack(side=tk.LEFT, anchor=tk.W)
                bubble_color = self.their_message_color
            
            # Username label (only for others)
            if not is_self:
                username_label = tk.Label(
                    bubble_frame,
                    text=username,
                    font=("Segoe UI", 9, "bold"),
                    bg=self.bg_color,
                    fg=self.header_color,
                    anchor=tk.W
                )
                username_label.pack(anchor=tk.W, padx=5)
            
            # Message bubble
            bubble = tk.Frame(bubble_frame, bg=bubble_color, relief=tk.FLAT)
            bubble.pack(anchor=tk.E if is_self else tk.W)
            
            # Message text
            message_label = tk.Label(
                bubble,
                text=message,
                font=("Segoe UI", 11),
                bg=bubble_color,
                fg=self.text_color,
                wraplength=400,
                justify=tk.LEFT,
                padx=12,
                pady=8
            )
            message_label.pack()
            
            # Timestamp
            time_label = tk.Label(
                bubble,
                text=timestamp,
                font=("Segoe UI", 8),
                bg=bubble_color,
                fg=self.secondary_text,
                padx=12,
                pady=(0, 5)
            )
            time_label.pack(anchor=tk.E)
    
    def connect_to_server(self):
        """Connect to chat server"""
        # Get server details
        host = simpledialog.askstring(
            "Connect to Server",
            "Enter server address:",
            initialvalue="localhost",
            parent=self.root
        )
        if not host:
            self.root.destroy()
            return
        
        port = simpledialog.askinteger(
            "Connect to Server",
            "Enter server port:",
            initialvalue=5555,
            parent=self.root
        )
        if not port:
            self.root.destroy()
            return
        
        # Get username
        self.username = simpledialog.askstring(
            "Choose Username",
            "Enter your username:",
            parent=self.root
        )
        if not self.username:
            self.root.destroy()
            return
        
        # Connect
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((host, port))
            
            self.add_message_bubble("System", f"Connected to {host}:{port}", self.get_time(), is_system=True)
            self.update_status("online")
            self.user_label.config(text=f"👤 {self.username}")
            self.root.title(f"Chat - {self.username}")
            
            # Send JOIN message
            self.send_join()
            
            # Start receive thread
            self.running = True
            receive_thread = threading.Thread(target=self.receive_messages, daemon=True)
            receive_thread.start()
            
            # Focus on input field
            self.message_input.focus()
        
        except Exception as e:
            messagebox.showerror("Connection Error", f"Failed to connect:\n{e}")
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
            self.add_message_bubble("System", f"Send error: {e}", self.get_time(), is_system=True)
    
    def send_message(self):
        """Send chat message"""
        message_text = self.message_input.get("1.0", tk.END).strip()
        
        if not message_text:
            return
        
        # Clear input
        self.message_input.delete("1.0", tk.END)
        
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
                    self.root.after(0, lambda: self.add_message_bubble(
                        "System", "Server closed connection", self.get_time(), is_system=True
                    ))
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
                        except json.JSONDecodeError:
                            pass
            
            except Exception as e:
                if self.running:
                    self.root.after(0, lambda: self.add_message_bubble(
                        "System", f"Connection error: {e}", self.get_time(), is_system=True
                    ))
                break
    
    def handle_message(self, message):
        """Process received message"""
        msg_type = message.get("type")
        
        if msg_type == "JOIN":
            username = message.get("username")
            if username == self.username:
                self.add_message_bubble("System", "You joined the chat", self.get_time(), is_system=True)
            else:
                self.add_message_bubble("System", f"{username} joined", self.get_time(), is_system=True)
                if username not in self.online_users:
                    self.online_users.append(username)
                    self.update_users_list()
        
        elif msg_type == "MESSAGE":
            username = message.get("username")
            content = message.get("content")
            timestamp = self.format_time(message.get("timestamp"))
            
            is_self = (username == self.username)
            self.add_message_bubble(username, content, timestamp, is_self=is_self)
        
        elif msg_type == "LEAVE":
            username = message.get("username")
            self.add_message_bubble("System", f"{username} left", self.get_time(), is_system=True)
            if username in self.online_users:
                self.online_users.remove(username)
                self.update_users_list()
        
        elif msg_type == "ERROR":
            error_msg = message.get("message")
            self.add_message_bubble("System", f"Error: {error_msg}", self.get_time(), is_system=True)
        
        elif msg_type == "USER_LIST":
            users = message.get("users", [])
            self.online_users = [u for u in users if u != self.username]
            self.update_users_list()
            self.online_count.config(text=f"{len(users)} member{'s' if len(users) != 1 else ''} online")
    
    def update_users_list(self):
        """Update the users list in sidebar"""
        self.users_listbox.delete(0, tk.END)
        for user in sorted(self.online_users):
            self.users_listbox.insert(tk.END, f"  👤  {user}")
        
        self.online_count.config(text=f"{len(self.online_users) + 1} member{'s' if len(self.online_users) != 0 else ''} online")
    
    def get_time(self):
        """Get current time formatted"""
        return datetime.now().strftime('%I:%M %p')
    
    def format_time(self, timestamp):
        """Format timestamp for display"""
        if not timestamp:
            return self.get_time()
        
        try:
            dt = datetime.fromisoformat(timestamp)
            return dt.strftime('%I:%M %p')
        except:
            return self.get_time()
    
    def update_status(self, status):
        """Update status indicator"""
        if status == "online":
            self.status_label.config(text="● Online", fg="#25D366")
        else:
            self.status_label.config(text="● Offline", fg="#8696A0")
    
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
        
        self.add_message_bubble("System", "Disconnected", self.get_time(), is_system=True)
        self.update_status("offline")
        
        # Close window
        self.root.after(1000, self.root.destroy)
    
    def on_closing(self):
        """Handle window close"""
        if messagebox.askokcancel("Quit", "Leave the chat?"):
            self.disconnect()


def main():
    """Main entry point"""
    root = tk.Tk()
    app = ModernChatGUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()
