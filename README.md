# DotTrader - Automated Options Trading System

An automated options trading system designed to run on Raspberry Pi, integrating with Webull to execute trades based on proprietary trading algorithms.

## Features

- **Signal Generation**: Real-time signal generation based on technical indicators
- **Options Trading**: Automated selection and trading of ATM options contracts (~1 year expiry)
- **Paper Trading**: Safe testing environment with simulated trades
- **Backtesting**: Comprehensive backtesting engine with performance metrics
- **Risk Management**: Position sizing, max positions, cooldown periods
- **Notifications**: Email and SMS alerts for trades and errors
- **Web Dashboard**: Modern React frontend for monitoring and control
- **Raspberry Pi Ready**: Optimized for deployment on Raspberry Pi 4

## Architecture

```
DotTrader/
├── backend/           # FastAPI backend
│   ├── main.py       # Main application
│   ├── database.py   # Database models
│   ├── trading_engine.py
│   ├── signal_engine.py
│   ├── options_selector.py
│   ├── webull_client.py
│   ├── backtest_engine.py
│   └── routers/      # API endpoints
├── frontend/         # React frontend
│   └── src/
│       ├── pages/    # Dashboard, Control Panel, etc.
│       └── services/ # API client
├── strategies/       # Trading strategies
├── deploy/          # Deployment scripts
└── tests/           # Test files
```

## Requirements

### Hardware
- Raspberry Pi 4 (4GB+ RAM recommended)
- MicroSD card (32GB+ recommended)
- Stable internet connection

### Software
- Python 3.9+
- Node.js 18+
- SQLite3
- Nginx (for production)

## Installation

### Quick Start (Raspberry Pi)

1. Clone the repository:
```bash
git clone https://github.com/yourusername/DotTrader.git
cd DotTrader
```

2. Run the deployment script:
```bash
chmod +x deploy/deploy.sh
./deploy/deploy.sh
```

3. Configure your settings:
```bash
nano .env
```

4. Start the service:
```bash
sudo systemctl start dottrader
```

5. Access the web interface:
```
http://your-raspberry-pi-ip
```

### Manual Installation

#### Backend Setup

1. Create virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your configuration
```

4. Initialize database:
```bash
python -c "import asyncio; from backend.database import init_db; asyncio.run(init_db())"
```

5. Run the backend:
```bash
uvicorn backend.main:app --reload
```

#### Frontend Setup

1. Install dependencies:
```bash
cd frontend
npm install
```

2. Run development server:
```bash
npm run dev
```

3. Build for production:
```bash
npm run build
```

## Configuration

### Environment Variables

Key configuration options in `.env`:

- `TRADING_MODE`: `paper` or `live`
- `WEBULL_USERNAME`: Your Webull account email
- `WEBULL_PASSWORD`: Your Webull password
- `MAX_POSITIONS`: Maximum number of open positions
- `MAX_POSITION_SIZE_PERCENT`: Maximum % of portfolio per trade
- `OPTIONS_EXPIRY_DAYS`: Target options expiration (~365 for 1 year)

### Strategy Configuration

1. Create your Python strategy in `strategies/your_strategy.py` following the existing pattern
2. Implement required methods: `calculate_indicators()` and `generate_signal()`
3. Add strategy to database via the API or Settings page
4. Configure strategy parameters via the web interface

## Usage

### Starting the Trading Engine

1. Access the Control Panel in the web interface
2. Select your strategy
3. Enter symbols to trade (comma-separated)
4. Click "Start Trading"

### Running a Backtest

1. Navigate to the Backtesting page
2. Configure parameters:
   - Symbol
   - Strategy
   - Date range
   - Initial balance
3. Click "Run Backtest"
4. View results and performance metrics

### Monitoring

- **Dashboard**: View real-time P&L, positions, and recent trades
- **Analytics**: Detailed performance analysis and charts
- **Logs**: `sudo journalctl -u dottrader -f`

## API Documentation

Once running, access the API documentation at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### Key Endpoints

- `GET /api/status` - System status
- `GET /api/positions` - Current positions
- `GET /api/trades` - Trade history
- `POST /api/trading/start` - Start trading engine
- `POST /api/backtest/run` - Run backtest

## Safety & Risk Management

### Paper Trading First
Always test thoroughly in paper trading mode before going live:
1. Run for at least 2-4 weeks
2. Verify strategy performance
3. Monitor for errors

### Risk Controls
- Position size limits
- Maximum open positions
- Cooldown periods between trades
- Market hours validation
- Circuit breakers for unusual conditions

### Monitoring
- Enable email/SMS notifications
- Monitor logs regularly
- Check dashboard daily
- Set up alerts for errors

## Troubleshooting

### Backend won't start
```bash
# Check logs
sudo journalctl -u dottrader -n 50

# Verify Python dependencies
source venv/bin/activate
pip install -r requirements.txt
```

### Frontend build fails
```bash
cd frontend
rm -rf node_modules package-lock.json
npm install
npm run build
```

### Database errors
```bash
# Reset database (WARNING: deletes all data)
rm dottrader.db
python -c "import asyncio; from backend.database import init_db; asyncio.run(init_db())"
```

### Webull authentication fails
- Verify credentials in `.env`
- Check if 2FA is enabled (may require MFA secret)
- Ensure webull-python library is up to date

## Development

### Running Tests
```bash
pytest tests/
```

### Adding a New Strategy

1. Create Python strategy file in `strategies/` following the existing pattern
2. Implement `calculate_indicators()` and `generate_signal()` methods
3. Test with backtesting
4. Add to database and deploy via web interface

### Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## Security Notes

- Store sensitive data in `.env` file
- Never commit credentials to git
- Use strong passwords
- Enable firewall on Raspberry Pi
- Consider VPN for remote access
- Regularly update dependencies

## License

MIT License - see LICENSE file for details

## Disclaimer

**IMPORTANT**: This software is for educational purposes only. Trading involves substantial risk of loss. Past performance is not indicative of future results. The authors are not responsible for any financial losses incurred through the use of this software.

- Test thoroughly in paper trading mode
- Understand the strategies you're using
- Never trade with money you can't afford to lose
- Monitor your account regularly
- Be aware of market risks

## Support

For issues, questions, or contributions:
- GitHub Issues: https://github.com/yourusername/DotTrader/issues
- Documentation: See docs/ folder
- Email: support@dottrader.example.com

## Acknowledgments

- Webull community for the Python library
- FastAPI and React communities
