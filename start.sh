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
    
    # Check if .env.example exists
    if [ -f "$PROJECT_DIR/.env.example" ]; then
        cp "$PROJECT_DIR/.env.example" "$PROJECT_DIR/.env"
        echo -e "${GREEN}.env file created from template${NC}"
    else
        echo -e "${YELLOW}.env.example not found. Creating default .env file...${NC}"
        cat > "$PROJECT_DIR/.env" << 'EOF'
# DotTrader Configuration
TRADING_MODE=paper
CHECK_INTERVAL_SECONDS=300
MAX_POSITIONS=5
MAX_POSITION_SIZE_PERCENT=10.0
MIN_ACCOUNT_BALANCE=1000.0
COOLDOWN_PERIOD_MINUTES=60
OPTIONS_EXPIRY_DAYS=365
MIN_OPEN_INTEREST=100
MAX_BID_ASK_SPREAD_PERCENT=5.0
WEBULL_USERNAME=
WEBULL_PASSWORD=
WEBULL_DEVICE_ID=
ENABLE_EMAIL_NOTIFICATIONS=false
ENABLE_SMS_NOTIFICATIONS=false
DATABASE_URL=sqlite+aiosqlite:///./dottrader.db
HOST=0.0.0.0
PORT=8000
FRONTEND_URL=http://localhost:5173
LOG_LEVEL=INFO
LOG_FILE=logs/dottrader.log
SECRET_KEY=change_this_in_production
API_TOKEN=change_this_in_production
EOF
        echo -e "${GREEN}Default .env file created${NC}"
    fi
    
    echo ""
    echo -e "${YELLOW}⚠️  IMPORTANT: Configure your settings before trading!${NC}"
    echo -e "${YELLOW}You can edit settings via the web interface (Settings page)${NC}"
    echo -e "${YELLOW}or manually edit: $PROJECT_DIR/.env${NC}"
    echo ""
    echo -e "${YELLOW}Press Enter to continue with default settings...${NC}"
    read -r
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

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo -e "${RED}=========================================${NC}"
    echo -e "${RED}   Node.js Not Found!${NC}"
    echo -e "${RED}=========================================${NC}"
    echo ""
    echo -e "${YELLOW}Node.js is required to run the frontend.${NC}"
    echo ""
    echo -e "${BLUE}Please install Node.js from:${NC}"
    echo -e "  ${GREEN}https://nodejs.org/${NC}"
    echo ""
    echo -e "${YELLOW}Recommended version: LTS (18.x or 20.x)${NC}"
    echo ""
    echo -e "${BLUE}After installation, run this script again:${NC}"
    echo -e "  ./start.sh"
    echo ""
    echo -e "${YELLOW}=========================================${NC}"
    echo -e "${YELLOW}Backend will start, but frontend will be skipped.${NC}"
    echo -e "${YELLOW}Press any key to continue with backend only...${NC}"
    echo -e "${YELLOW}Or press Ctrl+C to exit and install Node.js.${NC}"
    echo -e "${YELLOW}=========================================${NC}"
    read -n 1 -s
    SKIP_FRONTEND=true
else
    echo -e "${GREEN}Node.js found: $(node --version)${NC}"
fi

# Check if frontend dependencies are installed
if [ "$SKIP_FRONTEND" != true ]; then
    if [ ! -d "$PROJECT_DIR/frontend/node_modules" ]; then
        echo -e "${YELLOW}Frontend dependencies not found. Installing...${NC}"
        cd "$PROJECT_DIR/frontend"
        npm install
        cd "$PROJECT_DIR"
        echo -e "${GREEN}Frontend dependencies installed${NC}"
    fi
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

# Start frontend in a new terminal (if Node.js is available)
if [ "$SKIP_FRONTEND" != true ]; then
    echo -e "${GREEN}Starting Frontend on http://localhost:5173${NC}"
    osascript -e "tell application \"Terminal\"
        do script \"cd '$PROJECT_DIR/frontend' && npm run dev\"
    end tell" > /dev/null 2>&1
fi

echo ""
echo -e "${GREEN}=========================================${NC}"
echo -e "${GREEN}   DotTrader Started!${NC}"
echo -e "${GREEN}=========================================${NC}"
echo ""
echo -e "Backend API:       ${BLUE}http://localhost:8000${NC}"
echo -e "API Documentation: ${BLUE}http://localhost:8000/docs${NC}"

if [ "$SKIP_FRONTEND" != true ]; then
    echo -e "Frontend App:      ${BLUE}http://localhost:5173${NC}"
else
    echo -e "Frontend App:      ${YELLOW}Not available (Node.js not installed)${NC}"
    echo -e "                   ${YELLOW}Install from: https://nodejs.org/${NC}"
fi

echo ""
if [ "$SKIP_FRONTEND" != true ]; then
    echo -e "${YELLOW}The application will open in new terminal windows.${NC}"
else
    echo -e "${YELLOW}Backend is running in a new Terminal window.${NC}"
fi
echo -e "${YELLOW}To stop the app, close the terminal windows or press Ctrl+C in each.${NC}"
echo ""
echo -e "${GREEN}Happy Trading! 📈${NC}"


