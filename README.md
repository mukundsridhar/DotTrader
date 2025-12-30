# DotTrader - Automated Options Trading System

An automated options trading system designed to run on Raspberry Pi, integrating with Webull to execute trades based on the VuManChu Cipher B Divergences strategy.

## Features

- **VuManChu Cipher B Strategy**: Advanced multi-indicator strategy combining WaveTrend, RSI, MFI, Stochastic RSI, and divergence detection
- **Signal Generation**: Real-time signal generation based on technical indicators
- **Options Trading**: Automated selection and trading of ATM options contracts (~1 year expiry)
- **Paper Trading**: Safe testing environment with simulated trades
- **Backtesting**: Comprehensive backtesting engine with performance metrics and equity curves
- **Risk Management**: Position sizing, max positions, cooldown periods, and safety checks
- **Notifications**: Email and SMS alerts for trades and errors
- **Web Interface**: Modern React dashboard for monitoring and configuration
- **Settings Management**: Edit all configuration via web interface (no manual .env editing needed)
- **Raspberry Pi Ready**: Optimized for deployment on Raspberry Pi 4

## Prerequisites

Before running DotTrader, ensure you have the following installed:

### Required:
- **Python 3.9-3.12**: Check with `python3 --version` (or `python --version` on Windows)
  - macOS: Pre-installed or via Homebrew: `brew install python3`
  - Linux/Raspberry Pi: `sudo apt install python3 python3-pip python3-venv`
  - Windows: Download from [python.org](https://www.python.org/downloads/) (use 3.11 or 3.12, not 3.14)

- **Node.js 18+ and npm**: Check with `node --version` and `npm --version`
  - **Download from: [https://nodejs.org/](https://nodejs.org/)**
  - Choose the **LTS (Long Term Support)** version
  - Installation includes npm automatically
  - Required for the web interface (frontend)

- **Git Bash** (Windows only):
  - Download from [git-scm.com](https://git-scm.com/download/win)
  - Required to run the startup scripts on Windows
  - Do not use PowerShell or cmd for running `./start.sh`

### Optional (for production deployment):
- **Docker & Docker Compose**: For containerized deployment
- **Nginx**: For reverse proxy on Raspberry Pi
- **Git**: For cloning the repository

## Quick Start

### First Time Setup (5 minutes)

Choose the startup script for your platform:

```bash
# Navigate to the DotTrader directory
cd DotTrader

# Run the startup script
./start.sh
```

The startup script will:
- Detect your operating system (macOS, Linux, Raspberry Pi, Windows)
- Check for Node.js installation (provides instructions if missing)
- Create Python virtual environment
- Install all dependencies
- Initialize database with VuManChu Cipher B strategy
- Start backend and frontend
- Work in background mode on headless systems (SSH)

### Platform-Specific Notes:

**macOS**:
- Opens backend and frontend in separate Terminal windows
- If Node.js is missing, provides installation instructions

**Linux/Raspberry Pi**:
- Uses gnome-terminal or xterm if available
- Falls back to background mode for SSH/headless access
- Logs to `logs/backend.log` and `logs/frontend.log`
- If Node.js is missing, provides installation instructions

**Windows** (Git Bash):
- **Important**: Run from Git Bash, not PowerShell or cmd
- Runs backend and frontend in background mode
- Logs to `logs/backend.log` and `logs/frontend.log`
- View logs with: `tail -f logs/backend.log`
- If Node.js is missing, provides installation instructions
- Requires Python 3.11 or 3.12 (not 3.14 pre-release)

### Stopping the Application

```bash
# For all platforms (background mode):
./stop.sh

# If running in terminal windows (macOS/Linux):
# Close the terminal windows or press Ctrl+C in each
```

### Access the Application

Once started:
- **Frontend**: http://localhost:5173
- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

### Configure Settings

1. Open http://localhost:5173
2. Go to **Settings** page
3. Configure your preferences:
   - Trading Mode: Start with `paper` (safe!)
   - Webull credentials (optional for paper trading)
   - Risk management parameters
   - Email notifications (optional)
4. Click **Save Settings**
5. Restart the application (run `./start.sh` again)

### Start Trading

1. Go to **Control Panel**
2. Enter symbols to trade: `AAPL,MSFT,GOOGL`
3. Click **Start Trading**
4. Monitor performance on **Dashboard**

See [QUICKSTART.md](QUICKSTART.md) for detailed instructions.

## Architecture

```
DotTrader/
├── backend/              # FastAPI backend
│   ├── main.py          # Main application entry
│   ├── database.py      # Database models & initialization
│   ├── trading_engine.py    # Main trading orchestration
│   ├── signal_engine.py     # Signal generation
│   ├── options_selector.py  # Options contract selection
│   ├── webull_client.py     # Webull API wrapper
│   ├── backtest_engine.py   # Backtesting system
│   ├── notification_service.py  # Notifications
│   ├── models/          # SQLAlchemy models
│   └── routers/         # API endpoints
├── frontend/            # React frontend
│   └── src/
│       ├── pages/       # Dashboard, Control Panel, Analytics, etc.
│       └── services/    # API client
├── strategies/          # Trading strategies
│   └── vumanchucipher_b.py  # VuManChu Cipher B strategy
├── deploy/             # Raspberry Pi deployment
├── start.sh            # Universal startup script (all platforms)
├── stop.sh             # Stop background processes
└── .env                # Configuration (edit via web interface)
```

## Technology Stack

**Backend:**
- FastAPI - Async Python web framework
- SQLAlchemy + SQLite - Database ORM and storage
- pandas/numpy - Data analysis
- yfinance - Market data
- webull-python - Webull API integration
- APScheduler - Task scheduling
- aiosmtplib - Email notifications

**Frontend:**
- React + Vite - Modern UI framework
- TanStack Query - Data fetching
- Recharts - Performance charts
- Tailwind CSS - Styling

## Database Schema

- **trades**: Trade history with P&L
- **signals**: Generated trading signals
- **positions**: Open positions tracking
- **strategy_configs**: Strategy parameters (VuManChu Cipher B)
- **backtest_results**: Backtesting results and metrics

## Manual Installation (Advanced)

If you prefer manual setup or the startup script doesn't work:

### Backend Setup

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Initialize database (includes VuManChu Cipher B strategy)
python3 -c "import asyncio; from backend.database import init_db; asyncio.run(init_db())"

# Start backend
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Setup

In a separate terminal:

```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

## Configuration

All configuration is managed through the **Settings** page in the web interface. No need to manually edit files!

Key settings include:
- **Trading Mode**: `paper` (safe) or `live` (real money)
- **Check Interval**: How often to check for signals (default: 300 seconds)
- **Risk Management**: Max positions, position size limits, cooldown periods
- **Options Settings**: Expiry days (~365), min open interest, max bid-ask spread
- **Notifications**: Email and SMS alerts

Configuration is stored in `.env` file but should be edited via the Settings page.

## Using the Application

### Dashboard
- View real-time P&L (realized and unrealized)
- Monitor open positions with current prices
- See recent trades and signals
- Quick stats: win rate, total trades, account balance

### Control Panel
- Start/Stop trading engine
- Enter symbols to trade (comma-separated)
- View trading mode (paper/live)
- Configure risk parameters
- Emergency "Close All Positions" button

### Backtesting
- Test strategy on historical data
- Select symbol, date range, and timeframe
- View equity curves and drawdown charts
- Performance metrics: return, win rate, Sharpe ratio, max drawdown
- Compare multiple backtests

### Analytics
- Detailed performance charts
- Trade distribution (wins vs losses)
- P&L by symbol
- Signal distribution
- Trade history with filters

### Settings
- Edit all configuration via web interface
- Trading mode and system settings
- Webull credentials
- Risk management parameters
- Options selection criteria
- Email notifications setup

## VuManChu Cipher B Strategy

The system uses the VuManChu Cipher B Divergences strategy, which combines:

- **WaveTrend**: Primary oscillator for overbought/oversold conditions
- **RSI**: Relative Strength Index for momentum
- **MFI**: Money Flow Index for volume-weighted momentum
- **Stochastic RSI**: Additional momentum confirmation
- **Divergence Detection**: Identifies bullish and bearish divergences
- **Schaff Trend Cycle**: Trend direction indicator

**Signal Generation:**
- **BUY Signals**: 
  - WT crosses up in oversold zone with RSI confirmation
  - Bullish divergences with oversold conditions
  - "Gold Buy" - extreme oversold bounce with multiple confirmations
- **SELL Signals**:
  - WT crosses down in overbought zone with RSI confirmation
  - Bearish divergences with overbought conditions

Strategy parameters can be adjusted via the Settings page under Strategy Configuration.

## Testing Your Strategy

### 1. Backtest First
```bash
# Go to Backtesting page in web interface
# Select symbol: AAPL
# Set date range: Last 3-6 months
# Run backtest
# Analyze results: win rate, total return, max drawdown
```

### 2. Paper Trading (Required!)
- Set `TRADING_MODE=paper` in Settings
- Run for **2-4 weeks minimum**
- Monitor daily performance
- Check for errors or unexpected behavior
- Verify notifications work

### 3. Live Trading (Caution!)
- Only after successful paper trading
- Change to `TRADING_MODE=live` in Settings
- Start with small position sizes
- Monitor closely for first week
- Gradually increase position sizes

## Raspberry Pi Deployment

### Development/Testing on Raspberry Pi

For development or testing on Raspberry Pi, use the startup script:

```bash
cd DotTrader
./start.sh
```

This script automatically:
- Detects Raspberry Pi OS
- Installs Node.js via apt if needed
- Runs in background mode for SSH access
- Creates log files in `logs/` directory
- Can be stopped with `./stop.sh`

### Production Deployment on Raspberry Pi

For production deployment with auto-start on boot:

```bash
# Navigate to the DotTrader directory
cd DotTrader

# Run deployment script (does everything automatically)
sudo ./deploy/deploy.sh
```

This will:
- Install system dependencies (Python, Node.js, nginx)
- Set up Python virtual environment
- Install all dependencies
- Initialize database
- Build frontend
- Configure systemd service (auto-start on boot)
- Set up nginx reverse proxy
- Configure log rotation

After deployment:
```bash
# Start service
sudo systemctl start dottrader

# Check status
sudo systemctl status dottrader

# View logs
sudo journalctl -u dottrader -f

# Access via browser
http://raspberry-pi-ip
```

**Choose the right approach:**
- **Development/Testing**: `./start.sh` (easy to start/stop, see live logs)
- **Production**: `./deploy/deploy.sh` (auto-start, production-ready, nginx, systemd)

## API Documentation

Full API documentation available at: http://localhost:8000/docs

Key endpoints:
- `GET /api/status` - System status
- `GET /api/positions` - Current positions
- `GET /api/trades` - Trade history
- `GET /api/signals` - Recent signals
- `POST /api/trading/start` - Start trading engine
- `POST /api/trading/stop` - Stop trading engine
- `POST /api/backtest/run` - Run backtest
- `GET /api/config` - Get configuration
- `POST /api/config/update-multiple` - Update settings

## Troubleshooting

### Port Already in Use

**macOS/Linux:**
```bash
lsof -ti:8000 | xargs kill -9  # Backend
lsof -ti:5173 | xargs kill -9  # Frontend
```

**Windows (Git Bash):**
```bash
./stop.sh  # Uses taskkill and netstat to find/kill processes
```

### Reset Database
```bash
rm dottrader.db
python3 -c "import asyncio; from backend.database import init_db; asyncio.run(init_db())"
# On Windows, use 'python' instead of 'python3'
```

### Python Dependencies Issues
```bash
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
```

### Windows-Specific Issues

**PowerShell execution policy error with npm:**
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

**Python 3.14 compatibility:**
- Python 3.14 is a pre-release and lacks pre-built wheels for packages like pandas
- Solution: Install Python 3.11 or 3.12 from [python.org](https://www.python.org/downloads/)

**Services not starting:**
- Check `logs/backend.log` and `logs/frontend.log` for errors
- Ensure you're running from Git Bash, not PowerShell or cmd
- Verify Python and Node.js are in your PATH

### Logs
- Backend logs: Check terminal output or `logs/backend.log`
- Frontend logs: Check browser console or `logs/frontend.log`
- System logs (Raspberry Pi): `sudo journalctl -u dottrader`

## Safety & Risk Warnings

⚠️ **IMPORTANT DISCLAIMERS**:

- This software is for **educational purposes only**
- Trading involves **substantial risk of loss**
- Past performance is **not indicative** of future results
- The authors are **not responsible** for any financial losses
- **Always test in paper trading mode first** (2-4 weeks minimum)
- Never trade with money you **cannot afford to lose**
- **Monitor your account regularly**
- Be aware of **market risks and volatility**

### Risk Management Features:
- Position size limits (% of portfolio)
- Maximum number of open positions
- Cooldown periods between trades
- Market hours validation
- Minimum account balance checks
- Emergency stop functionality

## Development

### Adding Custom Indicators

Edit `strategies/vumanchucipher_b.py`:

```python
def calculate_indicators(self, df):
    # Add your custom indicator
    df['my_indicator'] = df['close'].rolling(window=20).mean()
    return df

def generate_signal(self, df):
    current = df.iloc[-1]
    
    # Use your indicator in signal logic
    if current['my_indicator'] > current['close']:
        return 'BUY'
    
    return 'HOLD'
```

Update strategy parameters in Settings page or database.

### Running Tests
```bash
pytest tests/
```

### Code Structure
- `backend/` - All Python backend code
- `frontend/src/` - All React frontend code
- `strategies/` - Trading strategy implementations
- `deploy/` - Deployment scripts and configurations

## Performance Optimization

For Raspberry Pi:
- SQLite with WAL mode for better concurrency
- Aggressive caching of market data
- Async I/O throughout
- Configurable check intervals
- Resource monitoring

## Security

- Credentials stored in `.env` file (never commit to git)
- Passwords masked in web interface
- Simple token-based auth for local deployment
- CORS configured for frontend
- Rate limiting on API endpoints
- HTTPS support via nginx (production)

## Support & Contributing

- **Issues**: Report bugs via GitHub Issues
- **Documentation**: See docs in `README.md` and `QUICKSTART.md`
- **Contributions**: Pull requests welcome

## License

MIT License - see LICENSE file for details

## Acknowledgments

- Webull community for the Python API library
- VuManChu for the original Cipher B indicator
- FastAPI and React communities for excellent frameworks

---

**Happy Trading! 📈** 

Remember: Start with paper trading, test thoroughly, and never risk more than you can afford to lose.
