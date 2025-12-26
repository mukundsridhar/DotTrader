"""
Notification service for sending alerts via email and SMS.

Sends notifications for trade execution, signals, errors, and daily summaries.
"""

import asyncio
from typing import List, Dict, Any
from datetime import datetime
import aiosmtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from backend.utils.logger import get_logger
from backend.config import settings

logger = get_logger(__name__)


class NotificationService:
    """Service for sending notifications via multiple channels."""
    
    def __init__(self):
        """Initialize notification service."""
        self.email_enabled = settings.enable_email_notifications
        self.sms_enabled = settings.enable_sms_notifications
    
    async def send_trade_notification(
        self,
        symbol: str,
        action: str,
        contract: Dict[str, Any],
        quantity: int,
        price: float,
        success: bool = True
    ):
        """
        Send notification about trade execution.
        
        Args:
            symbol: Stock symbol
            action: 'BUY' or 'SELL'
            contract: Contract details
            quantity: Number of contracts
            price: Execution price
            success: Whether trade was successful
        """
        status = "EXECUTED" if success else "FAILED"
        
        subject = f"Trade {status}: {action} {symbol}"
        
        message = f"""
Trade Notification
==================

Status: {status}
Action: {action}
Symbol: {symbol}
Quantity: {quantity} contracts
Price: ${price:.2f}
Total Value: ${price * quantity * 100:.2f}

Contract Details:
- Strike: ${contract.get('strike', 0):.2f}
- Expiration: {contract.get('expiration_date', 'N/A')}
- Type: {contract.get('option_type', 'N/A')}

Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
        
        await self._send_notification(subject, message)
    
    async def send_signal_notification(
        self,
        symbol: str,
        signal_type: str,
        strategy: str,
        indicators: Dict[str, float]
    ):
        """
        Send notification about new signal.
        
        Args:
            symbol: Stock symbol
            signal_type: 'BUY', 'SELL', or 'HOLD'
            strategy: Strategy name
            indicators: Indicator values
        """
        if signal_type == 'HOLD':
            return  # Don't send notifications for HOLD signals
        
        subject = f"Signal: {signal_type} {symbol}"
        
        indicators_str = "\n".join([f"- {k}: {v:.2f}" for k, v in indicators.items() if v is not None])
        
        message = f"""
Signal Notification
===================

Signal: {signal_type}
Symbol: {symbol}
Strategy: {strategy}

Indicators:
{indicators_str}

Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
        
        await self._send_notification(subject, message)
    
    async def send_error_notification(
        self,
        error_type: str,
        error_message: str,
        context: Dict[str, Any] = None
    ):
        """
        Send notification about error condition.
        
        Args:
            error_type: Type of error
            error_message: Error message
            context: Additional context information
        """
        subject = f"Error: {error_type}"
        
        context_str = ""
        if context:
            context_str = "\n\nContext:\n" + "\n".join([f"- {k}: {v}" for k, v in context.items()])
        
        message = f"""
Error Notification
==================

Error Type: {error_type}
Message: {error_message}
{context_str}

Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
        
        await self._send_notification(subject, message)
    
    async def send_daily_summary(
        self,
        total_pnl: float,
        trades_today: int,
        win_rate: float,
        positions: List[Dict[str, Any]]
    ):
        """
        Send daily P&L summary.
        
        Args:
            total_pnl: Total P&L for the day
            trades_today: Number of trades executed
            win_rate: Win rate percentage
            positions: Current open positions
        """
        subject = f"Daily Summary - P&L: ${total_pnl:+.2f}"
        
        positions_str = "\n".join([
            f"- {pos['symbol']}: {pos['quantity']} contracts @ ${pos['current_price']:.2f} (P&L: ${pos.get('unrealized_pnl', 0):+.2f})"
            for pos in positions
        ])
        
        if not positions_str:
            positions_str = "No open positions"
        
        message = f"""
Daily Trading Summary
=====================

Performance:
- Total P&L: ${total_pnl:+.2f}
- Trades Executed: {trades_today}
- Win Rate: {win_rate:.1f}%

Open Positions:
{positions_str}

Date: {datetime.now().strftime('%Y-%m-%d')}
"""
        
        await self._send_notification(subject, message)
    
    async def send_system_notification(self, event: str, message: str):
        """
        Send system event notification.
        
        Args:
            event: Event type (startup, shutdown, etc.)
            message: Event message
        """
        subject = f"System Event: {event}"
        
        full_message = f"""
System Notification
===================

Event: {event}
Message: {message}

Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
        
        await self._send_notification(subject, full_message)
    
    async def _send_notification(self, subject: str, message: str):
        """
        Send notification via all enabled channels.
        
        Args:
            subject: Notification subject
            message: Notification message
        """
        tasks = []
        
        if self.email_enabled:
            tasks.append(self._send_email(subject, message))
        
        if self.sms_enabled:
            tasks.append(self._send_sms(message))
        
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
    
    async def _send_email(self, subject: str, message: str):
        """
        Send email notification.
        
        Args:
            subject: Email subject
            message: Email body
        """
        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = settings.email_from
            msg['To'] = settings.email_to
            msg['Subject'] = f"[DotTrader] {subject}"
            
            # Attach body
            msg.attach(MIMEText(message, 'plain'))
            
            # Send email
            await aiosmtplib.send(
                msg,
                hostname=settings.smtp_host,
                port=settings.smtp_port,
                username=settings.smtp_username,
                password=settings.smtp_password,
                start_tls=True
            )
            
            logger.info(f"Email sent: {subject}")
            
        except Exception as e:
            logger.error(f"Error sending email: {e}")
    
    async def _send_sms(self, message: str):
        """
        Send SMS notification via Twilio.
        
        Args:
            message: SMS message
        """
        try:
            # Import Twilio client
            from twilio.rest import Client
            
            client = Client(
                settings.twilio_account_sid,
                settings.twilio_auth_token
            )
            
            # Send SMS
            sms = client.messages.create(
                body=message[:160],  # Limit to 160 characters
                from_=settings.twilio_from_number,
                to=settings.twilio_to_number
            )
            
            logger.info(f"SMS sent: {sms.sid}")
            
        except ImportError:
            logger.error("Twilio library not installed. Install with: pip install twilio")
        except Exception as e:
            logger.error(f"Error sending SMS: {e}")


