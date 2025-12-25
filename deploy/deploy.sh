#!/bin/bash

# DotTrader Deployment Script for Raspberry Pi
# This script sets up the application for production use

set -e

echo "========================================="
echo "DotTrader Deployment Script"
echo "========================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if running as root
if [ "$EUID" -eq 0 ]; then 
    echo -e "${RED}Please do not run this script as root${NC}"
    exit 1
fi

# Get the project directory
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
echo "Project directory: $PROJECT_DIR"
echo ""

# Step 1: Update system packages
echo -e "${GREEN}Step 1: Updating system packages...${NC}"
sudo apt-get update
sudo apt-get upgrade -y

# Step 2: Install Python dependencies
echo -e "${GREEN}Step 2: Installing Python 3.9+ ...${NC}"
sudo apt-get install -y python3 python3-pip python3-venv python3-dev

# Check Python version
PYTHON_VERSION=$(python3 --version | cut -d' ' -f2 | cut -d'.' -f1,2)
echo "Python version: $PYTHON_VERSION"

# Step 3: Install Node.js
echo -e "${GREEN}Step 3: Installing Node.js...${NC}"
if ! command -v node &> /dev/null; then
    curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
    sudo apt-get install -y nodejs
else
    echo "Node.js already installed: $(node --version)"
fi

# Step 4: Install system dependencies
echo -e "${GREEN}Step 4: Installing system dependencies...${NC}"
sudo apt-get install -y build-essential libssl-dev libffi-dev nginx sqlite3

# Step 5: Create Python virtual environment
echo -e "${GREEN}Step 5: Setting up Python virtual environment...${NC}"
cd "$PROJECT_DIR"
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "Virtual environment created"
else
    echo "Virtual environment already exists"
fi

# Activate virtual environment
source venv/bin/activate

# Step 6: Install Python dependencies
echo -e "${GREEN}Step 6: Installing Python dependencies...${NC}"
pip install --upgrade pip
pip install -r requirements.txt

# Step 7: Set up environment variables
echo -e "${GREEN}Step 7: Setting up environment variables...${NC}"
if [ ! -f "$PROJECT_DIR/.env" ]; then
    cp "$PROJECT_DIR/.env.example" "$PROJECT_DIR/.env"
    echo -e "${YELLOW}Please edit .env file with your configuration${NC}"
    echo -e "${YELLOW}File location: $PROJECT_DIR/.env${NC}"
else
    echo ".env file already exists"
fi

# Step 8: Initialize database
echo -e "${GREEN}Step 8: Initializing database...${NC}"
python3 -c "
import asyncio
from backend.database import init_db

async def setup():
    await init_db()
    print('Database initialized successfully')

asyncio.run(setup())
"

# Step 9: Build frontend
echo -e "${GREEN}Step 9: Building frontend...${NC}"
cd "$PROJECT_DIR/frontend"
npm install
npm run build

# Step 10: Set up systemd service
echo -e "${GREEN}Step 10: Setting up systemd service...${NC}"
sudo cp "$PROJECT_DIR/deploy/dottrader.service" /etc/systemd/system/dottrader.service

# Update service file with correct paths
sudo sed -i "s|/path/to/dottrader|$PROJECT_DIR|g" /etc/systemd/system/dottrader.service
sudo sed -i "s|User=pi|User=$USER|g" /etc/systemd/system/dottrader.service

sudo systemctl daemon-reload
sudo systemctl enable dottrader.service

# Step 11: Configure nginx
echo -e "${GREEN}Step 11: Configuring nginx...${NC}"
sudo cp "$PROJECT_DIR/deploy/nginx.conf" /etc/nginx/sites-available/dottrader
sudo ln -sf /etc/nginx/sites-available/dottrader /etc/nginx/sites-enabled/dottrader
sudo rm -f /etc/nginx/sites-enabled/default

# Update nginx config with correct paths
sudo sed -i "s|/path/to/dottrader|$PROJECT_DIR|g" /etc/nginx/sites-available/dottrader

# Test nginx configuration
sudo nginx -t

# Restart nginx
sudo systemctl restart nginx
sudo systemctl enable nginx

# Step 12: Create logs directory
echo -e "${GREEN}Step 12: Creating logs directory...${NC}"
mkdir -p "$PROJECT_DIR/logs"

# Step 13: Set up log rotation
echo -e "${GREEN}Step 13: Setting up log rotation...${NC}"
sudo tee /etc/logrotate.d/dottrader > /dev/null <<EOF
$PROJECT_DIR/logs/*.log {
    daily
    missingok
    rotate 14
    compress
    delaycompress
    notifempty
    create 0640 $USER $USER
    sharedscripts
    postrotate
        systemctl reload dottrader > /dev/null 2>&1 || true
    endscript
}
EOF

echo ""
echo -e "${GREEN}=========================================${NC}"
echo -e "${GREEN}Deployment completed successfully!${NC}"
echo -e "${GREEN}=========================================${NC}"
echo ""
echo "Next steps:"
echo "1. Edit the .env file: nano $PROJECT_DIR/.env"
echo "2. Add your Webull credentials and API keys"
echo "3. Start the service: sudo systemctl start dottrader"
echo "4. Check status: sudo systemctl status dottrader"
echo "5. View logs: sudo journalctl -u dottrader -f"
echo ""
echo "The application will be available at: http://localhost"
echo ""
echo -e "${YELLOW}Important: Make sure to configure your firewall if accessing remotely${NC}"


