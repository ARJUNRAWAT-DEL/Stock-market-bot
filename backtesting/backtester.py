"""
Backtesting Framework - Test trading strategies on historical data
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import logging
import matplotlib.pyplot as plt
import seaborn as sns

from data.data_collector import StockDataCollector
from strategies.trading_strategies import StrategyManager, TradingStrategy
from utils.risk_management import RiskManager, PortfolioManager
from config import Config

logger = logging.getLogger(__name__)

@dataclass
class BacktestTrade:
    symbol: str
    action: str  # 'buy' or 'sell'
    quantity: int
    price: float
    timestamp: datetime
    strategy: str
    
@dataclass
class BacktestResults:
    total_return: float
    annualized_return: float
    volatility: float
    sharpe_ratio: float
    max_drawdown: float
    win_rate: float
    profit_factor: float
    total_trades: int
    winning_trades: int
    losing_trades: int
    avg_win: float
    avg_loss: float
    final_portfolio_value: float
    trades: List[BacktestTrade] = field(default_factory=list)
    equity_curve: pd.Series = field(default_factory=pd.Series)
    monthly_returns: pd.Series = field(default_factory=pd.Series)

class Backtester:
    """Comprehensive backtesting framework"""
    
    def __init__(self, initial_capital: float = None, commission: float = None):
        self.config = Config()
        self.initial_capital = initial_capital or self.config.INITIAL_CAPITAL
        self.commission = commission or self.config.COMMISSION
        self.data_collector = StockDataCollector()
        self.strategy_manager = StrategyManager()
        self.risk_manager = RiskManager(self.initial_capital)
        
    def run_backtest(self, strategy_name: str, symbols: List[str], 
                    start_date: str, end_date: str, 
                    period: str = "1d") -> BacktestResults:
        """
        Run backtest for a specific strategy
        
        Args:
            strategy_name: Name of the strategy to test
            symbols: List of stock symbols to trade
            start_date: Start date for backtest (YYYY-MM-DD)
            end_date: End date for backtest (YYYY-MM-DD)
            period: Data frequency ('1d', '1h', etc.)
            
        Returns:
            BacktestResults with performance metrics
        """
        try:
            logger.info(f"Starting backtest for {strategy_name} strategy")
            
            # Initialize portfolio
            portfolio = PortfolioManager(self.initial_capital)
            trades = []
            equity_curve = []
            
            # Get historical data for all symbols
            all_data = {}
            for symbol in symbols:
                data = self.data_collector.fetch_stock_data(symbol, period="2y")  # Get more data for indicators
                if not data.empty:
                    # Filter data for backtest period
                    data_filtered = data.loc[start_date:end_date]
                    if not data_filtered.empty:
                        all_data[symbol] = data
                        
            if not all_data:
                logger.error("No data available for backtesting")
                return self._empty_results()
            
            # Get date range for backtest
            start_dt = pd.to_datetime(start_date)
            end_dt = pd.to_datetime(end_date)
            
            # Create unified date index
            all_dates = set()
            for data in all_data.values():
                filtered_data = data.loc[start_date:end_date]
                all_dates.update(filtered_data.index)
            
            date_range = sorted(list(all_dates))
            
            # Run backtest day by day
            for current_date in date_range:
                current_prices = {}
                
                # Process each symbol
                for symbol, data in all_data.items():
                    if current_date not in data.index:
                        continue
                        
                    # Get data up to current date for strategy calculation
                    historical_data = data.loc[:current_date]
                    
                    if len(historical_data) < 50:  # Need enough data for indicators
                        continue
                    
                    current_price = float(data.loc[current_date, 'Close'])
                    current_prices[symbol] = current_price
                    
                    # Generate strategy signals
                    try:
                        signals_df = self.strategy_manager.run_strategy(strategy_name, historical_data)
                        
                        if signals_df.empty or len(signals_df) < 2:
                            continue
                            
                        # Get latest signal
                        latest_signal = signals_df.iloc[-1]
                        signal = latest_signal['signal']
                        confidence = latest_signal.get('confidence', 0.5)
                        
                        # Execute trades based on signals
                        if signal == 1:  # Buy signal
                            self._execute_buy(portfolio, symbol, current_price, confidence, 
                                           current_date, strategy_name, trades)
                                           
                        elif signal == -1:  # Sell signal
                            self._execute_sell(portfolio, symbol, current_price, 
                                            current_date, strategy_name, trades)
                                            
                    except Exception as e:
                        logger.warning(f"Error processing {symbol} on {current_date}: {str(e)}")
                        continue
                
                # Update portfolio with current prices
                portfolio.update_prices(current_prices)
                
                # Check stop losses and take profits
                triggered = portfolio.check_stop_loss_take_profit()
                for trigger in triggered:
                    # Parse trigger message and execute trade
                    if "STOP LOSS" in trigger or "TAKE PROFIT" in trigger:
                        symbol = trigger.split(" - ")[0]
                        if symbol in current_prices:
                            self._execute_sell(portfolio, symbol, current_prices[symbol], 
                                            current_date, "Risk Management", trades)
                
                # Record equity curve
                metrics = portfolio.get_portfolio_metrics()
                equity_curve.append({
                    'date': current_date,
                    'portfolio_value': metrics.total_value,
                    'cash': metrics.total_cash,
                    'invested': metrics.total_invested,
                    'unrealized_pnl': metrics.unrealized_pnl
                })
            
            # Calculate final results
            results = self._calculate_results(trades, equity_curve, start_dt, end_dt)
            
            logger.info(f"Backtest completed. Total return: {results.total_return:.2f}%")
            return results
            
        except Exception as e:
            logger.error(f"Error running backtest: {str(e)}")
            return self._empty_results()
    
    def _execute_buy(self, portfolio: PortfolioManager, symbol: str, price: float, 
                    confidence: float, date: datetime, strategy: str, trades: List[BacktestTrade]):
        """Execute a buy order"""
        try:
            # Don't buy if already have position
            if symbol in portfolio.positions:
                return
            
            # Calculate position size
            stop_loss_price = self.risk_manager.calculate_stop_loss(price)
            risk_metrics = self.risk_manager.calculate_position_size(
                symbol, price, stop_loss_price, confidence
            )
            
            if risk_metrics.max_position_size > 0:
                # Add position to portfolio
                success = portfolio.add_position(
                    symbol, risk_metrics.max_position_size, price,
                    risk_metrics.stop_loss_price, risk_metrics.take_profit_price
                )
                
                if success:
                    # Record trade
                    trade = BacktestTrade(
                        symbol=symbol,
                        action="buy",
                        quantity=risk_metrics.max_position_size,
                        price=price,
                        timestamp=date,
                        strategy=strategy
                    )
                    trades.append(trade)
                    
        except Exception as e:
            logger.warning(f"Error executing buy for {symbol}: {str(e)}")
    
    def _execute_sell(self, portfolio: PortfolioManager, symbol: str, price: float, 
                     date: datetime, strategy: str, trades: List[BacktestTrade]):
        """Execute a sell order"""
        try:
            if symbol in portfolio.positions:
                position = portfolio.positions[symbol]
                
                # Remove position from portfolio
                success = portfolio.remove_position(symbol, price)
                
                if success:
                    # Record trade
                    trade = BacktestTrade(
                        symbol=symbol,
                        action="sell",
                        quantity=position.quantity,
                        price=price,
                        timestamp=date,
                        strategy=strategy
                    )
                    trades.append(trade)
                    
        except Exception as e:
            logger.warning(f"Error executing sell for {symbol}: {str(e)}")
    
    def _calculate_results(self, trades: List[BacktestTrade], equity_curve: List[Dict], 
                          start_date: datetime, end_date: datetime) -> BacktestResults:
        """Calculate comprehensive backtest results"""
        try:
            if not equity_curve:
                return self._empty_results()
            
            # Convert equity curve to DataFrame
            equity_df = pd.DataFrame(equity_curve)
            equity_df.set_index('date', inplace=True)
            
            # Calculate returns
            portfolio_values = equity_df['portfolio_value']
            initial_value = self.initial_capital
            final_value = portfolio_values.iloc[-1]
            
            total_return = ((final_value - initial_value) / initial_value) * 100
            
            # Calculate daily returns
            daily_returns = portfolio_values.pct_change().dropna()
            
            # Calculate annualized return
            days = (end_date - start_date).days
            years = days / 365.25
            annualized_return = ((final_value / initial_value) ** (1/years) - 1) * 100 if years > 0 else 0
            
            # Calculate volatility (annualized)
            volatility = daily_returns.std() * np.sqrt(252) * 100
            
            # Calculate Sharpe ratio (assuming 0% risk-free rate)
            sharpe_ratio = (annualized_return / volatility) if volatility > 0 else 0
            
            # Calculate maximum drawdown
            rolling_max = portfolio_values.expanding().max()
            drawdown = (portfolio_values - rolling_max) / rolling_max
            max_drawdown = drawdown.min() * 100
            
            # Calculate trade statistics
            trade_results = self._calculate_trade_statistics(trades)
            
            # Calculate monthly returns
            monthly_returns = self._calculate_monthly_returns(equity_df)
            
            return BacktestResults(
                total_return=total_return,
                annualized_return=annualized_return,
                volatility=volatility,
                sharpe_ratio=sharpe_ratio,
                max_drawdown=max_drawdown,
                win_rate=trade_results['win_rate'],
                profit_factor=trade_results['profit_factor'],
                total_trades=trade_results['total_trades'],
                winning_trades=trade_results['winning_trades'],
                losing_trades=trade_results['losing_trades'],
                avg_win=trade_results['avg_win'],
                avg_loss=trade_results['avg_loss'],
                final_portfolio_value=final_value,
                trades=trades,
                equity_curve=portfolio_values,
                monthly_returns=monthly_returns
            )
            
        except Exception as e:
            logger.error(f"Error calculating results: {str(e)}")
            return self._empty_results()
    
    def _calculate_trade_statistics(self, trades: List[BacktestTrade]) -> Dict:
        """Calculate detailed trade statistics"""
        try:
            if not trades:
                return {
                    'total_trades': 0, 'winning_trades': 0, 'losing_trades': 0,
                    'win_rate': 0, 'profit_factor': 0, 'avg_win': 0, 'avg_loss': 0
                }
            
            # Group trades by symbol to calculate PnL
            positions = {}
            completed_trades = []
            
            for trade in trades:
                if trade.action == "buy":
                    positions[trade.symbol] = trade
                elif trade.action == "sell" and trade.symbol in positions:
                    buy_trade = positions[trade.symbol]
                    pnl = (trade.price - buy_trade.price) * trade.quantity
                    pnl_percent = ((trade.price - buy_trade.price) / buy_trade.price) * 100
                    
                    completed_trades.append({
                        'symbol': trade.symbol,
                        'pnl': pnl,
                        'pnl_percent': pnl_percent,
                        'buy_date': buy_trade.timestamp,
                        'sell_date': trade.timestamp,
                        'hold_days': (trade.timestamp - buy_trade.timestamp).days
                    })
                    
                    del positions[trade.symbol]
            
            if not completed_trades:
                return {
                    'total_trades': len(trades), 'winning_trades': 0, 'losing_trades': 0,
                    'win_rate': 0, 'profit_factor': 0, 'avg_win': 0, 'avg_loss': 0
                }
            
            # Calculate statistics
            winning_trades = [t for t in completed_trades if t['pnl'] > 0]
            losing_trades = [t for t in completed_trades if t['pnl'] < 0]
            
            total_trades = len(completed_trades)
            num_winning = len(winning_trades)
            num_losing = len(losing_trades)
            
            win_rate = (num_winning / total_trades) * 100 if total_trades > 0 else 0
            
            total_wins = sum(t['pnl'] for t in winning_trades)
            total_losses = abs(sum(t['pnl'] for t in losing_trades))
            
            profit_factor = total_wins / total_losses if total_losses > 0 else float('inf')
            
            avg_win = total_wins / num_winning if num_winning > 0 else 0
            avg_loss = total_losses / num_losing if num_losing > 0 else 0
            
            return {
                'total_trades': total_trades,
                'winning_trades': num_winning,
                'losing_trades': num_losing,
                'win_rate': win_rate,
                'profit_factor': profit_factor,
                'avg_win': avg_win,
                'avg_loss': avg_loss
            }
            
        except Exception as e:
            logger.error(f"Error calculating trade statistics: {str(e)}")
            return {
                'total_trades': 0, 'winning_trades': 0, 'losing_trades': 0,
                'win_rate': 0, 'profit_factor': 0, 'avg_win': 0, 'avg_loss': 0
            }
    
    def _calculate_monthly_returns(self, equity_df: pd.DataFrame) -> pd.Series:
        """Calculate monthly returns"""
        try:
            monthly_values = equity_df['portfolio_value'].resample('M').last()
            monthly_returns = monthly_values.pct_change().dropna() * 100
            return monthly_returns
            
        except Exception as e:
            logger.error(f"Error calculating monthly returns: {str(e)}")
            return pd.Series()
    
    def _empty_results(self) -> BacktestResults:
        """Return empty results for error cases"""
        return BacktestResults(
            total_return=0, annualized_return=0, volatility=0, sharpe_ratio=0,
            max_drawdown=0, win_rate=0, profit_factor=0, total_trades=0,
            winning_trades=0, losing_trades=0, avg_win=0, avg_loss=0,
            final_portfolio_value=self.initial_capital
        )
    
    def compare_strategies(self, strategy_names: List[str], symbols: List[str],
                          start_date: str, end_date: str) -> Dict[str, BacktestResults]:
        """Compare multiple strategies"""
        results = {}
        
        for strategy_name in strategy_names:
            try:
                result = self.run_backtest(strategy_name, symbols, start_date, end_date)
                results[strategy_name] = result
                logger.info(f"Strategy {strategy_name} - Return: {result.total_return:.2f}%")
                
            except Exception as e:
                logger.error(f"Error backtesting {strategy_name}: {str(e)}")
                
        return results
    
    def plot_results(self, results: BacktestResults, strategy_name: str = "Strategy"):
        """Plot backtest results"""
        try:
            fig, axes = plt.subplots(2, 2, figsize=(15, 10))
            fig.suptitle(f'{strategy_name} Backtest Results', fontsize=16)
            
            # Equity curve
            axes[0, 0].plot(results.equity_curve.index, results.equity_curve.values)
            axes[0, 0].set_title('Equity Curve')
            axes[0, 0].set_ylabel('Portfolio Value ($)')
            axes[0, 0].grid(True)
            
            # Monthly returns
            if not results.monthly_returns.empty:
                axes[0, 1].bar(range(len(results.monthly_returns)), results.monthly_returns.values)
                axes[0, 1].set_title('Monthly Returns')
                axes[0, 1].set_ylabel('Return (%)')
                axes[0, 1].grid(True)
            
            # Drawdown
            rolling_max = results.equity_curve.expanding().max()
            drawdown = (results.equity_curve - rolling_max) / rolling_max * 100
            axes[1, 0].fill_between(drawdown.index, drawdown.values, 0, alpha=0.3, color='red')
            axes[1, 0].set_title('Drawdown')
            axes[1, 0].set_ylabel('Drawdown (%)')
            axes[1, 0].grid(True)
            
            # Performance metrics text
            metrics_text = f"""
            Total Return: {results.total_return:.2f}%
            Annualized Return: {results.annualized_return:.2f}%
            Volatility: {results.volatility:.2f}%
            Sharpe Ratio: {results.sharpe_ratio:.2f}
            Max Drawdown: {results.max_drawdown:.2f}%
            Win Rate: {results.win_rate:.1f}%
            Total Trades: {results.total_trades}
            """
            
            axes[1, 1].text(0.1, 0.9, metrics_text, transform=axes[1, 1].transAxes, 
                           fontsize=10, verticalalignment='top', fontfamily='monospace')
            axes[1, 1].set_axis_off()
            
            plt.tight_layout()
            plt.show()
            
        except Exception as e:
            logger.error(f"Error plotting results: {str(e)}")
    
    def generate_report(self, results: BacktestResults, strategy_name: str = "Strategy") -> str:
        """Generate a detailed text report"""
        try:
            report = f"""
=== BACKTEST REPORT: {strategy_name.upper()} ===

PERFORMANCE SUMMARY:
  Total Return:           {results.total_return:>10.2f}%
  Annualized Return:      {results.annualized_return:>10.2f}%
  Volatility:             {results.volatility:>10.2f}%
  Sharpe Ratio:           {results.sharpe_ratio:>10.2f}
  Maximum Drawdown:       {results.max_drawdown:>10.2f}%

TRADING STATISTICS:
  Total Trades:           {results.total_trades:>10}
  Winning Trades:         {results.winning_trades:>10}
  Losing Trades:          {results.losing_trades:>10}
  Win Rate:               {results.win_rate:>10.1f}%
  Profit Factor:          {results.profit_factor:>10.2f}
  Average Win:            ${results.avg_win:>9.2f}
  Average Loss:           ${results.avg_loss:>9.2f}

PORTFOLIO SUMMARY:
  Initial Capital:        ${self.initial_capital:>10,.2f}
  Final Value:            ${results.final_portfolio_value:>10,.2f}
  Net Profit:             ${results.final_portfolio_value - self.initial_capital:>10,.2f}

=== END OF REPORT ===
            """
            
            return report.strip()
            
        except Exception as e:
            logger.error(f"Error generating report: {str(e)}")
            return f"Error generating report: {str(e)}"

# Example usage
if __name__ == "__main__":
    print("Testing Backtesting Framework...")
    
    # Initialize backtester
    backtester = Backtester(initial_capital=100000)
    
    # Define test parameters
    symbols = ['AAPL', 'GOOGL', 'MSFT']
    start_date = '2023-01-01'
    end_date = '2023-12-31'
    
    # Test single strategy
    results = backtester.run_backtest('momentum', symbols, start_date, end_date)
    
    print(f"Backtest Results:")
    print(f"Total Return: {results.total_return:.2f}%")
    print(f"Sharpe Ratio: {results.sharpe_ratio:.2f}")
    print(f"Max Drawdown: {results.max_drawdown:.2f}%")
    print(f"Win Rate: {results.win_rate:.1f}%")
    print(f"Total Trades: {results.total_trades}")
    
    # Generate report
    report = backtester.generate_report(results, "Momentum Strategy")
    print("\n" + report)
    
    print("\nBacktesting framework loaded successfully!")