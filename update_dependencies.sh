#!/bin/bash

# Update Dependencies Script
# Updates Python dependencies in existing virtual environment

set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo -e "${GREEN}=========================================${NC}"
echo -e "${GREEN}   Updating DotTrader Dependencies${NC}"
echo -e "${GREEN}=========================================${NC}"
echo ""

if [ ! -d "$PROJECT_DIR/venv" ]; then
    echo -e "${YELLOW}No virtual environment found. Creating one...${NC}"
    python3 -m venv "$PROJECT_DIR/venv"
    echo -e "${GREEN}Virtual environment created${NC}"
fi

echo -e "${YELLOW}Activating virtual environment...${NC}"
source "$PROJECT_DIR/venv/bin/activate"

echo -e "${YELLOW}Upgrading pip...${NC}"
pip install --upgrade pip

echo -e "${YELLOW}Installing/updating dependencies from requirements.txt...${NC}"
pip install -r "$PROJECT_DIR/requirements.txt"

echo ""
echo -e "${GREEN}=========================================${NC}"
echo -e "${GREEN}   Dependencies Updated Successfully!${NC}"
echo -e "${GREEN}=========================================${NC}"
echo ""
echo -e "${GREEN}New packages installed:${NC}"
echo -e "  - scipy==1.11.4 (Black-Scholes pricing)"
echo -e "  - websockets>=13.0 (yfinance compatibility)"
echo ""
echo -e "${YELLOW}You can now start DotTrader with:${NC}"
echo -e "  ./start.sh          (macOS)"
echo -e "  ./start_universal.sh (all platforms)"
echo ""
