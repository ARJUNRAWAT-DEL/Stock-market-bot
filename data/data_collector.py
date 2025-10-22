"""
Data collection module for fetching stock market data
"""
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
from typing import Dict, List, Optional, Tuple
import requests
from config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class StockDataCollector:
    """Class for collecting stock market data from various sources"""
    
    def __init__(self):
        self.config = Config()
        
    def fetch_stock_data(self, symbol: str, period: str = "1y", interval: str = "1d") -> pd.DataFrame:
        """
        Fetch stock data using yfinance
        
        Args:
            symbol: Stock symbol (e.g., 'AAPL')
            period: Period to fetch data for ('1d', '5d', '1mo', '3mo', '6mo', '1y', '2y', '5y', '10y', 'ytd', 'max')
            interval: Data interval ('1m', '2m', '5m', '15m', '30m', '60m', '90m', '1h', '1d', '5d', '1wk', '1mo', '3mo')
            
        Returns:
            DataFrame with OHLCV data
        """
        try:
            ticker = yf.Ticker(symbol)
            data = ticker.history(period=period, interval=interval)
            
            if data.empty:
                logger.warning(f"No data found for symbol {symbol}")
                return pd.DataFrame()
                
            # Ensure proper column names
            data.columns = [col.title() for col in data.columns]
            data.index.name = 'Date'
            
            logger.info(f"Successfully fetched {len(data)} rows of data for {symbol}")
            return data
            
        except Exception as e:
            logger.error(f"Error fetching data for {symbol}: {str(e)}")
            return pd.DataFrame()
    
    def fetch_multiple_stocks(self, symbols: List[str], period: str = "1y", interval: str = "1d") -> Dict[str, pd.DataFrame]:
        """
        Fetch data for multiple stocks
        
        Args:
            symbols: List of stock symbols
            period: Period to fetch data for
            interval: Data interval
            
        Returns:
            Dictionary with symbol as key and DataFrame as value
        """
        data_dict = {}
        
        for symbol in symbols:
            data = self.fetch_stock_data(symbol, period, interval)
            if not data.empty:
                data_dict[symbol] = data
            else:
                logger.warning(f"No data collected for {symbol}")
                
        logger.info(f"Successfully collected data for {len(data_dict)} out of {len(symbols)} symbols")
        return data_dict
    
    def get_stock_info(self, symbol: str) -> Dict:
        """
        Get detailed stock information
        
        Args:
            symbol: Stock symbol
            
        Returns:
            Dictionary with stock information
        """
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            
            # Extract key information
            stock_info = {
                'symbol': symbol,
                'company_name': info.get('longName', 'N/A'),
                'sector': info.get('sector', 'N/A'),
                'industry': info.get('industry', 'N/A'),
                'market_cap': info.get('marketCap', 0),
                'pe_ratio': info.get('trailingPE', 0),
                'dividend_yield': info.get('dividendYield', 0),
                'beta': info.get('beta', 0),
                '52_week_high': info.get('fiftyTwoWeekHigh', 0),
                '52_week_low': info.get('fiftyTwoWeekLow', 0),
                'current_price': info.get('currentPrice', 0),
                'previous_close': info.get('previousClose', 0),
                'volume': info.get('volume', 0),
                'avg_volume': info.get('averageVolume', 0)
            }
            
            return stock_info
            
        except Exception as e:
            logger.error(f"Error fetching info for {symbol}: {str(e)}")
            return {}
    
    def get_real_time_price(self, symbol: str) -> float:
        """
        Get real-time stock price
        
        Args:
            symbol: Stock symbol
            
        Returns:
            Current stock price
        """
        try:
            ticker = yf.Ticker(symbol)
            data = ticker.history(period="1d", interval="1m")
            
            if not data.empty:
                current_price = data['Close'].iloc[-1]
                return float(current_price)
            else:
                return 0.0
                
        except Exception as e:
            logger.error(f"Error fetching real-time price for {symbol}: {str(e)}")
            return 0.0
    
    def get_market_indices(self) -> Dict[str, float]:
        """
        Get current values of major market indices
        
        Returns:
            Dictionary with index symbols and their current values
        """
        indices = {
            '^GSPC': 'S&P 500',
            '^DJI': 'Dow Jones',
            '^IXIC': 'NASDAQ',
            '^RUT': 'Russell 2000',
            '^VIX': 'VIX'
        }
        
        index_data = {}
        
        for symbol, name in indices.items():
            try:
                ticker = yf.Ticker(symbol)
                data = ticker.history(period="1d")
                
                if not data.empty:
                    current_value = data['Close'].iloc[-1]
                    previous_close = data['Open'].iloc[0] if len(data) > 0 else current_value
                    change = current_value - previous_close
                    change_percent = (change / previous_close) * 100 if previous_close != 0 else 0
                    
                    index_data[symbol] = {
                        'name': name,
                        'current_value': float(current_value),
                        'change': float(change),
                        'change_percent': float(change_percent)
                    }
                    
            except Exception as e:
                logger.error(f"Error fetching data for index {symbol}: {str(e)}")
                
        return index_data
    
    def validate_symbol(self, symbol: str) -> bool:
        """
        Validate if a stock symbol exists and has data
        
        Args:
            symbol: Stock symbol to validate
            
        Returns:
            True if symbol is valid, False otherwise
        """
        try:
            ticker = yf.Ticker(symbol)
            data = ticker.history(period="5d")
            return not data.empty
            
        except Exception as e:
            logger.error(f"Error validating symbol {symbol}: {str(e)}")
            return False
    
    def get_sector_performance(self) -> Dict[str, Dict]:
        """
        Get performance data for different sectors
        
        Returns:
            Dictionary with sector ETF performance
        """
        sector_etfs = {
            'XLK': 'Technology',
            'XLF': 'Financial',
            'XLV': 'Health Care',
            'XLI': 'Industrial',
            'XLE': 'Energy',
            'XLY': 'Consumer Discretionary',
            'XLP': 'Consumer Staples',
            'XLRE': 'Real Estate',
            'XLU': 'Utilities',
            'XLB': 'Materials'
        }
        
        sector_performance = {}
        
        for etf, sector in sector_etfs.items():
            try:
                data = self.fetch_stock_data(etf, period="1mo")
                if not data.empty:
                    current_price = data['Close'].iloc[-1]
                    start_price = data['Close'].iloc[0]
                    performance = ((current_price - start_price) / start_price) * 100
                    
                    sector_performance[sector] = {
                        'symbol': etf,
                        'performance_1m': float(performance),
                        'current_price': float(current_price)
                    }
                    
            except Exception as e:
                logger.error(f"Error fetching sector data for {etf}: {str(e)}")
                
        return sector_performance

# Example usage and testing
if __name__ == "__main__":
    collector = StockDataCollector()
    
    # Test data collection
    print("Testing Stock Data Collector...")
    
    # Fetch single stock data
    aapl_data = collector.fetch_stock_data('AAPL', period='1mo')
    print(f"AAPL data shape: {aapl_data.shape}")
    print(f"AAPL latest close: ${aapl_data['Close'].iloc[-1]:.2f}")
    
    # Get stock info
    info = collector.get_stock_info('AAPL')
    print(f"AAPL Company: {info.get('company_name', 'N/A')}")
    
    # Get market indices
    indices = collector.get_market_indices()
    for symbol, data in indices.items():
        print(f"{data['name']}: {data['current_value']:.2f} ({data['change_percent']:+.2f}%)")