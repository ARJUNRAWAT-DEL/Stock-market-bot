"""
Trading Strategies Module - Various algorithmic trading strategies
"""
import pandas as pd
import numpy as np
from abc import ABC, abstractmethod
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from datetime import datetime
import logging

from analysis.technical_indicators import TechnicalIndicators
from config import Config

logger = logging.getLogger(__name__)

@dataclass
class Trade:
    symbol: str
    action: str  # 'buy' or 'sell'
    quantity: int
    price: float
    timestamp: datetime
    strategy: str
    confidence: float

@dataclass
class Position:
    symbol: str
    quantity: int
    entry_price: float
    current_price: float
    entry_date: datetime
    strategy: str
    unrealized_pnl: float
    
class TradingStrategy(ABC):
    """Abstract base class for trading strategies"""
    
    def __init__(self, name: str):
        self.name = name
        self.config = Config()
        self.tech_indicators = TechnicalIndicators()
        
    @abstractmethod
    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        """Generate buy/sell signals for the given data"""
        pass
    
    @abstractmethod
    def should_buy(self, data: pd.DataFrame, index: int) -> Tuple[bool, float]:
        """Determine if should buy at given index"""
        pass
    
    @abstractmethod
    def should_sell(self, data: pd.DataFrame, index: int, position: Optional[Position] = None) -> Tuple[bool, float]:
        """Determine if should sell at given index"""
        pass

class MomentumStrategy(TradingStrategy):
    """Momentum-based trading strategy using RSI and MACD"""
    
    def __init__(self):
        super().__init__("Momentum Strategy")
        self.rsi_buy_threshold = 40
        self.rsi_sell_threshold = 60
        
    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        """Generate momentum-based signals"""
        # Calculate technical indicators
        df = self.tech_indicators.calculate_all_indicators(data)
        
        # Initialize signal columns
        df['signal'] = 0
        df['position'] = 0
        df['confidence'] = 0.0
        
        for i in range(1, len(df)):
            buy_signal, buy_confidence = self.should_buy(df, i)
            sell_signal, sell_confidence = self.should_sell(df, i)
            
            if buy_signal:
                df.iloc[i, df.columns.get_loc('signal')] = 1
                df.iloc[i, df.columns.get_loc('confidence')] = buy_confidence
            elif sell_signal:
                df.iloc[i, df.columns.get_loc('signal')] = -1
                df.iloc[i, df.columns.get_loc('confidence')] = sell_confidence
                
        # Generate position signals
        df['position'] = df['signal'].replace(to_replace=0, method='ffill').fillna(0)
        
        return df
    
    def should_buy(self, data: pd.DataFrame, index: int) -> Tuple[bool, float]:
        """Buy when momentum is building up"""
        if index < 1:
            return False, 0.0
            
        current = data.iloc[index]
        previous = data.iloc[index - 1]
        
        conditions = []
        confidence_factors = []
        
        # RSI momentum
        if current['RSI'] > self.rsi_buy_threshold and previous['RSI'] <= self.rsi_buy_threshold:
            conditions.append(True)
            confidence_factors.append(0.3)
        
        # MACD bullish crossover
        if (current['MACD'] > current['MACD_Signal'] and 
            previous['MACD'] <= previous['MACD_Signal']):
            conditions.append(True)
            confidence_factors.append(0.4)
        
        # Price above moving average
        if current['Close'] > current['SMA_20']:
            conditions.append(True)
            confidence_factors.append(0.2)
        
        # Volume confirmation
        recent_volume = data['Volume'].iloc[max(0, index-5):index+1].mean()
        avg_volume = data['Volume'].iloc[max(0, index-20):index+1].mean()
        if recent_volume > avg_volume * 1.1:
            conditions.append(True)
            confidence_factors.append(0.1)
        
        buy_signal = len(conditions) >= 2
        confidence = sum(confidence_factors) if buy_signal else 0.0
        
        return buy_signal, min(confidence, 1.0)
    
    def should_sell(self, data: pd.DataFrame, index: int, position: Optional[Position] = None) -> Tuple[bool, float]:
        """Sell when momentum is fading"""
        if index < 1:
            return False, 0.0
            
        current = data.iloc[index]
        previous = data.iloc[index - 1]
        
        conditions = []
        confidence_factors = []
        
        # RSI overbought
        if current['RSI'] > 70:
            conditions.append(True)
            confidence_factors.append(0.3)
        
        # MACD bearish crossover
        if (current['MACD'] < current['MACD_Signal'] and 
            previous['MACD'] >= previous['MACD_Signal']):
            conditions.append(True)
            confidence_factors.append(0.4)
        
        # Price below moving average
        if current['Close'] < current['SMA_20']:
            conditions.append(True)
            confidence_factors.append(0.2)
        
        # Stop loss if position provided
        if position and current['Close'] < position.entry_price * 0.95:
            conditions.append(True)
            confidence_factors.append(0.5)
        
        sell_signal = len(conditions) >= 2
        confidence = sum(confidence_factors) if sell_signal else 0.0
        
        return sell_signal, min(confidence, 1.0)

class MeanReversionStrategy(TradingStrategy):
    """Mean reversion strategy using Bollinger Bands and RSI"""
    
    def __init__(self):
        super().__init__("Mean Reversion Strategy")
        
    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        """Generate mean reversion signals"""
        df = self.tech_indicators.calculate_all_indicators(data)
        
        df['signal'] = 0
        df['position'] = 0
        df['confidence'] = 0.0
        
        for i in range(1, len(df)):
            buy_signal, buy_confidence = self.should_buy(df, i)
            sell_signal, sell_confidence = self.should_sell(df, i)
            
            if buy_signal:
                df.iloc[i, df.columns.get_loc('signal')] = 1
                df.iloc[i, df.columns.get_loc('confidence')] = buy_confidence
            elif sell_signal:
                df.iloc[i, df.columns.get_loc('signal')] = -1
                df.iloc[i, df.columns.get_loc('confidence')] = sell_confidence
                
        df['position'] = df['signal'].replace(to_replace=0, method='ffill').fillna(0)
        
        return df
    
    def should_buy(self, data: pd.DataFrame, index: int) -> Tuple[bool, float]:
        """Buy when price is oversold (near lower Bollinger Band)"""
        if index < 1:
            return False, 0.0
            
        current = data.iloc[index]
        
        conditions = []
        confidence_factors = []
        
        # Price near lower Bollinger Band
        bb_position = (current['Close'] - current['BB_Lower']) / (current['BB_Upper'] - current['BB_Lower'])
        if bb_position < 0.2:
            conditions.append(True)
            confidence_factors.append(0.4)
        
        # RSI oversold
        if current['RSI'] < 30:
            conditions.append(True)
            confidence_factors.append(0.3)
        
        # Stochastic oversold
        if current['Stoch_K'] < 20 and current['Stoch_D'] < 20:
            conditions.append(True)
            confidence_factors.append(0.2)
        
        # Williams %R oversold
        if current['Williams_R'] < -80:
            conditions.append(True)
            confidence_factors.append(0.1)
        
        buy_signal = len(conditions) >= 2
        confidence = sum(confidence_factors) if buy_signal else 0.0
        
        return buy_signal, min(confidence, 1.0)
    
    def should_sell(self, data: pd.DataFrame, index: int, position: Optional[Position] = None) -> Tuple[bool, float]:
        """Sell when price is overbought (near upper Bollinger Band)"""
        if index < 1:
            return False, 0.0
            
        current = data.iloc[index]
        
        conditions = []
        confidence_factors = []
        
        # Price near upper Bollinger Band
        bb_position = (current['Close'] - current['BB_Lower']) / (current['BB_Upper'] - current['BB_Lower'])
        if bb_position > 0.8:
            conditions.append(True)
            confidence_factors.append(0.4)
        
        # RSI overbought
        if current['RSI'] > 70:
            conditions.append(True)
            confidence_factors.append(0.3)
        
        # Stochastic overbought
        if current['Stoch_K'] > 80 and current['Stoch_D'] > 80:
            conditions.append(True)
            confidence_factors.append(0.2)
        
        # Price reached middle of Bollinger Bands (mean reversion target)
        if abs(current['Close'] - current['BB_Middle']) / current['BB_Middle'] < 0.005:
            conditions.append(True)
            confidence_factors.append(0.2)
        
        sell_signal = len(conditions) >= 2
        confidence = sum(confidence_factors) if sell_signal else 0.0
        
        return sell_signal, min(confidence, 1.0)

class TrendFollowingStrategy(TradingStrategy):
    """Trend following strategy using moving averages"""
    
    def __init__(self):
        super().__init__("Trend Following Strategy")
        
    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        """Generate trend following signals"""
        df = self.tech_indicators.calculate_all_indicators(data)
        
        df['signal'] = 0
        df['position'] = 0
        df['confidence'] = 0.0
        
        for i in range(1, len(df)):
            buy_signal, buy_confidence = self.should_buy(df, i)
            sell_signal, sell_confidence = self.should_sell(df, i)
            
            if buy_signal:
                df.iloc[i, df.columns.get_loc('signal')] = 1
                df.iloc[i, df.columns.get_loc('confidence')] = buy_confidence
            elif sell_signal:
                df.iloc[i, df.columns.get_loc('signal')] = -1
                df.iloc[i, df.columns.get_loc('confidence')] = sell_confidence
                
        df['position'] = df['signal'].replace(to_replace=0, method='ffill').fillna(0)
        
        return df
    
    def should_buy(self, data: pd.DataFrame, index: int) -> Tuple[bool, float]:
        """Buy when trend is clearly upward"""
        if index < 1:
            return False, 0.0
            
        current = data.iloc[index]
        previous = data.iloc[index - 1]
        
        conditions = []
        confidence_factors = []
        
        # Golden cross (short MA crosses above long MA)
        if (current['SMA_20'] > current['SMA_50'] and 
            previous['SMA_20'] <= previous['SMA_50']):
            conditions.append(True)
            confidence_factors.append(0.4)
        
        # Price above both moving averages
        if current['Close'] > current['SMA_20'] and current['Close'] > current['SMA_50']:
            conditions.append(True)
            confidence_factors.append(0.3)
        
        # Moving averages trending up
        if (current['SMA_20'] > previous['SMA_20'] and 
            current['SMA_50'] > previous['SMA_50']):
            conditions.append(True)
            confidence_factors.append(0.2)
        
        # MACD supporting the trend
        if current['MACD'] > current['MACD_Signal'] and current['MACD'] > 0:
            conditions.append(True)
            confidence_factors.append(0.1)
        
        buy_signal = len(conditions) >= 2
        confidence = sum(confidence_factors) if buy_signal else 0.0
        
        return buy_signal, min(confidence, 1.0)
    
    def should_sell(self, data: pd.DataFrame, index: int, position: Optional[Position] = None) -> Tuple[bool, float]:
        """Sell when trend is reversing"""
        if index < 1:
            return False, 0.0
            
        current = data.iloc[index]
        previous = data.iloc[index - 1]
        
        conditions = []
        confidence_factors = []
        
        # Death cross (short MA crosses below long MA)
        if (current['SMA_20'] < current['SMA_50'] and 
            previous['SMA_20'] >= previous['SMA_50']):
            conditions.append(True)
            confidence_factors.append(0.4)
        
        # Price below moving averages
        if current['Close'] < current['SMA_20']:
            conditions.append(True)
            confidence_factors.append(0.3)
        
        # Moving averages trending down
        if (current['SMA_20'] < previous['SMA_20'] and 
            current['SMA_50'] < previous['SMA_50']):
            conditions.append(True)
            confidence_factors.append(0.2)
        
        # Stop loss
        if position and current['Close'] < position.entry_price * 0.95:
            conditions.append(True)
            confidence_factors.append(0.5)
        
        sell_signal = len(conditions) >= 2
        confidence = sum(confidence_factors) if sell_signal else 0.0
        
        return sell_signal, min(confidence, 1.0)

class BreakoutStrategy(TradingStrategy):
    """Breakout strategy based on support/resistance levels"""
    
    def __init__(self):
        super().__init__("Breakout Strategy")
        
    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        """Generate breakout signals"""
        df = self.tech_indicators.calculate_all_indicators(data)
        
        # Calculate support and resistance levels
        df = self._calculate_support_resistance(df)
        
        df['signal'] = 0
        df['position'] = 0
        df['confidence'] = 0.0
        
        for i in range(20, len(df)):  # Need enough data for support/resistance
            buy_signal, buy_confidence = self.should_buy(df, i)
            sell_signal, sell_confidence = self.should_sell(df, i)
            
            if buy_signal:
                df.iloc[i, df.columns.get_loc('signal')] = 1
                df.iloc[i, df.columns.get_loc('confidence')] = buy_confidence
            elif sell_signal:
                df.iloc[i, df.columns.get_loc('signal')] = -1
                df.iloc[i, df.columns.get_loc('confidence')] = sell_confidence
                
        df['position'] = df['signal'].replace(to_replace=0, method='ffill').fillna(0)
        
        return df
    
    def _calculate_support_resistance(self, df: pd.DataFrame, window: int = 20) -> pd.DataFrame:
        """Calculate dynamic support and resistance levels"""
        df['resistance'] = df['High'].rolling(window=window).max()
        df['support'] = df['Low'].rolling(window=window).min()
        return df
    
    def should_buy(self, data: pd.DataFrame, index: int) -> Tuple[bool, float]:
        """Buy on resistance breakout"""
        if index < 20:
            return False, 0.0
            
        current = data.iloc[index]
        previous = data.iloc[index - 1]
        
        conditions = []
        confidence_factors = []
        
        # Resistance breakout
        if current['Close'] > current['resistance'] and previous['Close'] <= previous['resistance']:
            conditions.append(True)
            confidence_factors.append(0.5)
        
        # Volume confirmation
        recent_volume = data['Volume'].iloc[max(0, index-5):index+1].mean()
        avg_volume = data['Volume'].iloc[max(0, index-20):index+1].mean()
        if recent_volume > avg_volume * 1.5:
            conditions.append(True)
            confidence_factors.append(0.3)
        
        # RSI not overbought
        if current['RSI'] < 70:
            conditions.append(True)
            confidence_factors.append(0.2)
        
        buy_signal = len(conditions) >= 2
        confidence = sum(confidence_factors) if buy_signal else 0.0
        
        return buy_signal, min(confidence, 1.0)
    
    def should_sell(self, data: pd.DataFrame, index: int, position: Optional[Position] = None) -> Tuple[bool, float]:
        """Sell on support breakdown or profit target"""
        if index < 20:
            return False, 0.0
            
        current = data.iloc[index]
        previous = data.iloc[index - 1]
        
        conditions = []
        confidence_factors = []
        
        # Support breakdown
        if current['Close'] < current['support'] and previous['Close'] >= previous['support']:
            conditions.append(True)
            confidence_factors.append(0.5)
        
        # Stop loss
        if position and current['Close'] < position.entry_price * 0.93:
            conditions.append(True)
            confidence_factors.append(0.6)
        
        # Profit target (resistance becomes support)
        if position and current['Close'] > position.entry_price * 1.1:
            conditions.append(True)
            confidence_factors.append(0.3)
        
        sell_signal = len(conditions) >= 1
        confidence = sum(confidence_factors) if sell_signal else 0.0
        
        return sell_signal, min(confidence, 1.0)

class StrategyManager:
    """Manages multiple trading strategies"""
    
    def __init__(self):
        self.strategies = {
            'momentum': MomentumStrategy(),
            'mean_reversion': MeanReversionStrategy(),
            'trend_following': TrendFollowingStrategy(),
            'breakout': BreakoutStrategy()
        }
        
    def run_strategy(self, strategy_name: str, data: pd.DataFrame) -> pd.DataFrame:
        """Run a specific strategy on data"""
        if strategy_name not in self.strategies:
            raise ValueError(f"Strategy {strategy_name} not found")
            
        strategy = self.strategies[strategy_name]
        return strategy.generate_signals(data)
    
    def run_all_strategies(self, data: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """Run all strategies on data"""
        results = {}
        
        for name, strategy in self.strategies.items():
            try:
                results[name] = strategy.generate_signals(data)
                logger.info(f"Successfully ran {name} strategy")
            except Exception as e:
                logger.error(f"Error running {name} strategy: {str(e)}")
                
        return results
    
    def get_consensus_signals(self, data: pd.DataFrame, min_agreement: int = 2) -> pd.DataFrame:
        """Get consensus signals from multiple strategies"""
        all_results = self.run_all_strategies(data)
        
        if not all_results:
            return pd.DataFrame()
        
        # Initialize consensus DataFrame
        consensus_df = data.copy()
        consensus_df['buy_votes'] = 0
        consensus_df['sell_votes'] = 0
        consensus_df['consensus_signal'] = 0
        consensus_df['consensus_confidence'] = 0.0
        
        # Count votes from each strategy
        for strategy_name, result_df in all_results.items():
            for i in range(len(consensus_df)):
                if i < len(result_df):
                    signal = result_df.iloc[i]['signal']
                    confidence = result_df.iloc[i]['confidence']
                    
                    if signal == 1:  # Buy signal
                        consensus_df.iloc[i, consensus_df.columns.get_loc('buy_votes')] += confidence
                    elif signal == -1:  # Sell signal
                        consensus_df.iloc[i, consensus_df.columns.get_loc('sell_votes')] += confidence
        
        # Generate consensus signals
        for i in range(len(consensus_df)):
            buy_votes = consensus_df.iloc[i]['buy_votes']
            sell_votes = consensus_df.iloc[i]['sell_votes']
            
            if buy_votes >= min_agreement and buy_votes > sell_votes:
                consensus_df.iloc[i, consensus_df.columns.get_loc('consensus_signal')] = 1
                consensus_df.iloc[i, consensus_df.columns.get_loc('consensus_confidence')] = min(buy_votes / len(self.strategies), 1.0)
            elif sell_votes >= min_agreement and sell_votes > buy_votes:
                consensus_df.iloc[i, consensus_df.columns.get_loc('consensus_signal')] = -1
                consensus_df.iloc[i, consensus_df.columns.get_loc('consensus_confidence')] = min(sell_votes / len(self.strategies), 1.0)
        
        return consensus_df

# Example usage
if __name__ == "__main__":
    print("Testing Trading Strategies...")
    
    # Create sample data for testing
    dates = pd.date_range('2023-01-01', '2023-12-31', freq='D')
    np.random.seed(42)
    
    # Generate sample OHLCV data
    close_prices = 100 + np.cumsum(np.random.randn(len(dates)) * 0.5)
    high_prices = close_prices + np.random.rand(len(dates)) * 2
    low_prices = close_prices - np.random.rand(len(dates)) * 2
    open_prices = close_prices + np.random.randn(len(dates)) * 0.5
    volume = np.random.randint(1000000, 10000000, len(dates))
    
    sample_data = pd.DataFrame({
        'Date': dates,
        'Open': open_prices,
        'High': high_prices,
        'Low': low_prices,
        'Close': close_prices,
        'Volume': volume
    }).set_index('Date')
    
    # Test strategy manager
    strategy_manager = StrategyManager()
    
    # Test individual strategies
    momentum_signals = strategy_manager.run_strategy('momentum', sample_data)
    print(f"Momentum strategy signals: {momentum_signals['signal'].sum()}")
    
    # Test consensus signals
    consensus_signals = strategy_manager.get_consensus_signals(sample_data)
    print(f"Consensus buy signals: {(consensus_signals['consensus_signal'] == 1).sum()}")
    print(f"Consensus sell signals: {(consensus_signals['consensus_signal'] == -1).sum()}")
    
    print("Trading strategies module loaded successfully!")