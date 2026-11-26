# Deployment Guide

This guide covers deploying the TCP Chat Application in various environments: local development, Docker containers, and cloud platforms (AWS, Azure, GCP).

## Table of Contents

1. [Local Deployment](#local-deployment)
2. [Docker Deployment](#docker-deployment)
3. [AWS EC2 Deployment](#aws-ec2-deployment)
4. [Azure VM Deployment](#azure-vm-deployment)
5. [GCP Compute Engine Deployment](#gcp-compute-engine-deployment)
6. [Security Considerations](#security-considerations)
7. [Monitoring and Maintenance](#monitoring-and-maintenance)

---

## Local Deployment

### Prerequisites

- Python 3.8 or higher
- pip package manager
- Git (optional)

### Installation Steps

1. **Clone or download the project:**
```bash
git clone <repository-url>
cd tcp-chat-app
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Configure the server (optional):**

Edit `server/config.py` or set environment variables:
```bash
# Windows
set CHAT_HOST=0.0.0.0
set CHAT_PORT=5555
set CHAT_MAX_CLIENTS=10

# Linux/Mac
export CHAT_HOST=0.0.0.0
export CHAT_PORT=5555
export CHAT_MAX_CLIENTS=10
```

4. **Start the server:**
```bash
cd server
python server.py
```

5. **Connect clients:**
```bash
# In separate terminal
cd client
python client.py
```

### Running as a Background Service

**Linux (systemd):**

Create `/etc/systemd/system/chatserver.service`:
```ini
[Unit]
Description=TCP Chat Server
After=network.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/path/to/tcp-chat-app/server
ExecStart=/usr/bin/python3 /path/to/tcp-chat-app/server/server.py
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable chatserver
sudo systemctl start chatserver
sudo systemctl status chatserver
```

**Windows (NSSM):**

Download NSSM, then:
```cmd
nssm install ChatServer "C:\Python39\python.exe" "C:\path\to\server\server.py"
nssm start ChatServer
```

---

## Docker Deployment

### Prerequisites

- Docker Desktop (Windows/Mac) or Docker Engine (Linux)
- docker-compose (included with Desktop)

### Quick Start

1. **Build and run with docker-compose:**
```bash
cd deployment
docker-compose up --build
```

The server will be accessible on `localhost:5555`.

2. **Run in detached mode:**
```bash
docker-compose up -d
```

3. **View logs:**
```bash
docker-compose logs -f
```

4. **Stop the server:**
```bash
docker-compose down
```

### Manual Docker Build

```bash
# Build image
docker build -f deployment/Dockerfile -t tcp-chat-server .

# Run container
docker run -d \
  --name chat-server \
  -p 5555:5555 \
  -e CHAT_MAX_CLIENTS=20 \
  tcp-chat-server

# View logs
docker logs -f chat-server

# Stop container
docker stop chat-server
docker rm chat-server
```

### Docker Configuration

Environment variables can be set in `docker-compose.yml` or passed to `docker run`:

```yaml
environment:
  - CHAT_HOST=0.0.0.0
  - CHAT_PORT=5555
  - CHAT_MAX_CLIENTS=10
  - CHAT_LOG_LEVEL=INFO
```

---

## AWS EC2 Deployment

### Overview

Deploy on an Amazon EC2 instance for internet-accessible chat server.

**Instance Recommendation:** t2.micro (Free Tier eligible)
**OS:** Ubuntu 22.04 LTS
**Estimated Cost:** $0/month (Free Tier) or ~$8/month after

### Step-by-Step Guide

#### 1. Launch EC2 Instance

1. Log in to [AWS Console](https://console.aws.amazon.com/)
2. Navigate to EC2 → Launch Instance
3. Configure:
   - **Name:** tcp-chat-server
   - **AMI:** Ubuntu Server 22.04 LTS
   - **Instance Type:** t2.micro
   - **Key Pair:** Create new or select existing (download .pem file)
   - **Network:** Default VPC
   - **Storage:** 8 GB (default)

#### 2. Configure Security Group

Create security group `tcp-chat-server-sg`:

**Inbound Rules:**
| Type | Protocol | Port | Source | Description |
|------|----------|------|--------|-------------|
| SSH | TCP | 22 | Your IP/32 | SSH access (replace with your IP) |
| Custom TCP | TCP | 5555 | 0.0.0.0/0 | Chat server access |

**Important:** Replace "Your IP" with your actual IP address for SSH. Find it at [whatismyip.com](https://www.whatismyip.com/).

**Outbound Rules:** Allow all (default)

#### 3. Connect to Instance

```bash
# Windows (use Git Bash or WSL)
chmod 400 your-key.pem
ssh -i your-key.pem ubuntu@<EC2_PUBLIC_IP>

# Or use PuTTY on Windows (convert .pem to .ppk first)
```

#### 4. Install Dependencies

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python 3 and pip
sudo apt install -y python3 python3-pip git

# Verify installation
python3 --version
```

#### 5. Deploy Application

```bash
# Clone repository
git clone <repository-url>
cd tcp-chat-app

# Install Python dependencies
pip3 install -r requirements.txt

# Test run
cd server
python3 server.py
```

Press Ctrl+C to stop, then set up as a service:

#### 6. Create Systemd Service

```bash
sudo nano /etc/systemd/system/chatserver.service
```

Paste:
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
Environment="CHAT_HOST=0.0.0.0"
Environment="CHAT_PORT=5555"

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl daemon-reload
sudo systemctl enable chatserver
sudo systemctl start chatserver
sudo systemctl status chatserver
```

#### 7. Connect Clients

On your local machine:
```bash
python client/client.py
# Enter server host: <EC2_PUBLIC_IP>
# Enter port: 5555
```

### AWS Deployment with Terraform (Optional)

See `deployment/terraform/` for infrastructure-as-code deployment.

---

## Azure VM Deployment

### Quick Guide

1. **Create VM:**
   - Portal → Virtual Machines → Create
   - Image: Ubuntu 22.04
   - Size: B1s (Free Tier) or B2s
   - Authentication: SSH public key

2. **Configure NSG (Network Security Group):**
   - Inbound: SSH (22) from your IP
   - Inbound: TCP (5555) from Internet

3. **Connect and deploy:**
```bash
ssh azureuser@<VM_PUBLIC_IP>
sudo apt update && sudo apt install -y python3 python3-pip git
git clone <repository-url>
cd tcp-chat-app
pip3 install -r requirements.txt
cd server && python3 server.py
```

4. **Create service (same as AWS systemd steps)**

---

## GCP Compute Engine Deployment

### Quick Guide

1. **Create VM Instance:**
   - Console → Compute Engine → Create Instance
   - Machine type: e2-micro (Free Tier)
   - Boot disk: Ubuntu 22.04 LTS
   - Firewall: Allow HTTP/HTTPS (configure custom later)

2. **Configure Firewall:**
```bash
gcloud compute firewall-rules create allow-chat-server \
  --allow tcp:5555 \
  --source-ranges 0.0.0.0/0 \
  --description "Allow TCP chat traffic"
```

3. **Connect:**
```bash
gcloud compute ssh <INSTANCE_NAME>
```

4. **Deploy (same steps as AWS)**

---

## Security Considerations

### Network Security

**Firewall Rules:**
- ✅ **DO** restrict SSH access to your IP only
- ✅ **DO** use non-default ports if concerned about scanning
- ⚠️ **CAUTION** allowing 0.0.0.0/0 for chat port means anyone can connect

**Enhanced Security:**
1. Use VPN or bastion host for SSH access
2. Implement IP whitelisting for chat port
3. Add rate limiting (firewall or application level)
4. Enable DDoS protection (AWS Shield, Cloudflare)

### Application Security

**Current Limitations (Educational Implementation):**
- ❌ No encryption (plaintext communication)
- ❌ No authentication
- ❌ No input rate limiting
- ❌ No flood protection

**Production Enhancements:**
1. **TLS/SSL Encryption:**
```python
import ssl
context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
context.load_cert_chain('cert.pem', 'key.pem')
secure_socket = context.wrap_socket(server_socket, server_side=True)
```

2. **Authentication:** Add username/password or token-based auth

3. **Rate Limiting:** Track messages per client, disconnect if exceeded

4. **Input Validation:** Already implemented for usernames and messages

### Operating System Security

```bash
# Update system regularly
sudo apt update && sudo apt upgrade -y

# Configure automatic security updates
sudo apt install unattended-upgrades
sudo dpkg-reconfigure -plow unattended-upgrades

# Configure firewall (UFW)
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow from <YOUR_IP> to any port 22
sudo ufw allow 5555/tcp
sudo ufw enable

# Disable root login
sudo nano /etc/ssh/sshd_config
# Set: PermitRootLogin no
sudo systemctl restart sshd
```

---

## Monitoring and Maintenance

### Server Logs

**View logs:**
```bash
# Systemd service
sudo journalctl -u chatserver -f

# Docker
docker logs -f chat-server

# Application log file (if configured)
tail -f server/server.log
```

**Log rotation (Linux):**

Create `/etc/logrotate.d/chatserver`:
```
/path/to/tcp-chat-app/server/*.log {
    daily
    rotate 7
    compress
    delaycompress
    missingok
    notifempty
}
```

### Health Checks

**Manual check:**
```bash
# Test connection
nc -zv <SERVER_IP> 5555

# Or use Python
python3 -c "import socket; s=socket.socket(); s.connect(('<SERVER_IP>', 5555)); print('OK')"
```

**Automated monitoring (cron):**
```bash
# Add to crontab
*/5 * * * * /path/to/health_check.sh || systemctl restart chatserver
```

### Performance Monitoring

```bash
# CPU and memory usage
top
htop

# Network connections
netstat -an | grep 5555
ss -tn | grep 5555

# Check open files
lsof -i :5555
```

### Backup and Updates

**Configuration backup:**
```bash
# Backup config
cp server/config.py server/config.py.backup

# Backup with git
git add .
git commit -m "Configuration update"
git push
```

**Update application:**
```bash
cd tcp-chat-app
git pull
sudo systemctl restart chatserver
```

---

## Troubleshooting

### Server Won't Start

**Check port availability:**
```bash
sudo lsof -i :5555
sudo netstat -tulpn | grep 5555
```

**Check permissions:**
```bash
ls -la server/
# Ensure files are readable
```

**Check logs:**
```bash
sudo journalctl -u chatserver -n 50
```

### Can't Connect from Client

**Test network connectivity:**
```bash
ping <SERVER_IP>
telnet <SERVER_IP> 5555
nc -zv <SERVER_IP> 5555
```

**Check firewall:**
```bash
# AWS: Check security group inbound rules
# Linux: sudo ufw status
# Check cloud provider firewall rules
```

**Check server is listening:**
```bash
ss -tlnp | grep 5555
```

### High Resource Usage

**Monitor:**
```bash
top -p $(pgrep -f server.py)
```

**Limit connections:** Adjust `MAX_CLIENTS` in config

**Restart periodically:** Add cron job for daily restart

---

## Cost Estimates

### AWS EC2

| Instance Type | vCPUs | RAM | Cost (US East) |
|---------------|-------|-----|----------------|
| t2.micro (Free Tier) | 1 | 1 GB | $0 (first year) |
| t2.micro (after Free Tier) | 1 | 1 GB | ~$8/month |
| t2.small | 1 | 2 GB | ~$17/month |
| t3.micro | 2 | 1 GB | ~$7.50/month |

**Additional costs:**
- Data transfer: First 100 GB free, then $0.09/GB
- EBS storage: $0.10/GB-month (8 GB = $0.80/month)

### Azure

| VM Size | vCPUs | RAM | Cost |
|---------|-------|-----|------|
| B1s (Free Tier) | 1 | 1 GB | $0 (first 12 months) |
| B1s (after) | 1 | 1 GB | ~$7.50/month |
| B2s | 2 | 4 GB | ~$30/month |

### GCP

| Machine Type | vCPUs | RAM | Cost |
|--------------|-------|-----|------|
| e2-micro (Free Tier) | 2 | 1 GB | $0 (always free in some regions) |
| e2-small | 2 | 2 GB | ~$13/month |

**Note:** Costs are estimates and vary by region. Always check current pricing.

---

## Conclusion

This guide provides deployment options from local development to production cloud environments. Choose based on your requirements:

- **Local:** Development and testing
- **Docker:** Portable, isolated deployment
- **Cloud:** Internet-accessible, scalable production

For educational purposes, the Free Tier options on AWS, Azure, or GCP are recommended.
