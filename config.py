"""
Configuration file for the Stock Market Trading Bot
"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    # API Configuration
    ALPHA_VANTAGE_API_KEY = os.getenv('ALPHA_VANTAGE_API_KEY', '')
    TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '')
    TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID', '')
    
    # Email Configuration
    EMAIL_HOST = os.getenv('EMAIL_HOST', 'smtp.gmail.com')
    EMAIL_PORT = int(os.getenv('EMAIL_PORT', '587'))
    EMAIL_USER = os.getenv('EMAIL_USER', '')
    EMAIL_PASSWORD = os.getenv('EMAIL_PASSWORD', '')
    
    # Trading Configuration
    DEFAULT_PORTFOLIO_SIZE = float(os.getenv('DEFAULT_PORTFOLIO_SIZE', '10000'))
    RISK_PERCENTAGE = float(os.getenv('RISK_PERCENTAGE', '2'))
    STOP_LOSS_PERCENTAGE = float(os.getenv('STOP_LOSS_PERCENTAGE', '5'))
    TAKE_PROFIT_PERCENTAGE = float(os.getenv('TAKE_PROFIT_PERCENTAGE', '15'))
    
    # Technical Indicators Configuration
    RSI_PERIOD = 14
    RSI_OVERSOLD = 30
    RSI_OVERBOUGHT = 70
    
    MACD_FAST = 12
    MACD_SLOW = 26
    MACD_SIGNAL = 9
    
    BB_PERIOD = 20
    BB_STD = 2
    
    MA_SHORT = 20
    MA_LONG = 50
    
    # Data Configuration
    DATA_SOURCE = 'yfinance'  # 'yfinance', 'alpha_vantage'
    DEFAULT_PERIOD = '1y'
    DEFAULT_INTERVAL = '1d'
    
    # Backtesting Configuration
    BACKTEST_START_DATE = '2020-01-01'
    BACKTEST_END_DATE = '2023-12-31'
    INITIAL_CAPITAL = 100000
    COMMISSION = 0.001  # 0.1% commission per trade
    
    # Default Stock Watchlist
    DEFAULT_WATCHLIST = [
        'AAPL', 'GOOGL', 'MSFT', 'AMZN', 'TSLA',
        'NVDA', 'META', 'NFLX', 'AMD', 'BABA'
    ]
    
    # Alert Thresholds
    ALERT_COOLDOWN_MINUTES = 60  # Minimum time between alerts for same stock
    MAX_ALERTS_PER_DAY = 10
    
    # Database Configuration
    DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///stock_data.db')
    
    # Dashboard Configuration
    DASHBOARD_HOST = '127.0.0.1'
    DASHBOARD_PORT = 8501
    
    # Logging Configuration
    LOG_LEVEL = 'INFO'
    LOG_FILE = 'logs/trading_bot.log'