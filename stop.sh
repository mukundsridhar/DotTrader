#!/bin/bash

# DotTrader Stop Script
# Stops background processes if running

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

echo "Stopping DotTrader..."

# Kill backend if PID file exists
if [ -f "$PROJECT_DIR/.backend.pid" ]; then
    PID=$(cat "$PROJECT_DIR/.backend.pid")
    if [ "$OS" = "windows" ]; then
        taskkill //F //PID $PID 2>/dev/null || kill $PID 2>/dev/null
    else
        kill $PID 2>/dev/null
    fi
    rm "$PROJECT_DIR/.backend.pid"
    echo "Backend stopped (PID: $PID)"
fi

# Kill frontend if PID file exists
if [ -f "$PROJECT_DIR/.frontend.pid" ]; then
    PID=$(cat "$PROJECT_DIR/.frontend.pid")
    if [ "$OS" = "windows" ]; then
        taskkill //F //PID $PID 2>/dev/null || kill $PID 2>/dev/null
    else
        kill $PID 2>/dev/null
    fi
    rm "$PROJECT_DIR/.frontend.pid"
    echo "Frontend stopped (PID: $PID)"
fi

# Also try to kill by port (Unix/Mac only - lsof not available on Windows)
if [ "$OS" != "windows" ]; then
    lsof -ti:8000 | xargs kill -9 2>/dev/null
    lsof -ti:5173 | xargs kill -9 2>/dev/null
else
    # On Windows, try to kill node processes on these ports
    # Find and kill processes on port 8000 (backend)
    netstat -ano 2>/dev/null | grep ":8000" | grep "LISTENING" | awk '{print $5}' | while read pid; do
        taskkill //F //PID $pid 2>/dev/null
    done
    # Find and kill processes on port 5173 (frontend)
    netstat -ano 2>/dev/null | grep ":5173" | grep "LISTENING" | awk '{print $5}' | while read pid; do
        taskkill //F //PID $pid 2>/dev/null
    done
fi

echo "DotTrader stopped"

