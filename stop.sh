#!/bin/bash

# DotTrader Stop Script
# Stops background processes if running

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Stopping DotTrader..."

# Kill backend if PID file exists
if [ -f "$PROJECT_DIR/.backend.pid" ]; then
    kill $(cat "$PROJECT_DIR/.backend.pid") 2>/dev/null
    rm "$PROJECT_DIR/.backend.pid"
    echo "Backend stopped"
fi

# Kill frontend if PID file exists
if [ -f "$PROJECT_DIR/.frontend.pid" ]; then
    kill $(cat "$PROJECT_DIR/.frontend.pid") 2>/dev/null
    rm "$PROJECT_DIR/.frontend.pid"
    echo "Frontend stopped"
fi

# Also try to kill by port
lsof -ti:8000 | xargs kill -9 2>/dev/null
lsof -ti:5173 | xargs kill -9 2>/dev/null

echo "DotTrader stopped"

