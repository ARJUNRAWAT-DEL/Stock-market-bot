"""
Market Analysis Engine - Core logic for analyzing stocks and generating trading recommendations
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum

from data.data_collector import StockDataCollector
from analysis.technical_indicators import TechnicalIndicators
from config import Config

logger = logging.getLogger(__name__)

class SignalType(Enum):
    STRONG_BUY = "STRONG_BUY"
    BUY = "BUY"
    HOLD = "HOLD"
    SELL = "SELL"
    STRONG_SELL = "STRONG_SELL"

@dataclass
class TradingRecommendation:
    symbol: str
    signal: SignalType
    confidence: float
    current_price: float
    target_price: float
    stop_loss: float
    reasoning: str
    risk_reward_ratio: float
    timestamp: datetime

@dataclass
class MarketAnalysis:
    symbol: str
    current_price: float
    technical_score: float
    trend_direction: str
    support_level: float
    resistance_level: float
    volatility: float
    volume_trend: str
    recommendation: TradingRecommendation
    key_indicators: Dict[str, float]

class MarketAnalysisEngine:
    """Core engine for market analysis and signal generation"""
    
    def __init__(self):
        self.config = Config()
        self.data_collector = StockDataCollector()
        self.tech_indicators = TechnicalIndicators()
        
    def analyze_stock(self, symbol: str, period: str = "6mo") -> Optional[MarketAnalysis]:
        """
        Perform comprehensive analysis of a stock
        
        Args:
            symbol: Stock symbol to analyze
            period: Period for historical data
            
        Returns:
            MarketAnalysis object with complete analysis
        """
        try:
            # Fetch historical data
            data = self.data_collector.fetch_stock_data(symbol, period=period)
            if data.empty:
                logger.error(f"No data available for {symbol}")
                return None
            
            # Calculate technical indicators
            indicators_df = self.tech_indicators.calculate_all_indicators(data)
            signals_df = self.tech_indicators.get_trading_signals(indicators_df)
            
            # Get current price and basic info
            current_price = float(indicators_df['Close'].iloc[-1])
            
            # Calculate technical analysis components
            technical_score = self._calculate_technical_score(indicators_df, signals_df)
            trend_direction = self._determine_trend_direction(indicators_df)
            support_resistance = self._calculate_support_resistance(indicators_df)
            volatility = self._calculate_volatility(indicators_df)
            volume_trend = self._analyze_volume_trend(indicators_df)
            
            # Generate trading recommendation
            recommendation = self._generate_recommendation(
                symbol, indicators_df, signals_df, technical_score, current_price
            )
            
            # Extract key indicators
            key_indicators = self._extract_key_indicators(indicators_df)
            
            # Create market analysis object
            analysis = MarketAnalysis(
                symbol=symbol,
                current_price=current_price,
                technical_score=technical_score,
                trend_direction=trend_direction,
                support_level=support_resistance['support'],
                resistance_level=support_resistance['resistance'],
                volatility=volatility,
                volume_trend=volume_trend,
                recommendation=recommendation,
                key_indicators=key_indicators
            )
            
            logger.info(f"Successfully analyzed {symbol}")
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing {symbol}: {str(e)}")
            return None
    
    def _calculate_technical_score(self, df: pd.DataFrame, signals_df: pd.DataFrame) -> float:
        """Calculate overall technical score (0-100)"""
        try:
            latest = df.iloc[-1]
            latest_signals = signals_df.iloc[-1]
            
            score = 50  # Start with neutral score
            
            # RSI scoring
            rsi = latest['RSI']
            if rsi < 30:
                score += 15  # Oversold - bullish
            elif rsi > 70:
                score -= 15  # Overbought - bearish
            elif 40 <= rsi <= 60:
                score += 5   # Neutral zone - slightly positive
            
            # MACD scoring
            if latest['MACD'] > latest['MACD_Signal']:
                score += 10
            else:
                score -= 10
            
            # Moving average scoring
            if latest['Close'] > latest['SMA_20']:
                score += 8
            if latest['Close'] > latest['SMA_50']:
                score += 12
            else:
                score -= 12
            
            # Bollinger Bands scoring
            bb_position = (latest['Close'] - latest['BB_Lower']) / (latest['BB_Upper'] - latest['BB_Lower'])
            if bb_position < 0.2:
                score += 10  # Near lower band - oversold
            elif bb_position > 0.8:
                score -= 10  # Near upper band - overbought
            
            # Volume confirmation
            recent_volume = df['Volume'].tail(5).mean()
            avg_volume = df['Volume'].mean()
            if recent_volume > avg_volume * 1.2:
                score += 5  # High volume confirms trend
            
            # Ensure score is within bounds
            score = max(0, min(100, score))
            
            return score
            
        except Exception as e:
            logger.error(f"Error calculating technical score: {str(e)}")
            return 50
    
    def _determine_trend_direction(self, df: pd.DataFrame) -> str:
        """Determine overall trend direction"""
        try:
            latest = df.iloc[-1]
            
            # Short-term trend (20-day SMA)
            short_trend = "up" if latest['Close'] > latest['SMA_20'] else "down"
            
            # Long-term trend (50-day SMA)
            long_trend = "up" if latest['Close'] > latest['SMA_50'] else "down"
            
            # Price momentum (5-day change)
            price_change = (latest['Close'] - df['Close'].iloc[-6]) / df['Close'].iloc[-6]
            momentum = "up" if price_change > 0.02 else "down" if price_change < -0.02 else "sideways"
            
            # Combine trends
            if short_trend == "up" and long_trend == "up" and momentum == "up":
                return "strong_uptrend"
            elif short_trend == "up" and long_trend == "up":
                return "uptrend"
            elif short_trend == "down" and long_trend == "down" and momentum == "down":
                return "strong_downtrend"
            elif short_trend == "down" and long_trend == "down":
                return "downtrend"
            else:
                return "sideways"
                
        except Exception as e:
            logger.error(f"Error determining trend direction: {str(e)}")
            return "unknown"
    
    def _calculate_support_resistance(self, df: pd.DataFrame) -> Dict[str, float]:
        """Calculate support and resistance levels"""
        try:
            # Use recent data for calculation
            recent_data = df.tail(50)
            
            # Simple support/resistance based on recent highs/lows
            resistance = recent_data['High'].rolling(window=10).max().max()
            support = recent_data['Low'].rolling(window=10).min().min()
            
            # Adjust for current price context
            current_price = df['Close'].iloc[-1]
            
            # Find more relevant levels
            highs = recent_data['High'].nlargest(5).mean()
            lows = recent_data['Low'].nsmallest(5).mean()
            
            return {
                'resistance': max(resistance, highs),
                'support': min(support, lows)
            }
            
        except Exception as e:
            logger.error(f"Error calculating support/resistance: {str(e)}")
            current_price = df['Close'].iloc[-1]
            return {
                'resistance': current_price * 1.05,
                'support': current_price * 0.95
            }
    
    def _calculate_volatility(self, df: pd.DataFrame) -> float:
        """Calculate current volatility level"""
        try:
            # Use ATR-based volatility
            latest_atr = df['ATR'].iloc[-1]
            current_price = df['Close'].iloc[-1]
            
            # Normalize ATR to percentage
            volatility_pct = (latest_atr / current_price) * 100
            
            return float(volatility_pct)
            
        except Exception as e:
            logger.error(f"Error calculating volatility: {str(e)}")
            return 2.0  # Default volatility
    
    def _analyze_volume_trend(self, df: pd.DataFrame) -> str:
        """Analyze volume trend"""
        try:
            recent_volume = df['Volume'].tail(10).mean()
            avg_volume = df['Volume'].mean()
            
            if recent_volume > avg_volume * 1.3:
                return "increasing"
            elif recent_volume < avg_volume * 0.7:
                return "decreasing"
            else:
                return "stable"
                
        except Exception as e:
            logger.error(f"Error analyzing volume trend: {str(e)}")
            return "unknown"
    
    def _generate_recommendation(self, symbol: str, df: pd.DataFrame, signals_df: pd.DataFrame, 
                               technical_score: float, current_price: float) -> TradingRecommendation:
        """Generate trading recommendation based on analysis"""
        try:
            latest = df.iloc[-1]
            
            # Determine signal based on technical score
            if technical_score >= 75:
                signal = SignalType.STRONG_BUY
                confidence = min(0.95, technical_score / 100)
            elif technical_score >= 60:
                signal = SignalType.BUY
                confidence = technical_score / 100
            elif technical_score <= 25:
                signal = SignalType.STRONG_SELL
                confidence = min(0.95, (100 - technical_score) / 100)
            elif technical_score <= 40:
                signal = SignalType.SELL
                confidence = (100 - technical_score) / 100
            else:
                signal = SignalType.HOLD
                confidence = 0.5
            
            # Calculate target price and stop loss
            atr = latest['ATR']
            
            if signal in [SignalType.STRONG_BUY, SignalType.BUY]:
                target_price = current_price + (atr * 2)
                stop_loss = current_price - (atr * 1)
            elif signal in [SignalType.STRONG_SELL, SignalType.SELL]:
                target_price = current_price - (atr * 2)
                stop_loss = current_price + (atr * 1)
            else:
                target_price = current_price
                stop_loss = current_price - (atr * 0.5)
            
            # Calculate risk-reward ratio
            if signal in [SignalType.STRONG_BUY, SignalType.BUY]:
                risk = abs(current_price - stop_loss)
                reward = abs(target_price - current_price)
            else:
                risk = abs(stop_loss - current_price)
                reward = abs(current_price - target_price)
            
            risk_reward_ratio = reward / risk if risk > 0 else 0
            
            # Generate reasoning
            reasoning = self._generate_reasoning(df, signals_df, technical_score, signal)
            
            return TradingRecommendation(
                symbol=symbol,
                signal=signal,
                confidence=confidence,
                current_price=current_price,
                target_price=target_price,
                stop_loss=stop_loss,
                reasoning=reasoning,
                risk_reward_ratio=risk_reward_ratio,
                timestamp=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"Error generating recommendation: {str(e)}")
            return TradingRecommendation(
                symbol=symbol,
                signal=SignalType.HOLD,
                confidence=0.5,
                current_price=current_price,
                target_price=current_price,
                stop_loss=current_price * 0.95,
                reasoning="Error in analysis",
                risk_reward_ratio=1.0,
                timestamp=datetime.now()
            )
    
    def _generate_reasoning(self, df: pd.DataFrame, signals_df: pd.DataFrame, 
                          technical_score: float, signal: SignalType) -> str:
        """Generate human-readable reasoning for the recommendation"""
        try:
            latest = df.iloc[-1]
            reasons = []
            
            # RSI analysis
            rsi = latest['RSI']
            if rsi < 30:
                reasons.append(f"RSI ({rsi:.1f}) indicates oversold conditions")
            elif rsi > 70:
                reasons.append(f"RSI ({rsi:.1f}) indicates overbought conditions")
            
            # MACD analysis
            if latest['MACD'] > latest['MACD_Signal']:
                reasons.append("MACD shows bullish momentum")
            else:
                reasons.append("MACD shows bearish momentum")
            
            # Moving average analysis
            if latest['Close'] > latest['SMA_50']:
                reasons.append("Price trading above 50-day moving average")
            else:
                reasons.append("Price trading below 50-day moving average")
            
            # Bollinger Bands analysis
            bb_position = (latest['Close'] - latest['BB_Lower']) / (latest['BB_Upper'] - latest['BB_Lower'])
            if bb_position < 0.2:
                reasons.append("Price near Bollinger Band lower band (oversold)")
            elif bb_position > 0.8:
                reasons.append("Price near Bollinger Band upper band (overbought)")
            
            # Volume analysis
            recent_volume = df['Volume'].tail(5).mean()
            avg_volume = df['Volume'].mean()
            if recent_volume > avg_volume * 1.2:
                reasons.append("Above-average trading volume supports the move")
            
            reasoning = f"Technical Score: {technical_score:.1f}/100. " + "; ".join(reasons[:3])
            return reasoning
            
        except Exception as e:
            logger.error(f"Error generating reasoning: {str(e)}")
            return f"Technical analysis suggests {signal.value} with score {technical_score:.1f}/100"
    
    def _extract_key_indicators(self, df: pd.DataFrame) -> Dict[str, float]:
        """Extract key indicator values for summary"""
        try:
            latest = df.iloc[-1]
            
            return {
                'rsi': float(latest['RSI']),
                'macd': float(latest['MACD']),
                'macd_signal': float(latest['MACD_Signal']),
                'sma_20': float(latest['SMA_20']),
                'sma_50': float(latest['SMA_50']),
                'bb_upper': float(latest['BB_Upper']),
                'bb_lower': float(latest['BB_Lower']),
                'atr': float(latest['ATR']),
                'volume_ratio': float(df['Volume'].tail(5).mean() / df['Volume'].mean())
            }
            
        except Exception as e:
            logger.error(f"Error extracting key indicators: {str(e)}")
            return {}
    
    def analyze_multiple_stocks(self, symbols: List[str], period: str = "6mo") -> Dict[str, MarketAnalysis]:
        """Analyze multiple stocks and return results"""
        results = {}
        
        for symbol in symbols:
            analysis = self.analyze_stock(symbol, period)
            if analysis:
                results[symbol] = analysis
            
        logger.info(f"Successfully analyzed {len(results)} out of {len(symbols)} stocks")
        return results
    
    def get_top_recommendations(self, symbols: List[str], top_n: int = 5) -> List[TradingRecommendation]:
        """Get top trading recommendations from a list of stocks"""
        analyses = self.analyze_multiple_stocks(symbols)
        
        # Sort by confidence and technical score
        recommendations = []
        for analysis in analyses.values():
            if analysis.recommendation.signal != SignalType.HOLD:
                recommendations.append(analysis.recommendation)
        
        # Sort by confidence score
        recommendations.sort(key=lambda x: x.confidence, reverse=True)
        
        return recommendations[:top_n]

# Example usage
if __name__ == "__main__":
    engine = MarketAnalysisEngine()
    
    # Test with a single stock
    print("Testing Market Analysis Engine...")
    
    # Analyze Apple stock
    analysis = engine.analyze_stock('AAPL')
    if analysis:
        print(f"\nAnalysis for {analysis.symbol}:")
        print(f"Current Price: ${analysis.current_price:.2f}")
        print(f"Technical Score: {analysis.technical_score:.1f}/100")
        print(f"Trend: {analysis.trend_direction}")
        print(f"Recommendation: {analysis.recommendation.signal.value}")
        print(f"Confidence: {analysis.recommendation.confidence:.2f}")
        print(f"Target Price: ${analysis.recommendation.target_price:.2f}")
        print(f"Stop Loss: ${analysis.recommendation.stop_loss:.2f}")
        print(f"Reasoning: {analysis.recommendation.reasoning}")
    
    # Get top recommendations
    watchlist = ['AAPL', 'GOOGL', 'MSFT', 'TSLA', 'NVDA']
    top_recs = engine.get_top_recommendations(watchlist, top_n=3)
    
    print(f"\nTop {len(top_recs)} Recommendations:")
    for i, rec in enumerate(top_recs, 1):
        print(f"{i}. {rec.symbol} - {rec.signal.value} (Confidence: {rec.confidence:.2f})")