"""
Notification System - Email, SMS, and desktop alerts for trading signals
"""
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from typing import List, Dict, Optional
import json
import os

from config import Config

logger = logging.getLogger(__name__)

class NotificationManager:
    """Manages various types of notifications"""
    
    def __init__(self):
        self.config = Config()
        self.last_notifications = {}  # Track last notification times
        
    def send_email_alert(self, subject: str, message: str, recipients: List[str] = None) -> bool:
        """
        Send email alert
        
        Args:
            subject: Email subject
            message: Email message body
            recipients: List of recipient emails (optional)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if not self.config.EMAIL_USER or not self.config.EMAIL_PASSWORD:
                logger.warning("Email credentials not configured")
                return False
            
            recipients = recipients or [self.config.EMAIL_USER]
            
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.config.EMAIL_USER
            msg['To'] = ', '.join(recipients)
            msg['Subject'] = subject
            
            # Add body
            msg.attach(MIMEText(message, 'plain'))
            
            # Send email
            server = smtplib.SMTP(self.config.EMAIL_HOST, self.config.EMAIL_PORT)
            server.starttls()
            server.login(self.config.EMAIL_USER, self.config.EMAIL_PASSWORD)
            server.sendmail(self.config.EMAIL_USER, recipients, msg.as_string())
            server.quit()
            
            logger.info(f"Email sent successfully to {recipients}")
            return True
            
        except Exception as e:
            logger.error(f"Error sending email: {str(e)}")
            return False
    
    def send_desktop_notification(self, title: str, message: str) -> bool:
        """
        Send desktop notification (Windows)
        
        Args:
            title: Notification title
            message: Notification message
            
        Returns:
            True if successful, False otherwise
        """
        try:
            import win10toast
            toaster = win10toast.ToastNotifier()
            toaster.show_toast(title, message, duration=10)
            
            logger.info(f"Desktop notification sent: {title}")
            return True
            
        except ImportError:
            logger.warning("win10toast not available for desktop notifications")
            return False
        except Exception as e:
            logger.error(f"Error sending desktop notification: {str(e)}")
            return False
    
    def send_trading_alert(self, recommendations: List[Dict]) -> bool:
        """
        Send trading alert with recommendations
        
        Args:
            recommendations: List of trading recommendations
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if not recommendations:
                return False
            
            # Check cooldown
            if not self._check_alert_cooldown("trading_alert"):
                logger.info("Trading alert on cooldown")
                return False
            
            # Format message
            subject = f"Trading Alert - {len(recommendations)} New Recommendations"
            message = self._format_trading_alert_message(recommendations)
            
            # Send notifications
            email_sent = self.send_email_alert(subject, message)
            desktop_sent = self.send_desktop_notification(subject, f"{len(recommendations)} new trading recommendations available")
            
            if email_sent or desktop_sent:
                self._update_last_notification("trading_alert")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error sending trading alert: {str(e)}")
            return False
    
    def send_market_summary(self, market_data: Dict) -> bool:
        """
        Send market summary notification
        
        Args:
            market_data: Market analysis data
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if not market_data:
                return False
            
            summary = market_data.get('summary', {})
            
            subject = f"Market Summary - {summary.get('sentiment', 'Unknown')} Sentiment"
            message = self._format_market_summary_message(market_data)
            
            return self.send_email_alert(subject, message)
            
        except Exception as e:
            logger.error(f"Error sending market summary: {str(e)}")
            return False
    
    def send_portfolio_alert(self, portfolio_data: Dict) -> bool:
        """
        Send portfolio performance alert
        
        Args:
            portfolio_data: Portfolio metrics data
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if not portfolio_data:
                return False
            
            subject = "Portfolio Performance Update"
            message = self._format_portfolio_alert_message(portfolio_data)
            
            return self.send_email_alert(subject, message)
            
        except Exception as e:
            logger.error(f"Error sending portfolio alert: {str(e)}")
            return False
    
    def send_risk_alert(self, risk_message: str, severity: str = "medium") -> bool:
        """
        Send risk management alert
        
        Args:
            risk_message: Risk alert message
            severity: Alert severity (low, medium, high)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            severity_upper = severity.upper()
            subject = f"RISK ALERT - {severity_upper}"
            
            message = f"""
RISK MANAGEMENT ALERT

Severity: {severity_upper}
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Alert Details:
{risk_message}

Please review your positions and consider appropriate risk management actions.

This is an automated message from your Stock Market AI Trading Bot.
            """.strip()
            
            # Send email and desktop notification for high severity
            email_sent = self.send_email_alert(subject, message)
            
            if severity.lower() == "high":
                desktop_sent = self.send_desktop_notification(subject, risk_message)
                return email_sent or desktop_sent
            
            return email_sent
            
        except Exception as e:
            logger.error(f"Error sending risk alert: {str(e)}")
            return False
    
    def _check_alert_cooldown(self, alert_type: str) -> bool:
        """Check if alert is on cooldown"""
        try:
            cooldown_minutes = self.config.ALERT_COOLDOWN_MINUTES
            
            if alert_type not in self.last_notifications:
                return True
            
            last_time = self.last_notifications[alert_type]
            time_diff = (datetime.now() - last_time).total_seconds() / 60
            
            return time_diff >= cooldown_minutes
            
        except Exception as e:
            logger.error(f"Error checking cooldown: {str(e)}")
            return True
    
    def _update_last_notification(self, alert_type: str):
        """Update last notification time"""
        self.last_notifications[alert_type] = datetime.now()
    
    def _format_trading_alert_message(self, recommendations: List[Dict]) -> str:
        """Format trading alert message"""
        try:
            message = f"""
TRADING RECOMMENDATIONS ALERT

Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Number of Recommendations: {len(recommendations)}

RECOMMENDATIONS:
{'='*50}
"""
            
            for i, rec in enumerate(recommendations, 1):
                message += f"""
{i}. {rec['symbol']} - {rec['signal']}
   Current Price: ${rec['current_price']:.2f}
   Target Price:  ${rec['target_price']:.2f}
   Stop Loss:     ${rec['stop_loss']:.2f}
   Confidence:    {rec['confidence']:.1%}
   Position Size: {rec['position_size']} shares
   Reasoning:     {rec['reasoning'][:100]}...
   
"""
            
            message += f"""
{'='*50}

IMPORTANT DISCLAIMER:
These are algorithmic recommendations for educational purposes only.
Always conduct your own research and consider consulting with a financial advisor.
Past performance does not guarantee future results.

This is an automated message from your Stock Market AI Trading Bot.
            """.strip()
            
            return message
            
        except Exception as e:
            logger.error(f"Error formatting trading alert: {str(e)}")
            return f"Error formatting alert: {str(e)}"
    
    def _format_market_summary_message(self, market_data: Dict) -> str:
        """Format market summary message"""
        try:
            summary = market_data.get('summary', {})
            indices = market_data.get('market_indices', {})
            
            message = f"""
MARKET SUMMARY REPORT

Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

MARKET OVERVIEW:
{'='*30}
Market Sentiment: {summary.get('sentiment', 'Unknown')}
Average Technical Score: {summary.get('avg_technical_score', 'N/A')}/100
Stocks Analyzed: {summary.get('total_analyzed', 0)}

SIGNAL DISTRIBUTION:
Buy Signals: {summary.get('buy_signals', 0)}
Sell Signals: {summary.get('sell_signals', 0)}
Hold Signals: {summary.get('hold_signals', 0)}

MARKET INDICES:
{'='*30}
"""
            
            for symbol, data in indices.items():
                message += f"{data.get('name', symbol)}: {data.get('current_value', 0):.2f} "
                message += f"({data.get('change_percent', 0):+.2f}%)\n"
            
            message += f"""

This is an automated market summary from your Stock Market AI Trading Bot.
            """.strip()
            
            return message
            
        except Exception as e:
            logger.error(f"Error formatting market summary: {str(e)}")
            return f"Error formatting summary: {str(e)}"
    
    def _format_portfolio_alert_message(self, portfolio_data: Dict) -> str:
        """Format portfolio alert message"""
        try:
            message = f"""
PORTFOLIO PERFORMANCE UPDATE

Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

PORTFOLIO METRICS:
{'='*30}
Total Value: ${portfolio_data.get('total_value', 0):,.2f}
Cash Available: ${portfolio_data.get('total_cash', 0):,.2f}
Total Invested: ${portfolio_data.get('total_invested', 0):,.2f}
Unrealized P&L: ${portfolio_data.get('unrealized_pnl', 0):,.2f} ({portfolio_data.get('unrealized_pnl_percent', 0):.2f}%)

RISK METRICS:
Number of Positions: {portfolio_data.get('number_of_positions', 0)}
Largest Position: {portfolio_data.get('largest_position_percent', 0):.1f}%
Risk Exposure: {portfolio_data.get('risk_exposure', 0):.1f}%
Diversification Score: {portfolio_data.get('diversification_score', 0):.1f}/100

This is an automated portfolio update from your Stock Market AI Trading Bot.
            """.strip()
            
            return message
            
        except Exception as e:
            logger.error(f"Error formatting portfolio alert: {str(e)}")
            return f"Error formatting portfolio alert: {str(e)}"
    
    def test_notifications(self) -> Dict[str, bool]:
        """Test all notification systems"""
        results = {}
        
        # Test email
        try:
            results['email'] = self.send_email_alert(
                "Test Email", 
                "This is a test email from your Stock Market AI Trading Bot."
            )
        except Exception as e:
            logger.error(f"Email test failed: {str(e)}")
            results['email'] = False
        
        # Test desktop notification
        try:
            results['desktop'] = self.send_desktop_notification(
                "Test Notification",
                "This is a test desktop notification from your trading bot."
            )
        except Exception as e:
            logger.error(f"Desktop test failed: {str(e)}")
            results['desktop'] = False
        
        return results

# Scheduled notification functions
def schedule_daily_summary(bot_instance):
    """Function to be called by scheduler for daily market summary"""
    try:
        notification_manager = NotificationManager()
        
        # Get market analysis
        analysis_results = bot_instance.analyze_market()
        
        if analysis_results:
            # Send market summary
            notification_manager.send_market_summary(analysis_results)
            
            # Get recommendations
            recommendations = bot_instance.get_daily_recommendations()
            
            # Send trading alerts if there are recommendations
            if recommendations:
                notification_manager.send_trading_alert(recommendations)
                
            logger.info("Scheduled daily summary sent")
        else:
            logger.warning("No market data available for daily summary")
            
    except Exception as e:
        logger.error(f"Error in scheduled daily summary: {str(e)}")

def schedule_portfolio_update(portfolio_manager):
    """Function to be called by scheduler for portfolio updates"""
    try:
        notification_manager = NotificationManager()
        
        # Get portfolio metrics
        metrics = portfolio_manager.get_portfolio_metrics()
        
        # Send portfolio alert
        portfolio_data = {
            'total_value': metrics.total_value,
            'total_cash': metrics.total_cash,
            'total_invested': metrics.total_invested,
            'unrealized_pnl': metrics.unrealized_pnl,
            'unrealized_pnl_percent': metrics.unrealized_pnl_percent,
            'number_of_positions': metrics.number_of_positions,
            'largest_position_percent': metrics.largest_position_percent,
            'risk_exposure': metrics.risk_exposure,
            'diversification_score': metrics.diversification_score
        }
        
        notification_manager.send_portfolio_alert(portfolio_data)
        logger.info("Scheduled portfolio update sent")
        
    except Exception as e:
        logger.error(f"Error in scheduled portfolio update: {str(e)}")

# Example usage
if __name__ == "__main__":
    print("Testing Notification System...")
    
    # Initialize notification manager
    notification_manager = NotificationManager()
    
    # Test notifications
    results = notification_manager.test_notifications()
    
    print(f"Email test: {'✓' if results.get('email') else '✗'}")
    print(f"Desktop test: {'✓' if results.get('desktop') else '✗'}")
    
    # Test trading alert
    sample_recommendations = [
        {
            'symbol': 'AAPL',
            'signal': 'BUY',
            'current_price': 150.0,
            'target_price': 160.0,
            'stop_loss': 142.5,
            'confidence': 0.85,
            'position_size': 100,
            'reasoning': 'Strong technical momentum with RSI oversold and MACD bullish crossover'
        }
    ]
    
    alert_sent = notification_manager.send_trading_alert(sample_recommendations)
    print(f"Trading alert test: {'✓' if alert_sent else '✗'}")
    
    print("Notification system loaded successfully!")