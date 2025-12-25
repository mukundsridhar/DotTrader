# DotTrader Quick Start Guide

## Prerequisites

Ensure you have installed:
- **Python 3.9+**: `python3 --version`
- **Node.js 18+**: `node --version`
  - Download from: **[https://nodejs.org/](https://nodejs.org/)** (choose LTS version)

## First Time Setup (5 minutes)

### 1. Navigate to DotTrader
```bash
# Clone the repository (if you haven't already)
git clone https://github.com/yourusername/DotTrader.git
cd DotTrader
```

### 2. Run the Startup Script

**Universal Script (Recommended - Works on All Platforms):**
```bash
./start_universal.sh
```

**OR macOS-Specific Script:**
```bash
./start.sh
```

That's it! The script will automatically:
- Detect your operating system
- Check for Node.js (provides instructions if missing)
- Create Python virtual environment
- Install all dependencies
- Initialize database with VuManChu Cipher B strategy
- Start backend server
- Start frontend application

**Platform Behavior:**
- **macOS**: Opens backend and frontend in separate Terminal windows
- **Linux/Raspberry Pi**: Uses GUI terminal if available, otherwise background mode
- **SSH/Headless**: Runs in background, logs to `logs/backend.log` and `logs/frontend.log`
- **Windows**: Opens separate cmd windows (requires manual Node.js installation first)

## Access the Application

Once started, open your browser:
- **Main App**: http://localhost:5173
- **API Docs**: http://localhost:8000/docs

## Initial Configuration

1. Go to **Settings** page in the web interface
2. Configure your settings:
   - Trading Mode: Start with `paper` (safe simulation)
   - Webull credentials (optional for paper trading)
   - Email notifications (optional)
   - Risk management parameters

3. Click **Save Settings**
4. Restart the backend (close terminal and run `./start.sh` again)

## Start Trading

1. Go to **Control Panel**
2. Enter symbols you want to trade (e.g., `AAPL,MSFT,GOOGL`)
3. Click **Start Trading**
4. Monitor on the **Dashboard**

## Test with Backtesting

1. Go to **Backtesting** page
2. Select a symbol and date range
3. Click **Run Backtest**
4. View results and performance metrics

## Strategy

The system uses **VuManChu Cipher B Divergences** strategy which combines:
- WaveTrend oscillator
- RSI (Relative Strength Index)
- MFI (Money Flow Index)
- Stochastic RSI
- Divergence detection

All strategy parameters can be adjusted in the Settings page.

## Safety First! ⚠️

**Always start with Paper Trading mode:**
- Simulates trades without real money
- Test for 2-4 weeks minimum
- Verify strategy performance
- Check for any errors

**When ready for live trading:**
- Change `TRADING_MODE` to `live` in Settings
- Start with small position sizes
- Monitor daily

## Stopping the Application

**If running in terminal windows:**
- Close the terminal windows that opened
- Or press `Ctrl+C` in each terminal

**If running in background mode (SSH/headless):**
```bash
./stop.sh
```

## Troubleshooting

### Port Already in Use
```bash
# Kill processes on default ports
lsof -ti:8000 | xargs kill -9  # Backend
lsof -ti:5173 | xargs kill -9  # Frontend
```

### Reset Everything
```bash
# Delete database and start fresh
rm dottrader.db
./start_universal.sh  # or ./start.sh on macOS
```

### Node.js Not Installed
If the startup script indicates Node.js is missing:

1. Download Node.js from: **[https://nodejs.org/](https://nodejs.org/)**
2. Choose the **LTS (Long Term Support)** version
3. Install using the downloaded installer
4. Verify installation: `node --version` and `npm --version`
5. Run the startup script again

**Alternative (Linux/Raspberry Pi via apt):**
```bash
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt-get install -y nodejs
```

**Alternative (macOS via Homebrew):**
```bash
brew install node
```

### Manual Start (if automatic doesn't work)

**Terminal 1 (Backend):**
```bash
cd DotTrader
source venv/bin/activate
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 2 (Frontend):**
```bash
cd DotTrader/frontend
npm run dev
```

## Need Help?

- Check logs in the backend terminal for errors
- API documentation: http://localhost:8000/docs
- All settings are in the web interface Settings page
- Configuration file: `.env` (edited via Settings page)

## Next Steps

1. ✅ Test strategy with backtesting
2. ✅ Run in paper trading mode for 2-4 weeks
3. ✅ Verify notifications work
4. ✅ Monitor daily performance
5. ✅ Consider live trading (with caution!)

Happy Trading! 📈🚀


