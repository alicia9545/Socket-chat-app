# AWS EC2 Deployment Guide

Complete guide for deploying the TCP Chat Application on Amazon Web Services EC2.

## Overview

This guide walks through deploying the chat server on an AWS EC2 instance, making it accessible from the internet for testing and demonstration purposes.

**Instance Type:** t2.micro (Free Tier eligible)  
**Operating System:** Ubuntu 22.04 LTS  
**Estimated Cost:** $0/month (Free Tier) or ~$8-10/month after first year

## Prerequisites

- AWS account (create at [aws.amazon.com](https://aws.amazon.com/))
- SSH client (built-in on Linux/Mac, PuTTY or Git Bash on Windows)
- Basic command line knowledge

## Step-by-Step Deployment

### Step 1: Launch EC2 Instance

1. **Sign in to AWS Console:**
   - Go to [console.aws.amazon.com](https://console.aws.amazon.com/)
   - Navigate to EC2 Dashboard

2. **Launch Instance:**
   - Click "Launch Instance"
   - **Name:** `tcp-chat-server`

3. **Choose AMI (Amazon Machine Image):**
   - Select "Ubuntu Server 22.04 LTS (HVM), SSD Volume Type"
   - Architecture: 64-bit (x86)

4. **Choose Instance Type:**
   - Select `t2.micro` (Free Tier eligible: 1 vCPU, 1 GB RAM)
   - Click "Next"

5. **Configure Instance:**
   - Use default VPC and subnet
   - Auto-assign Public IP: Enable

6. **Add Storage:**
   - Root volume: 8 GB gp3 (default is sufficient)

7. **Add Tags (optional):**
   - Key: `Name`, Value: `TCP Chat Server`
   - Key: `Project`, Value: `Networking Assignment`

8. **Configure Security Group:**
   - Create new security group: `tcp-chat-server-sg`
   - Add rules (see Step 2 below)

9. **Key Pair:**
   - Create new key pair or select existing
   - **Name:** `chat-server-key`
   - Type: RSA
   - Format: `.pem` (Linux/Mac) or `.ppk` (Windows/PuTTY)
   - **Download and save the key file securely**
   - **Important:** You cannot download this again!

10. **Launch:**
    - Click "Launch Instance"
    - Wait for instance state to become "Running"
    - Note the Public IPv4 address

### Step 2: Configure Security Group

**Inbound Rules:**

| Type | Protocol | Port Range | Source | Description |
|------|----------|------------|--------|-------------|
| SSH | TCP | 22 | My IP | SSH access from your IP only |
| Custom TCP Rule | TCP | 5555 | Anywhere (0.0.0.0/0, ::/0) | Chat server port |

**To set "My IP" automatically:**
- Select "My IP" from dropdown - AWS automatically detects your IP

**Outbound Rules:**
- Leave as default (Allow all)

**Security Best Practices:**
- ✅ Restrict SSH to your IP only
- ✅ Use strong key pairs
- ⚠️ Chat port 5555 must be open to 0.0.0.0/0 for public access
- Consider using Elastic IP for stable address

### Step 3: Connect to Instance

**Find connection details:**
- Select instance in EC2 console
- Click "Connect"
- Note the Public IPv4 address (e.g., `54.123.45.67`)

**Linux/Mac/Git Bash:**
```bash
# Set key permissions (required)
chmod 400 chat-server-key.pem

# Connect
ssh -i chat-server-key.pem ubuntu@54.123.45.67
```

**Windows (PuTTY):**
1. Convert `.pem` to `.ppk`:
   - Open PuTTYgen
   - Load → select `.pem` file
   - Save private key → save as `.ppk`

2. Connect with PuTTY:
   - Host: `ubuntu@54.123.45.67`
   - Port: 22
   - Connection → SSH → Auth → Browse → select `.ppk` file
   - Open

**First connection:**
```bash
# Type 'yes' to accept the host key
The authenticity of host '54.123.45.67' can't be established.
Are you sure you want to continue connecting (yes/no)? yes
```

### Step 4: Install Dependencies

```bash
# Update package lists
sudo apt update

# Upgrade installed packages (optional but recommended)
sudo apt upgrade -y

# Install Python 3 and pip
sudo apt install -y python3 python3-pip

# Install git
sudo apt install -y git

# Verify installations
python3 --version  # Should show Python 3.10+
pip3 --version
git --version
```

### Step 5: Deploy Application

**Option A: Clone from Git (recommended)**
```bash
# Clone repository
git clone <your-repository-url> tcp-chat-app
cd tcp-chat-app

# Install Python dependencies (if any)
pip3 install -r requirements.txt
```

**Option B: Upload files with SCP**
```bash
# From your local machine
scp -i chat-server-key.pem -r /path/to/tcp-chat-app ubuntu@54.123.45.67:~/
```

**Option C: Manual file creation**
```bash
mkdir -p tcp-chat-app/server
cd tcp-chat-app/server
nano server.py  # Copy and paste code
# ... repeat for other files
```

### Step 6: Test the Application

```bash
cd ~/tcp-chat-app/server
python3 server.py
```

You should see:
```
TCP Chat Server v1.0.0
==================================================
Host: 0.0.0.0:5555
Max Clients: 10
==================================================

Press Ctrl+C to stop

[2024-01-15 10:30:00] INFO: [Server] Server started on 0.0.0.0:5555
[2024-01-15 10:30:00] INFO: [Server] Maximum clients: 10
[2024-01-15 10:30:00] INFO: [Server] Waiting for connections...
```

**Test from your local machine:**
```bash
# On your computer
cd tcp-chat-app/client
python client.py
# Enter server host: 54.123.45.67 (your EC2 public IP)
# Enter port: 5555
```

Press Ctrl+C on the server to stop it.

### Step 7: Run as a Service (Production Setup)

To keep the server running after you disconnect:

**Create systemd service:**
```bash
sudo nano /etc/systemd/system/chatserver.service
```

**Paste this content:**
```ini
[Unit]
Description=TCP Chat Server
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/tcp-chat-app/server
ExecStart=/usr/bin/python3 /home/ubuntu/tcp-chat-app/server/server.py
Restart=on-failure
RestartSec=5s

# Environment variables (optional)
Environment="CHAT_HOST=0.0.0.0"
Environment="CHAT_PORT=5555"
Environment="CHAT_MAX_CLIENTS=10"
Environment="CHAT_LOG_LEVEL=INFO"

[Install]
WantedBy=multi-user.target
```

**Save and exit** (Ctrl+X, Y, Enter)

**Enable and start the service:**
```bash
# Reload systemd
sudo systemctl daemon-reload

# Enable service (start on boot)
sudo systemctl enable chatserver

# Start service
sudo systemctl start chatserver

# Check status
sudo systemctl status chatserver
```

You should see:
```
● chatserver.service - TCP Chat Server
     Loaded: loaded (/etc/systemd/system/chatserver.service; enabled)
     Active: active (running) since Mon 2024-01-15 10:30:00 UTC
```

**Service commands:**
```bash
# Stop server
sudo systemctl stop chatserver

# Restart server
sudo systemctl restart chatserver

# View logs
sudo journalctl -u chatserver -f

# View last 50 log lines
sudo journalctl -u chatserver -n 50
```

### Step 8: Connect Clients

Now anyone can connect to your chat server!

**From any computer with Python:**
```bash
python client/client.py
# Server host: 54.123.45.67 (your EC2 public IP)
# Port: 5555
# Username: Alice
```

**Share with classmates/testers:**
- Provide your EC2 public IP address
- Port: 5555
- They run the client and connect

## Monitoring and Maintenance

### View Server Logs

```bash
# Real-time logs
sudo journalctl -u chatserver -f

# Last 100 lines
sudo journalctl -u chatserver -n 100

# Logs since yesterday
sudo journalctl -u chatserver --since yesterday

# Logs for specific date
sudo journalctl -u chatserver --since "2024-01-15"
```

### Check Server Status

```bash
# Service status
sudo systemctl status chatserver

# Check if port is listening
sudo ss -tlnp | grep 5555
sudo netstat -tlnp | grep 5555

# Check active connections
sudo ss -tn | grep 5555
```

### Update Application

```bash
# Stop server
sudo systemctl stop chatserver

# Update code
cd ~/tcp-chat-app
git pull

# Restart server
sudo systemctl start chatserver

# Verify
sudo systemctl status chatserver
```

### Resource Usage

```bash
# CPU and memory
top
htop  # Install with: sudo apt install htop

# Disk usage
df -h

# Memory usage
free -h
```

## Security Hardening

### Update System Regularly

```bash
# Manual updates
sudo apt update && sudo apt upgrade -y

# Enable automatic security updates
sudo apt install unattended-upgrades
sudo dpkg-reconfigure -plow unattended-upgrades
```

### Configure Firewall (UFW)

```bash
# Install and configure UFW
sudo apt install ufw

# Default policies
sudo ufw default deny incoming
sudo ufw default allow outgoing

# Allow SSH from your IP only
sudo ufw allow from YOUR_IP_ADDRESS to any port 22

# Allow chat port
sudo ufw allow 5555/tcp

# Enable firewall
sudo ufw enable

# Check status
sudo ufw status verbose
```

### Disable Root SSH Login

```bash
# Edit SSH config
sudo nano /etc/ssh/sshd_config

# Find and change:
PermitRootLogin no
PasswordAuthentication no

# Restart SSH
sudo systemctl restart sshd
```

### Monitor Failed Login Attempts

```bash
# View failed SSH attempts
sudo grep "Failed password" /var/log/auth.log

# Install fail2ban for automatic blocking
sudo apt install fail2ban
```

## Cost Management

### Monitor Costs

- AWS Billing Dashboard: [console.aws.amazon.com/billing](https://console.aws.amazon.com/billing/)
- Set up billing alerts
- Review usage regularly

### Free Tier Limits

**EC2 t2.micro:**
- 750 hours/month (runs 24/7 for one instance)
- Valid for 12 months from account creation

**Data Transfer:**
- 100 GB outbound per month (Free Tier)
- Inbound is free

**EBS Storage:**
- 30 GB of General Purpose (SSD) storage
- 2 million I/Os

### After Free Tier

**t2.micro pricing (us-east-1):**
- ~$0.0116/hour = ~$8.50/month

**Cost optimization:**
- Stop instance when not in use (you're only charged when running)
- Use Reserved Instances for long-term (save up to 75%)
- Monitor data transfer

### Stop/Start Instance

**Stop (not charged for compute, still charged for storage):**
```bash
# From AWS Console: Select instance → Instance State → Stop
# Or CLI:
aws ec2 stop-instances --instance-ids i-1234567890abcdef0
```

**Start:**
```bash
# From AWS Console: Select instance → Instance State → Start
# Or CLI:
aws ec2 start-instances --instance-ids i-1234567890abcdef0
```

**Note:** Public IP changes when you stop/start. Use Elastic IP for a static address.

## Troubleshooting

### Can't SSH to Instance

**Check:**
1. Security group allows SSH from your IP
2. Your IP hasn't changed (ISPs often rotate IPs)
3. Key permissions: `chmod 400 key.pem`
4. Correct username (`ubuntu` for Ubuntu AMI)

**Update security group if IP changed:**
- EC2 Console → Security Groups → Edit inbound rules
- Change SSH source to new IP

### Can't Connect to Chat Server

**From instance, check if running:**
```bash
sudo systemctl status chatserver
sudo ss -tlnp | grep 5555
```

**Check security group:**
- Port 5555 open to 0.0.0.0/0

**Test from instance itself:**
```bash
nc -zv localhost 5555
```

**Check logs:**
```bash
sudo journalctl -u chatserver -n 50
```

### Server Crashes

**View crash logs:**
```bash
sudo journalctl -u chatserver --since "10 minutes ago"
```

**Restart server:**
```bash
sudo systemctl restart chatserver
```

**Check Python errors:**
```bash
python3 ~/tcp-chat-app/server/server.py
# Run manually to see errors
```

## Cleanup (Delete Resources)

When done with the assignment:

1. **Stop instance:**
   - EC2 Console → Select instance → Instance State → Stop

2. **Terminate instance:**
   - Instance State → Terminate instance
   - **Warning:** This permanently deletes the instance

3. **Delete related resources:**
   - Security Groups (if no longer needed)
   - Key Pairs (if no longer needed)
   - Elastic IPs (releases unused IPs)

4. **Verify no charges:**
   - Check Billing Dashboard

## Advanced: Elastic IP

For a stable IP address:

1. **Allocate Elastic IP:**
   - EC2 → Elastic IPs → Allocate
   - Select IPv4 pool

2. **Associate with instance:**
   - Actions → Associate Elastic IP address
   - Select your instance

3. **Note:** You're charged if Elastic IP is not associated with a running instance

## Conclusion

Your TCP Chat Server is now deployed on AWS and accessible from the internet!

**Success checklist:**
- ✅ EC2 instance running
- ✅ Security group configured
- ✅ Application running as service
- ✅ Clients can connect from internet
- ✅ Server logs visible
- ✅ Auto-restart on failure

**Next steps:**
- Share the public IP with classmates
- Monitor logs and performance
- Conduct network experiments
- Document results for assignment

**Remember:**
- Monitor AWS costs
- Stop instance when not in use
- Keep server and OS updated
- Backup important configurations

---

**Support:**
- AWS Documentation: [docs.aws.amazon.com](https://docs.aws.amazon.com/)
- EC2 User Guide: [docs.aws.amazon.com/ec2/](https://docs.aws.amazon.com/ec2/)
- AWS Free Tier: [aws.amazon.com/free](https://aws.amazon.com/free/)
