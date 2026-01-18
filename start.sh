#!/bin/bash

# DotTrader Universal Startup Script
# Works on macOS, Linux (Raspberry Pi), and Windows (Git Bash/WSL)

set -e

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Detect OS
detect_os() {
    case "$(uname -s)" in
        Darwin*)    echo "macos";;
        Linux*)     echo "linux";;
        CYGWIN*|MINGW*|MSYS*) echo "windows";;
        *)          echo "unknown";;
    esac
}

OS=$(detect_os)

# Get the correct venv activation script path based on OS
get_venv_activate() {
    if [ "$OS" = "windows" ]; then
        echo "$PROJECT_DIR/venv/Scripts/activate"
    else
        echo "$PROJECT_DIR/venv/bin/activate"
    fi
}

# Get the correct Python command based on OS
get_python_cmd() {
    if [ "$OS" = "windows" ]; then
        echo "python"
    else
        echo "python3"
    fi
}

PYTHON_CMD=$(get_python_cmd)

echo -e "${GREEN}=========================================${NC}"
echo -e "${GREEN}   DotTrader Startup Script${NC}"
echo -e "${GREEN}   Detected OS: $OS${NC}"
echo -e "${GREEN}=========================================${NC}"
echo ""

# Check if .env exists
if [ ! -f "$PROJECT_DIR/.env" ]; then
    echo -e "${YELLOW}No .env file found. Creating default configuration...${NC}"
    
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

# Alpaca API Credentials (for historical options data)
ALPACA_API_KEY=
ALPACA_API_SECRET=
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
    echo -e "${GREEN}Configuration file created${NC}"
    echo -e "${YELLOW}You can edit settings via the web interface (Settings page)${NC}"
    echo ""
fi

# Check if virtual environment exists
if [ ! -d "$PROJECT_DIR/venv" ]; then
    echo -e "${YELLOW}Virtual environment not found. Creating...${NC}"
    $PYTHON_CMD -m venv "$PROJECT_DIR/venv"
    echo -e "${GREEN}Virtual environment created${NC}"

    echo -e "${YELLOW}Installing Python dependencies...${NC}"
    source "$(get_venv_activate)"
    pip install --upgrade pip
    pip install -r "$PROJECT_DIR/requirements.txt"
    echo -e "${GREEN}Dependencies installed${NC}"
else
    # Ensure dependencies are up-to-date (handles new packages added to requirements.txt)
    echo -e "${BLUE}Checking Python dependencies...${NC}"
    source "$(get_venv_activate)"
    pip install -q -r "$PROJECT_DIR/requirements.txt" 2>/dev/null || pip install -r "$PROJECT_DIR/requirements.txt"
fi

# Check if database exists
if [ ! -f "$PROJECT_DIR/dottrader.db" ]; then
    echo -e "${YELLOW}Database not found. Initializing...${NC}"
    source "$(get_venv_activate)"
    # Ensure dependencies are installed (in case venv exists but packages weren't installed)
    pip install -q -r "$PROJECT_DIR/requirements.txt" 2>/dev/null || pip install -r "$PROJECT_DIR/requirements.txt"
    $PYTHON_CMD -c "import asyncio; from backend.database import init_db; asyncio.run(init_db())"
    echo -e "${GREEN}Database initialized with VuManChu Cipher B strategy${NC}"
fi

# Check if Node.js is installed
check_nodejs() {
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
        return 1
    else
        echo -e "${GREEN}Node.js found: $(node --version)${NC}"
        return 0
    fi
}

NODE_AVAILABLE=false
if check_nodejs; then
    NODE_AVAILABLE=true
fi

# Check if frontend dependencies are installed
if [ "$NODE_AVAILABLE" = true ]; then
    if [ ! -d "$PROJECT_DIR/frontend/node_modules" ]; then
        echo -e "${YELLOW}Installing frontend dependencies...${NC}"
        cd "$PROJECT_DIR/frontend"
        npm install
        echo -e "${GREEN}Frontend dependencies installed${NC}"
        cd "$PROJECT_DIR"
    fi
fi

echo ""
echo -e "${BLUE}Starting DotTrader...${NC}"
echo ""

# Ensure logs directory exists
mkdir -p "$PROJECT_DIR/logs"

# Function to start in new terminal based on OS
start_backend() {
    case $OS in
        macos)
            osascript -e "tell application \"Terminal\"
                do script \"cd '$PROJECT_DIR' && source venv/bin/activate && uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000\"
            end tell" > /dev/null 2>&1
            ;;
        linux)
            if command -v gnome-terminal &> /dev/null; then
                gnome-terminal -- bash -c "cd '$PROJECT_DIR' && source venv/bin/activate && uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000; exec bash"
            elif command -v xterm &> /dev/null; then
                xterm -e "cd '$PROJECT_DIR' && source venv/bin/activate && uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000; bash" &
            else
                echo -e "${YELLOW}No terminal emulator found. Starting in background...${NC}"
                cd "$PROJECT_DIR"
                source venv/bin/activate
                nohup uvicorn backend.main:app --host 0.0.0.0 --port 8000 > logs/backend.log 2>&1 &
                echo $! > .backend.pid
            fi
            ;;
        windows)
            # Run in background within Git Bash (more reliable than spawning cmd windows)
            echo -e "${YELLOW}Starting backend in background...${NC}"
            cd "$PROJECT_DIR"
            source "$(get_venv_activate)"
            uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000 > "$PROJECT_DIR/logs/backend.log" 2>&1 &
            echo $! > "$PROJECT_DIR/.backend.pid"
            echo -e "${GREEN}Backend PID: $(cat "$PROJECT_DIR/.backend.pid")${NC}"
            ;;
    esac
}

start_frontend() {
    sleep 2
    case $OS in
        macos)
            osascript -e "tell application \"Terminal\"
                do script \"cd '$PROJECT_DIR/frontend' && npm run dev\"
            end tell" > /dev/null 2>&1
            ;;
        linux)
            if command -v gnome-terminal &> /dev/null; then
                gnome-terminal -- bash -c "cd '$PROJECT_DIR/frontend' && npm run dev; exec bash"
            elif command -v xterm &> /dev/null; then
                xterm -e "cd '$PROJECT_DIR/frontend' && npm run dev; bash" &
            else
                cd "$PROJECT_DIR/frontend"
                nohup npm run dev > ../logs/frontend.log 2>&1 &
                echo $! > ../.frontend.pid
            fi
            ;;
        windows)
            # Run in background within Git Bash (more reliable than spawning cmd windows)
            echo -e "${YELLOW}Starting frontend in background...${NC}"
            cd "$PROJECT_DIR/frontend"
            npm run dev > "$PROJECT_DIR/logs/frontend.log" 2>&1 &
            echo $! > "$PROJECT_DIR/.frontend.pid"
            echo -e "${GREEN}Frontend PID: $(cat "$PROJECT_DIR/.frontend.pid")${NC}"
            cd "$PROJECT_DIR"
            ;;
    esac
}

echo -e "${GREEN}Starting Backend on http://localhost:8000${NC}"
start_backend

if [ "$NODE_AVAILABLE" = true ]; then
    echo -e "${GREEN}Starting Frontend on http://localhost:5173${NC}"
    start_frontend
else
    echo -e "${YELLOW}Skipping frontend (Node.js not installed)${NC}"
fi

echo ""
echo -e "${GREEN}=========================================${NC}"
echo -e "${GREEN}   DotTrader Started!${NC}"
echo -e "${GREEN}=========================================${NC}"
echo ""
echo -e "Backend API:       ${BLUE}http://localhost:8000${NC}"
echo -e "API Documentation: ${BLUE}http://localhost:8000/docs${NC}"

if [ "$NODE_AVAILABLE" = true ]; then
    echo -e "Frontend App:      ${BLUE}http://localhost:5173${NC}"
else
    echo -e "Frontend App:      ${YELLOW}Not available (Node.js not installed)${NC}"
    echo -e "                   ${YELLOW}Install from: https://nodejs.org/${NC}"
fi

echo ""

if [ "$OS" = "windows" ]; then
    echo -e "${YELLOW}Running in background mode (Git Bash).${NC}"
    echo -e "${YELLOW}Logs: logs/backend.log and logs/frontend.log${NC}"
    echo -e "${YELLOW}To view logs: tail -f logs/backend.log${NC}"
    echo -e "${YELLOW}To stop: ./stop.sh${NC}"
    echo ""
    echo -e "${BLUE}Waiting for services to start...${NC}"
    sleep 3
    # Check if processes are still running
    if [ -f "$PROJECT_DIR/.backend.pid" ] && kill -0 $(cat "$PROJECT_DIR/.backend.pid") 2>/dev/null; then
        echo -e "${GREEN}Backend is running!${NC}"
    else
        echo -e "${RED}Backend may have failed. Check logs/backend.log${NC}"
    fi
    if [ -f "$PROJECT_DIR/.frontend.pid" ] && kill -0 $(cat "$PROJECT_DIR/.frontend.pid") 2>/dev/null; then
        echo -e "${GREEN}Frontend is running!${NC}"
    else
        echo -e "${RED}Frontend may have failed. Check logs/frontend.log${NC}"
    fi
elif [ "$OS" = "linux" ] && [ ! -t 0 ]; then
    echo -e "${YELLOW}Running in background mode.${NC}"
    echo -e "${YELLOW}Logs: logs/backend.log and logs/frontend.log${NC}"
    echo -e "${YELLOW}To stop: kill \$(cat .backend.pid .frontend.pid)${NC}"
else
    echo -e "${YELLOW}The application is running in separate terminal windows.${NC}"
    echo -e "${YELLOW}To stop: close those terminal windows or press Ctrl+C in each.${NC}"
fi

echo ""
echo -e "${GREEN}Happy Trading! 📈${NC}"

