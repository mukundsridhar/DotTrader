#!/bin/bash

# DotTrader Startup Script
# This script starts both the backend and frontend in development mode

set -e

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo -e "${GREEN}=========================================${NC}"
echo -e "${GREEN}   DotTrader Startup Script${NC}"
echo -e "${GREEN}=========================================${NC}"
echo ""

# Check if .env exists
if [ ! -f "$PROJECT_DIR/.env" ]; then
    echo -e "${YELLOW}No .env file found. Creating from template...${NC}"
    cp "$PROJECT_DIR/.env.example" "$PROJECT_DIR/.env"
    echo -e "${YELLOW}Please edit .env file with your settings before starting!${NC}"
    echo -e "${YELLOW}Location: $PROJECT_DIR/.env${NC}"
    exit 1
fi

# Check if virtual environment exists
if [ ! -d "$PROJECT_DIR/venv" ]; then
    echo -e "${YELLOW}Virtual environment not found. Creating...${NC}"
    python3 -m venv "$PROJECT_DIR/venv"
    echo -e "${GREEN}Virtual environment created${NC}"
    
    echo -e "${YELLOW}Installing Python dependencies...${NC}"
    source "$PROJECT_DIR/venv/bin/activate"
    pip install --upgrade pip
    pip install -r "$PROJECT_DIR/requirements.txt"
    echo -e "${GREEN}Dependencies installed${NC}"
fi

# Check if database exists
if [ ! -f "$PROJECT_DIR/dottrader.db" ]; then
    echo -e "${YELLOW}Database not found. Initializing...${NC}"
    source "$PROJECT_DIR/venv/bin/activate"
    python3 -c "import asyncio; from backend.database import init_db; asyncio.run(init_db())"
    echo -e "${GREEN}Database initialized with VuManChu Cipher B strategy${NC}"
fi

# Check if frontend dependencies are installed
if [ ! -d "$PROJECT_DIR/frontend/node_modules" ]; then
    echo -e "${YELLOW}Frontend dependencies not found. Installing...${NC}"
    cd "$PROJECT_DIR/frontend"
    npm install
    echo -e "${GREEN}Frontend dependencies installed${NC}"
fi

echo ""
echo -e "${BLUE}Starting DotTrader...${NC}"
echo ""

# Start backend in a new terminal
echo -e "${GREEN}Starting Backend on http://localhost:8000${NC}"
osascript -e "tell application \"Terminal\"
    do script \"cd '$PROJECT_DIR' && source venv/bin/activate && uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000\"
end tell" > /dev/null 2>&1

# Wait a moment for backend to start
sleep 2

# Start frontend in a new terminal
echo -e "${GREEN}Starting Frontend on http://localhost:5173${NC}"
osascript -e "tell application \"Terminal\"
    do script \"cd '$PROJECT_DIR/frontend' && npm run dev\"
end tell" > /dev/null 2>&1

echo ""
echo -e "${GREEN}=========================================${NC}"
echo -e "${GREEN}   DotTrader Started Successfully!${NC}"
echo -e "${GREEN}=========================================${NC}"
echo ""
echo -e "Backend API:       ${BLUE}http://localhost:8000${NC}"
echo -e "API Documentation: ${BLUE}http://localhost:8000/docs${NC}"
echo -e "Frontend App:      ${BLUE}http://localhost:5173${NC}"
echo ""
echo -e "${YELLOW}The application will open in new terminal windows.${NC}"
echo -e "${YELLOW}To stop the app, close those terminal windows or press Ctrl+C in each.${NC}"
echo ""
echo -e "${GREEN}Happy Trading! 📈${NC}"


