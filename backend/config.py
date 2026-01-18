"""
Configuration management for DotTrader application.
"""

from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Application Settings
    app_name: str = Field(default="DotTrader", alias="APP_NAME")
    app_version: str = Field(default="1.0.0", alias="APP_VERSION")
    environment: str = Field(default="development", alias="ENVIRONMENT")
    debug: bool = Field(default=True, alias="DEBUG")
    
    # Server Configuration
    host: str = Field(default="0.0.0.0", alias="HOST")
    port: int = Field(default=8000, alias="PORT")
    frontend_url: str = Field(default="http://localhost:5173", alias="FRONTEND_URL")
    
    # Database
    database_url: str = Field(
        default="sqlite+aiosqlite:///./dottrader.db",
        alias="DATABASE_URL"
    )
    
    # Trading Mode
    trading_mode: str = Field(default="paper", alias="TRADING_MODE")  # paper or live
    check_interval_seconds: int = Field(default=300, alias="CHECK_INTERVAL_SECONDS")
    default_timeframe: str = Field(default="1h", alias="DEFAULT_TIMEFRAME")  # 1m, 5m, 15m, 1h, 4h, 1d

    # Paper Trading
    paper_trading_initial_balance: float = Field(default=100000.0, alias="PAPER_TRADING_INITIAL_BALANCE")
    
    # Webull Credentials
    webull_username: str = Field(default="", alias="WEBULL_USERNAME")
    webull_password: str = Field(default="", alias="WEBULL_PASSWORD")
    webull_device_id: str = Field(default="", alias="WEBULL_DEVICE_ID")
    webull_mfa_secret: Optional[str] = Field(default=None, alias="WEBULL_MFA_SECRET")
    
    # Market Data API Keys
    alpha_vantage_api_key: Optional[str] = Field(default=None, alias="ALPHA_VANTAGE_API_KEY")
    polygon_api_key: Optional[str] = Field(default=None, alias="POLYGON_API_KEY")

    # Alpaca Credentials (for historical options data)
    alpaca_api_key: Optional[str] = Field(default=None, alias="ALPACA_API_KEY")
    alpaca_api_secret: Optional[str] = Field(default=None, alias="ALPACA_API_SECRET")
    
    # Risk Management
    max_positions: int = Field(default=5, alias="MAX_POSITIONS")
    max_position_size_percent: float = Field(default=10.0, alias="MAX_POSITION_SIZE_PERCENT")
    min_account_balance: float = Field(default=1000.0, alias="MIN_ACCOUNT_BALANCE")
    cooldown_period_minutes: int = Field(default=60, alias="COOLDOWN_PERIOD_MINUTES")
    scale_in_aggression: float = Field(default=25.0, alias="SCALE_IN_AGGRESSION")  # 5-100%
    stop_loss_pct: float = Field(default=0.0, alias="STOP_LOSS_PCT")  # 0 = disabled
    take_profit_pct: float = Field(default=0.0, alias="TAKE_PROFIT_PCT")  # 0 = disabled
    
    # Options Selection
    options_expiry_days: int = Field(default=365, alias="OPTIONS_EXPIRY_DAYS")
    min_open_interest: int = Field(default=100, alias="MIN_OPEN_INTEREST")
    max_bid_ask_spread_percent: float = Field(default=5.0, alias="MAX_BID_ASK_SPREAD_PERCENT")
    
    # Notifications
    enable_email_notifications: bool = Field(default=False, alias="ENABLE_EMAIL_NOTIFICATIONS")
    smtp_host: str = Field(default="smtp.gmail.com", alias="SMTP_HOST")
    smtp_port: int = Field(default=587, alias="SMTP_PORT")
    smtp_username: str = Field(default="", alias="SMTP_USERNAME")
    smtp_password: str = Field(default="", alias="SMTP_PASSWORD")
    email_from: str = Field(default="", alias="EMAIL_FROM")
    email_to: str = Field(default="", alias="EMAIL_TO")
    
    enable_sms_notifications: bool = Field(default=False, alias="ENABLE_SMS_NOTIFICATIONS")
    twilio_account_sid: Optional[str] = Field(default=None, alias="TWILIO_ACCOUNT_SID")
    twilio_auth_token: Optional[str] = Field(default=None, alias="TWILIO_AUTH_TOKEN")
    twilio_from_number: Optional[str] = Field(default=None, alias="TWILIO_FROM_NUMBER")
    twilio_to_number: Optional[str] = Field(default=None, alias="TWILIO_TO_NUMBER")
    
    # Security
    secret_key: str = Field(
        default="change_this_to_a_random_secret_key_in_production",
        alias="SECRET_KEY"
    )
    api_token: str = Field(default="your_secure_api_token_here", alias="API_TOKEN")
    
    # Logging
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    log_file: str = Field(default="logs/dottrader.log", alias="LOG_FILE")
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()


