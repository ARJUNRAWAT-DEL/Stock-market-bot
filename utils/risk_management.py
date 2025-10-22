"""
Risk Management System - Position sizing, stop-loss, and portfolio management
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta
import logging

from config import Config

logger = logging.getLogger(__name__)

@dataclass
class RiskMetrics:
    max_position_size: float
    stop_loss_price: float
    take_profit_price: float
    risk_amount: float
    reward_amount: float
    risk_reward_ratio: float
    position_score: float

@dataclass
class PortfolioPosition:
    symbol: str
    quantity: int
    entry_price: float
    current_price: float
    entry_date: datetime
    position_value: float
    unrealized_pnl: float
    unrealized_pnl_percent: float
    stop_loss: float
    take_profit: float
    risk_amount: float

@dataclass
class PortfolioMetrics:
    total_value: float
    total_cash: float
    total_invested: float
    unrealized_pnl: float
    unrealized_pnl_percent: float
    number_of_positions: int
    largest_position_percent: float
    risk_exposure: float
    diversification_score: float

class RiskManager:
    """Comprehensive risk management system"""
    
    def __init__(self, portfolio_size: float = None):
        self.config = Config()
        self.portfolio_size = portfolio_size or self.config.DEFAULT_PORTFOLIO_SIZE
        self.max_risk_per_trade = self.config.RISK_PERCENTAGE / 100
        self.max_portfolio_risk = 0.20  # 20% maximum portfolio risk
        self.max_position_size = 0.10   # 10% maximum single position
        self.max_sector_exposure = 0.25 # 25% maximum sector exposure
        
    def calculate_position_size(self, symbol: str, entry_price: float, 
                              stop_loss_price: float, confidence: float = 1.0) -> RiskMetrics:
        """
        Calculate optimal position size based on risk management rules
        
        Args:
            symbol: Stock symbol
            entry_price: Planned entry price
            stop_loss_price: Stop loss price
            confidence: Strategy confidence (0-1)
            
        Returns:
            RiskMetrics object with position sizing information
        """
        try:
            # Calculate risk per share
            risk_per_share = abs(entry_price - stop_loss_price)
            
            if risk_per_share == 0:
                logger.warning(f"Zero risk per share for {symbol}")
                return self._zero_risk_metrics()
            
            # Calculate maximum risk amount for this trade
            max_risk_amount = self.portfolio_size * self.max_risk_per_trade
            
            # Adjust risk based on confidence
            adjusted_risk_amount = max_risk_amount * confidence
            
            # Calculate maximum position size based on risk
            max_shares_by_risk = int(adjusted_risk_amount / risk_per_share)
            
            # Calculate maximum position size based on portfolio percentage
            max_position_value = self.portfolio_size * self.max_position_size
            max_shares_by_value = int(max_position_value / entry_price)
            
            # Take the minimum of both constraints
            max_shares = min(max_shares_by_risk, max_shares_by_value)
            
            if max_shares <= 0:
                logger.warning(f"Calculated position size is zero or negative for {symbol}")
                return self._zero_risk_metrics()
            
            # Calculate actual position metrics
            position_value = max_shares * entry_price
            risk_amount = max_shares * risk_per_share
            
            # Calculate take profit (using risk-reward ratio)
            target_reward_ratio = 2.0  # 2:1 reward to risk ratio
            take_profit_price = entry_price + (risk_per_share * target_reward_ratio)
            reward_amount = max_shares * (take_profit_price - entry_price)
            
            # Calculate position score (0-100)
            position_score = self._calculate_position_score(
                symbol, entry_price, risk_per_share, confidence
            )
            
            return RiskMetrics(
                max_position_size=max_shares,
                stop_loss_price=stop_loss_price,
                take_profit_price=take_profit_price,
                risk_amount=risk_amount,
                reward_amount=reward_amount,
                risk_reward_ratio=reward_amount / risk_amount if risk_amount > 0 else 0,
                position_score=position_score
            )
            
        except Exception as e:
            logger.error(f"Error calculating position size for {symbol}: {str(e)}")
            return self._zero_risk_metrics()
    
    def _zero_risk_metrics(self) -> RiskMetrics:
        """Return zero risk metrics for error cases"""
        return RiskMetrics(
            max_position_size=0,
            stop_loss_price=0,
            take_profit_price=0,
            risk_amount=0,
            reward_amount=0,
            risk_reward_ratio=0,
            position_score=0
        )
    
    def _calculate_position_score(self, symbol: str, entry_price: float, 
                                risk_per_share: float, confidence: float) -> float:
        """Calculate a score for the position quality (0-100)"""
        try:
            score = 50  # Base score
            
            # Confidence factor (0-30 points)
            score += confidence * 30
            
            # Risk-reward factor (0-20 points)
            risk_percent = (risk_per_share / entry_price) * 100
            if risk_percent < 2:
                score += 20
            elif risk_percent < 3:
                score += 15
            elif risk_percent < 5:
                score += 10
            else:
                score -= 10
            
            # Ensure score is within bounds
            return max(0, min(100, score))
            
        except Exception as e:
            logger.error(f"Error calculating position score: {str(e)}")
            return 50
    
    def calculate_stop_loss(self, entry_price: float, atr: float = None, 
                          method: str = "percentage") -> float:
        """
        Calculate stop loss price using different methods
        
        Args:
            entry_price: Entry price
            atr: Average True Range (optional)
            method: "percentage", "atr", or "fixed"
            
        Returns:
            Stop loss price
        """
        try:
            if method == "percentage":
                return entry_price * (1 - self.config.STOP_LOSS_PERCENTAGE / 100)
            
            elif method == "atr" and atr is not None:
                # Use 2x ATR for stop loss
                return entry_price - (atr * 2)
            
            elif method == "fixed":
                # Fixed dollar amount (e.g., $2)
                return entry_price - 2.0
            
            else:
                # Default to percentage method
                return entry_price * (1 - self.config.STOP_LOSS_PERCENTAGE / 100)
                
        except Exception as e:
            logger.error(f"Error calculating stop loss: {str(e)}")
            return entry_price * 0.95  # 5% default stop loss
    
    def calculate_take_profit(self, entry_price: float, stop_loss_price: float, 
                            risk_reward_ratio: float = 2.0) -> float:
        """Calculate take profit price based on risk-reward ratio"""
        try:
            risk_per_share = abs(entry_price - stop_loss_price)
            return entry_price + (risk_per_share * risk_reward_ratio)
            
        except Exception as e:
            logger.error(f"Error calculating take profit: {str(e)}")
            return entry_price * 1.1  # 10% default take profit

class PortfolioManager:
    """Manage portfolio positions and risk metrics"""
    
    def __init__(self, initial_cash: float = None):
        self.config = Config()
        self.risk_manager = RiskManager()
        self.positions: Dict[str, PortfolioPosition] = {}
        self.cash = initial_cash or self.config.DEFAULT_PORTFOLIO_SIZE
        self.initial_cash = self.cash
        
    def add_position(self, symbol: str, quantity: int, entry_price: float, 
                    stop_loss: float = None, take_profit: float = None) -> bool:
        """Add a new position to the portfolio"""
        try:
            if quantity <= 0:
                logger.warning(f"Invalid quantity {quantity} for {symbol}")
                return False
            
            position_value = quantity * entry_price
            
            if position_value > self.cash:
                logger.warning(f"Insufficient cash for {symbol} position")
                return False
            
            # Calculate stop loss and take profit if not provided
            if stop_loss is None:
                stop_loss = self.risk_manager.calculate_stop_loss(entry_price)
            
            if take_profit is None:
                take_profit = self.risk_manager.calculate_take_profit(entry_price, stop_loss)
            
            # Create position
            position = PortfolioPosition(
                symbol=symbol,
                quantity=quantity,
                entry_price=entry_price,
                current_price=entry_price,
                entry_date=datetime.now(),
                position_value=position_value,
                unrealized_pnl=0.0,
                unrealized_pnl_percent=0.0,
                stop_loss=stop_loss,
                take_profit=take_profit,
                risk_amount=quantity * abs(entry_price - stop_loss)
            )
            
            # Add to portfolio
            self.positions[symbol] = position
            self.cash -= position_value
            
            logger.info(f"Added position: {symbol} x{quantity} @ ${entry_price:.2f}")
            return True
            
        except Exception as e:
            logger.error(f"Error adding position {symbol}: {str(e)}")
            return False
    
    def remove_position(self, symbol: str, exit_price: float = None) -> bool:
        """Remove a position from the portfolio"""
        try:
            if symbol not in self.positions:
                logger.warning(f"Position {symbol} not found")
                return False
            
            position = self.positions[symbol]
            
            if exit_price is None:
                exit_price = position.current_price
            
            # Calculate realized PnL
            realized_pnl = position.quantity * (exit_price - position.entry_price)
            exit_value = position.quantity * exit_price
            
            # Update cash
            self.cash += exit_value
            
            # Remove position
            del self.positions[symbol]
            
            logger.info(f"Removed position: {symbol} @ ${exit_price:.2f}, PnL: ${realized_pnl:.2f}")
            return True
            
        except Exception as e:
            logger.error(f"Error removing position {symbol}: {str(e)}")
            return False
    
    def update_prices(self, price_data: Dict[str, float]) -> None:
        """Update current prices for all positions"""
        try:
            for symbol, position in self.positions.items():
                if symbol in price_data:
                    position.current_price = price_data[symbol]
                    position.position_value = position.quantity * position.current_price
                    position.unrealized_pnl = position.quantity * (position.current_price - position.entry_price)
                    position.unrealized_pnl_percent = (
                        (position.current_price - position.entry_price) / position.entry_price * 100
                    )
                    
        except Exception as e:
            logger.error(f"Error updating prices: {str(e)}")
    
    def check_stop_loss_take_profit(self) -> List[str]:
        """Check if any positions hit stop loss or take profit levels"""
        triggered_positions = []
        
        try:
            for symbol, position in self.positions.items():
                # Check stop loss
                if position.current_price <= position.stop_loss:
                    triggered_positions.append(f"{symbol} - STOP LOSS triggered at ${position.current_price:.2f}")
                
                # Check take profit
                elif position.current_price >= position.take_profit:
                    triggered_positions.append(f"{symbol} - TAKE PROFIT triggered at ${position.current_price:.2f}")
                    
        except Exception as e:
            logger.error(f"Error checking stop loss/take profit: {str(e)}")
            
        return triggered_positions
    
    def get_portfolio_metrics(self) -> PortfolioMetrics:
        """Calculate comprehensive portfolio metrics"""
        try:
            total_position_value = sum(pos.position_value for pos in self.positions.values())
            total_value = self.cash + total_position_value
            total_unrealized_pnl = sum(pos.unrealized_pnl for pos in self.positions.values())
            
            # Calculate largest position percentage
            largest_position_percent = 0
            if total_value > 0 and self.positions:
                largest_position_value = max(pos.position_value for pos in self.positions.values())
                largest_position_percent = (largest_position_value / total_value) * 100
            
            # Calculate total risk exposure
            total_risk = sum(pos.risk_amount for pos in self.positions.values())
            risk_exposure = (total_risk / total_value) * 100 if total_value > 0 else 0
            
            # Calculate diversification score (simple version)
            diversification_score = min(100, len(self.positions) * 20)  # Max 100 for 5+ positions
            
            return PortfolioMetrics(
                total_value=total_value,
                total_cash=self.cash,
                total_invested=total_position_value,
                unrealized_pnl=total_unrealized_pnl,
                unrealized_pnl_percent=(total_unrealized_pnl / self.initial_cash) * 100 if self.initial_cash > 0 else 0,
                number_of_positions=len(self.positions),
                largest_position_percent=largest_position_percent,
                risk_exposure=risk_exposure,
                diversification_score=diversification_score
            )
            
        except Exception as e:
            logger.error(f"Error calculating portfolio metrics: {str(e)}")
            return PortfolioMetrics(
                total_value=0, total_cash=0, total_invested=0, unrealized_pnl=0,
                unrealized_pnl_percent=0, number_of_positions=0, largest_position_percent=0,
                risk_exposure=0, diversification_score=0
            )
    
    def get_position_summary(self) -> pd.DataFrame:
        """Get a summary of all positions as DataFrame"""
        try:
            if not self.positions:
                return pd.DataFrame()
            
            data = []
            for symbol, pos in self.positions.items():
                data.append({
                    'Symbol': symbol,
                    'Quantity': pos.quantity,
                    'Entry Price': pos.entry_price,
                    'Current Price': pos.current_price,
                    'Position Value': pos.position_value,
                    'Unrealized PnL': pos.unrealized_pnl,
                    'PnL %': pos.unrealized_pnl_percent,
                    'Stop Loss': pos.stop_loss,
                    'Take Profit': pos.take_profit,
                    'Days Held': (datetime.now() - pos.entry_date).days
                })
            
            return pd.DataFrame(data)
            
        except Exception as e:
            logger.error(f"Error creating position summary: {str(e)}")
            return pd.DataFrame()
    
    def suggest_position_adjustments(self) -> List[str]:
        """Suggest portfolio adjustments based on risk management"""
        suggestions = []
        
        try:
            metrics = self.get_portfolio_metrics()
            
            # Check overall risk exposure
            if metrics.risk_exposure > 15:
                suggestions.append("Consider reducing position sizes - current risk exposure is high")
            
            # Check position concentration
            if metrics.largest_position_percent > 15:
                suggestions.append("Largest position exceeds 15% of portfolio - consider reducing concentration")
            
            # Check diversification
            if metrics.diversification_score < 60:
                suggestions.append("Portfolio could benefit from more diversification")
            
            # Check individual positions
            for symbol, position in self.positions.items():
                position_percent = (position.position_value / metrics.total_value) * 100
                
                if position_percent > 12:
                    suggestions.append(f"{symbol} position is {position_percent:.1f}% of portfolio - consider reducing")
                
                if position.unrealized_pnl_percent < -8:
                    suggestions.append(f"{symbol} is down {abs(position.unrealized_pnl_percent):.1f}% - review stop loss")
                
                elif position.unrealized_pnl_percent > 25:
                    suggestions.append(f"{symbol} is up {position.unrealized_pnl_percent:.1f}% - consider taking profits")
                    
        except Exception as e:
            logger.error(f"Error generating suggestions: {str(e)}")
            
        return suggestions

# Example usage
if __name__ == "__main__":
    print("Testing Risk Management System...")
    
    # Initialize portfolio manager
    portfolio = PortfolioManager(initial_cash=100000)
    
    # Test position sizing
    risk_manager = RiskManager(portfolio_size=100000)
    
    # Calculate position size for a sample trade
    risk_metrics = risk_manager.calculate_position_size(
        symbol="AAPL",
        entry_price=150.0,
        stop_loss_price=142.5,  # 5% stop loss
        confidence=0.8
    )
    
    print(f"Recommended position size: {risk_metrics.max_position_size} shares")
    print(f"Risk amount: ${risk_metrics.risk_amount:.2f}")
    print(f"Reward amount: ${risk_metrics.reward_amount:.2f}")
    print(f"Risk-reward ratio: {risk_metrics.risk_reward_ratio:.2f}")
    print(f"Position score: {risk_metrics.position_score:.1f}/100")
    
    # Test adding positions
    portfolio.add_position("AAPL", risk_metrics.max_position_size, 150.0, 
                          risk_metrics.stop_loss_price, risk_metrics.take_profit_price)
    
    # Update prices
    portfolio.update_prices({"AAPL": 155.0})
    
    # Get portfolio metrics
    metrics = portfolio.get_portfolio_metrics()
    print(f"\nPortfolio Value: ${metrics.total_value:.2f}")
    print(f"Unrealized PnL: ${metrics.unrealized_pnl:.2f} ({metrics.unrealized_pnl_percent:.2f}%)")
    print(f"Risk Exposure: {metrics.risk_exposure:.2f}%")
    
    # Get suggestions
    suggestions = portfolio.suggest_position_adjustments()
    if suggestions:
        print("\nSuggestions:")
        for suggestion in suggestions:
            print(f"- {suggestion}")
    
    print("\nRisk management system loaded successfully!")