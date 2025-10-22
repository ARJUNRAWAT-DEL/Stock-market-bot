"""
Technical indicators module for stock market analysis
"""
import pandas as pd
import numpy as np
import ta
from typing import Dict, Tuple, Optional
import logging
from config import Config

logger = logging.getLogger(__name__)

class TechnicalIndicators:
    """Class for calculating various technical indicators"""
    
    def __init__(self):
        self.config = Config()
    
    def calculate_sma(self, data: pd.Series, window: int) -> pd.Series:
        """Calculate Simple Moving Average"""
        return data.rolling(window=window).mean()
    
    def calculate_ema(self, data: pd.Series, window: int) -> pd.Series:
        """Calculate Exponential Moving Average"""
        return data.ewm(span=window).mean()
    
    def calculate_rsi(self, data: pd.Series, window: int = 14) -> pd.Series:
        """
        Calculate Relative Strength Index (RSI)
        
        Args:
            data: Price series (usually closing price)
            window: Period for RSI calculation (default: 14)
            
        Returns:
            RSI values as pandas Series
        """
        delta = data.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
        
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def calculate_macd(self, data: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> Dict[str, pd.Series]:
        """
        Calculate MACD (Moving Average Convergence Divergence)
        
        Args:
            data: Price series
            fast: Fast EMA period
            slow: Slow EMA period
            signal: Signal line EMA period
            
        Returns:
            Dictionary with MACD line, signal line, and histogram
        """
        ema_fast = self.calculate_ema(data, fast)
        ema_slow = self.calculate_ema(data, slow)
        
        macd_line = ema_fast - ema_slow
        signal_line = self.calculate_ema(macd_line, signal)
        histogram = macd_line - signal_line
        
        return {
            'macd': macd_line,
            'signal': signal_line,
            'histogram': histogram
        }
    
    def calculate_bollinger_bands(self, data: pd.Series, window: int = 20, std_dev: int = 2) -> Dict[str, pd.Series]:
        """
        Calculate Bollinger Bands
        
        Args:
            data: Price series
            window: Period for moving average
            std_dev: Number of standard deviations
            
        Returns:
            Dictionary with upper band, middle band (SMA), and lower band
        """
        sma = self.calculate_sma(data, window)
        std = data.rolling(window=window).std()
        
        upper_band = sma + (std * std_dev)
        lower_band = sma - (std * std_dev)
        
        return {
            'upper': upper_band,
            'middle': sma,
            'lower': lower_band
        }
    
    def calculate_stochastic(self, high: pd.Series, low: pd.Series, close: pd.Series, 
                           k_window: int = 14, d_window: int = 3) -> Dict[str, pd.Series]:
        """
        Calculate Stochastic Oscillator
        
        Args:
            high: High prices
            low: Low prices
            close: Close prices
            k_window: %K period
            d_window: %D period
            
        Returns:
            Dictionary with %K and %D values
        """
        lowest_low = low.rolling(window=k_window).min()
        highest_high = high.rolling(window=k_window).max()
        
        k_percent = 100 * ((close - lowest_low) / (highest_high - lowest_low))
        d_percent = k_percent.rolling(window=d_window).mean()
        
        return {
            'k_percent': k_percent,
            'd_percent': d_percent
        }
    
    def calculate_williams_r(self, high: pd.Series, low: pd.Series, close: pd.Series, window: int = 14) -> pd.Series:
        """Calculate Williams %R"""
        highest_high = high.rolling(window=window).max()
        lowest_low = low.rolling(window=window).min()
        
        williams_r = -100 * ((highest_high - close) / (highest_high - lowest_low))
        return williams_r
    
    def calculate_atr(self, high: pd.Series, low: pd.Series, close: pd.Series, window: int = 14) -> pd.Series:
        """
        Calculate Average True Range (ATR)
        
        Args:
            high: High prices
            low: Low prices
            close: Close prices
            window: Period for ATR calculation
            
        Returns:
            ATR values
        """
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())
        
        true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = true_range.rolling(window=window).mean()
        
        return atr
    
    def calculate_commodity_channel_index(self, high: pd.Series, low: pd.Series, 
                                        close: pd.Series, window: int = 20) -> pd.Series:
        """Calculate Commodity Channel Index (CCI)"""
        typical_price = (high + low + close) / 3
        sma_tp = typical_price.rolling(window=window).mean()
        mean_deviation = typical_price.rolling(window=window).apply(
            lambda x: np.mean(np.abs(x - np.mean(x)))
        )
        
        cci = (typical_price - sma_tp) / (0.015 * mean_deviation)
        return cci
    
    def calculate_on_balance_volume(self, close: pd.Series, volume: pd.Series) -> pd.Series:
        """Calculate On-Balance Volume (OBV)"""
        obv = volume.copy()
        obv[close < close.shift()] *= -1
        obv = obv.cumsum()
        return obv
    
    def calculate_money_flow_index(self, high: pd.Series, low: pd.Series, 
                                 close: pd.Series, volume: pd.Series, window: int = 14) -> pd.Series:
        """Calculate Money Flow Index (MFI)"""
        typical_price = (high + low + close) / 3
        money_flow = typical_price * volume
        
        positive_flow = money_flow.where(typical_price > typical_price.shift(), 0)
        negative_flow = money_flow.where(typical_price < typical_price.shift(), 0)
        
        positive_mf = positive_flow.rolling(window=window).sum()
        negative_mf = negative_flow.rolling(window=window).sum()
        
        mfi = 100 - (100 / (1 + (positive_mf / negative_mf)))
        return mfi
    
    def calculate_volume_weighted_average_price(self, high: pd.Series, low: pd.Series, 
                                              close: pd.Series, volume: pd.Series) -> pd.Series:
        """Calculate Volume Weighted Average Price (VWAP)"""
        typical_price = (high + low + close) / 3
        vwap = (typical_price * volume).cumsum() / volume.cumsum()
        return vwap
    
    def calculate_all_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate all technical indicators for a given DataFrame
        
        Args:
            df: DataFrame with OHLCV data
            
        Returns:
            DataFrame with all technical indicators added
        """
        result_df = df.copy()
        
        try:
            # Price-based indicators
            result_df['SMA_20'] = self.calculate_sma(df['Close'], 20)
            result_df['SMA_50'] = self.calculate_sma(df['Close'], 50)
            result_df['EMA_12'] = self.calculate_ema(df['Close'], 12)
            result_df['EMA_26'] = self.calculate_ema(df['Close'], 26)
            
            # RSI
            result_df['RSI'] = self.calculate_rsi(df['Close'])
            
            # MACD
            macd_data = self.calculate_macd(df['Close'])
            result_df['MACD'] = macd_data['macd']
            result_df['MACD_Signal'] = macd_data['signal']
            result_df['MACD_Histogram'] = macd_data['histogram']
            
            # Bollinger Bands
            bb_data = self.calculate_bollinger_bands(df['Close'])
            result_df['BB_Upper'] = bb_data['upper']
            result_df['BB_Middle'] = bb_data['middle']
            result_df['BB_Lower'] = bb_data['lower']
            
            # Stochastic
            stoch_data = self.calculate_stochastic(df['High'], df['Low'], df['Close'])
            result_df['Stoch_K'] = stoch_data['k_percent']
            result_df['Stoch_D'] = stoch_data['d_percent']
            
            # Williams %R
            result_df['Williams_R'] = self.calculate_williams_r(df['High'], df['Low'], df['Close'])
            
            # ATR
            result_df['ATR'] = self.calculate_atr(df['High'], df['Low'], df['Close'])
            
            # CCI
            result_df['CCI'] = self.calculate_commodity_channel_index(df['High'], df['Low'], df['Close'])
            
            # Volume-based indicators
            if 'Volume' in df.columns:
                result_df['OBV'] = self.calculate_on_balance_volume(df['Close'], df['Volume'])
                result_df['MFI'] = self.calculate_money_flow_index(
                    df['High'], df['Low'], df['Close'], df['Volume']
                )
                result_df['VWAP'] = self.calculate_volume_weighted_average_price(
                    df['High'], df['Low'], df['Close'], df['Volume']
                )
            
            logger.info(f"Successfully calculated all technical indicators")
            
        except Exception as e:
            logger.error(f"Error calculating technical indicators: {str(e)}")
            
        return result_df
    
    def get_trading_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Generate trading signals based on technical indicators
        
        Args:
            df: DataFrame with technical indicators
            
        Returns:
            DataFrame with trading signals
        """
        signals_df = df.copy()
        
        try:
            # RSI signals
            signals_df['RSI_Oversold'] = (df['RSI'] < self.config.RSI_OVERSOLD).astype(int)
            signals_df['RSI_Overbought'] = (df['RSI'] > self.config.RSI_OVERBOUGHT).astype(int)
            
            # MACD signals
            signals_df['MACD_Bull'] = ((df['MACD'] > df['MACD_Signal']) & 
                                     (df['MACD'].shift() <= df['MACD_Signal'].shift())).astype(int)
            signals_df['MACD_Bear'] = ((df['MACD'] < df['MACD_Signal']) & 
                                     (df['MACD'].shift() >= df['MACD_Signal'].shift())).astype(int)
            
            # Moving Average signals
            signals_df['MA_Bull'] = (df['Close'] > df['SMA_50']).astype(int)
            signals_df['MA_Bear'] = (df['Close'] < df['SMA_50']).astype(int)
            
            # Bollinger Bands signals
            signals_df['BB_Oversold'] = (df['Close'] < df['BB_Lower']).astype(int)
            signals_df['BB_Overbought'] = (df['Close'] > df['BB_Upper']).astype(int)
            
            # Stochastic signals
            signals_df['Stoch_Oversold'] = ((df['Stoch_K'] < 20) & (df['Stoch_D'] < 20)).astype(int)
            signals_df['Stoch_Overbought'] = ((df['Stoch_K'] > 80) & (df['Stoch_D'] > 80)).astype(int)
            
            # Composite signals
            buy_signals = (
                signals_df['RSI_Oversold'] + 
                signals_df['MACD_Bull'] + 
                signals_df['BB_Oversold'] + 
                signals_df['Stoch_Oversold']
            )
            
            sell_signals = (
                signals_df['RSI_Overbought'] + 
                signals_df['MACD_Bear'] + 
                signals_df['BB_Overbought'] + 
                signals_df['Stoch_Overbought']
            )
            
            signals_df['Buy_Signal_Strength'] = buy_signals
            signals_df['Sell_Signal_Strength'] = sell_signals
            
            # Final signals (require at least 2 indicators to agree)
            signals_df['Strong_Buy'] = (buy_signals >= 2).astype(int)
            signals_df['Strong_Sell'] = (sell_signals >= 2).astype(int)
            
            logger.info("Successfully generated trading signals")
            
        except Exception as e:
            logger.error(f"Error generating trading signals: {str(e)}")
            
        return signals_df

# Example usage
if __name__ == "__main__":
    # This would typically be run with real stock data
    print("Technical Indicators module loaded successfully")
    
    # Create sample data for testing
    dates = pd.date_range('2023-01-01', '2023-12-31', freq='D')
    np.random.seed(42)
    
    # Generate sample OHLCV data
    close_prices = 100 + np.cumsum(np.random.randn(len(dates)) * 0.5)
    high_prices = close_prices + np.random.rand(len(dates)) * 2
    low_prices = close_prices - np.random.rand(len(dates)) * 2
    open_prices = close_prices + np.random.randn(len(dates)) * 0.5
    volume = np.random.randint(1000000, 10000000, len(dates))
    
    sample_df = pd.DataFrame({
        'Date': dates,
        'Open': open_prices,
        'High': high_prices,
        'Low': low_prices,
        'Close': close_prices,
        'Volume': volume
    }).set_index('Date')
    
    # Test technical indicators
    ti = TechnicalIndicators()
    indicators_df = ti.calculate_all_indicators(sample_df)
    signals_df = ti.get_trading_signals(indicators_df)
    
    print(f"Sample data shape: {sample_df.shape}")
    print(f"Indicators data shape: {indicators_df.shape}")
    print(f"Signals data shape: {signals_df.shape}")
    print(f"Latest RSI: {indicators_df['RSI'].iloc[-1]:.2f}")
    print(f"Latest MACD: {indicators_df['MACD'].iloc[-1]:.4f}")
    print(f"Strong buy signals: {signals_df['Strong_Buy'].sum()}")
    print(f"Strong sell signals: {signals_df['Strong_Sell'].sum()}")