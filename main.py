"""
Main Stock Market Trading Bot
Integrates all components for comprehensive market analysis and trading recommendations
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
import schedule
import time
from typing import Dict, List, Optional
import json
import os

# Import all modules
from data.data_collector import StockDataCollector
from analysis.technical_indicators import TechnicalIndicators
from analysis.market_analysis import MarketAnalysisEngine, SignalType
from strategies.trading_strategies import StrategyManager
from utils.risk_management import RiskManager, PortfolioManager
from backtesting.backtester import Backtester
from config import Config

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('trading_bot.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

class StockMarketBot:
    """Main trading bot class that orchestrates all components"""
    
    def __init__(self):
        self.config = Config()
        self.data_collector = StockDataCollector()
        self.analysis_engine = MarketAnalysisEngine()
        self.strategy_manager = StrategyManager()
        self.risk_manager = RiskManager()
        self.portfolio = PortfolioManager()
        self.backtester = Backtester()
        
        self.watchlist = self.config.DEFAULT_WATCHLIST
        self.last_analysis_time = None
        
        logger.info("Stock Market Bot initialized successfully")
    
    def analyze_market(self, symbols: List[str] = None) -> Dict:
        """
        Perform comprehensive market analysis
        
        Args:
            symbols: List of symbols to analyze (defaults to watchlist)
            
        Returns:
            Dictionary with analysis results
        """
        try:
            symbols = symbols or self.watchlist
            logger.info(f"Starting market analysis for {len(symbols)} symbols")
            
            # Get market indices first
            market_indices = self.data_collector.get_market_indices()
            
            # Analyze individual stocks
            stock_analyses = self.analysis_engine.analyze_multiple_stocks(symbols)
            
            # Get top recommendations
            top_recommendations = self.analysis_engine.get_top_recommendations(symbols, top_n=5)
            
            # Get sector performance
            sector_performance = self.data_collector.get_sector_performance()
            
            # Compile results
            analysis_results = {
                'timestamp': datetime.now(),
                'market_indices': market_indices,
                'stock_analyses': stock_analyses,
                'top_recommendations': top_recommendations,
                'sector_performance': sector_performance,
                'summary': self._generate_market_summary(stock_analyses, top_recommendations)
            }
            
            self.last_analysis_time = datetime.now()
            logger.info("Market analysis completed successfully")
            
            return analysis_results
            
        except Exception as e:
            logger.error(f"Error in market analysis: {str(e)}")
            return {}
    
    def _generate_market_summary(self, analyses: Dict, recommendations: List) -> Dict:
        """Generate a summary of market conditions"""
        try:
            if not analyses:
                return {'status': 'No data available'}
            
            # Count signals
            buy_signals = sum(1 for analysis in analyses.values() 
                            if analysis.recommendation.signal in [SignalType.BUY, SignalType.STRONG_BUY])
            
            sell_signals = sum(1 for analysis in analyses.values() 
                             if analysis.recommendation.signal in [SignalType.SELL, SignalType.STRONG_SELL])
            
            hold_signals = sum(1 for analysis in analyses.values() 
                             if analysis.recommendation.signal == SignalType.HOLD)
            
            # Calculate average technical score
            avg_tech_score = np.mean([analysis.technical_score for analysis in analyses.values()])
            
            # Determine market sentiment
            if buy_signals > sell_signals * 1.5:
                sentiment = "Bullish"
            elif sell_signals > buy_signals * 1.5:
                sentiment = "Bearish"
            else:
                sentiment = "Neutral"
            
            return {
                'sentiment': sentiment,
                'buy_signals': buy_signals,
                'sell_signals': sell_signals,
                'hold_signals': hold_signals,
                'avg_technical_score': round(avg_tech_score, 1),
                'total_analyzed': len(analyses),
                'top_recommendations_count': len(recommendations)
            }
            
        except Exception as e:
            logger.error(f"Error generating market summary: {str(e)}")
            return {'status': 'Error generating summary'}
    
    def run_strategy_backtest(self, strategy_name: str, symbols: List[str] = None, 
                             start_date: str = None, end_date: str = None):
        """Run backtest for a specific strategy"""
        try:
            symbols = symbols or self.watchlist[:5]  # Limit for demo
            start_date = start_date or "2023-01-01"
            end_date = end_date or "2023-12-31"
            
            logger.info(f"Running backtest for {strategy_name} strategy")
            
            results = self.backtester.run_backtest(strategy_name, symbols, start_date, end_date)
            
            # Generate and display report
            report = self.backtester.generate_report(results, strategy_name)
            print(report)
            
            return results
            
        except Exception as e:
            logger.error(f"Error running backtest: {str(e)}")
            return None
    
    def compare_all_strategies(self, symbols: List[str] = None, 
                              start_date: str = None, end_date: str = None):
        """Compare all available strategies"""
        try:
            symbols = symbols or self.watchlist[:3]  # Limit for demo
            start_date = start_date or "2023-01-01"
            end_date = end_date or "2023-12-31"
            
            strategy_names = list(self.strategy_manager.strategies.keys())
            
            logger.info(f"Comparing {len(strategy_names)} strategies")
            
            results = self.backtester.compare_strategies(strategy_names, symbols, start_date, end_date)
            
            # Display comparison
            print("\n=== STRATEGY COMPARISON ===")
            print(f"{'Strategy':<20} {'Return (%)':<12} {'Sharpe':<8} {'Max DD (%)':<12} {'Trades':<8}")
            print("-" * 70)
            
            for strategy_name, result in results.items():
                print(f"{strategy_name:<20} {result.total_return:<12.2f} "
                      f"{result.sharpe_ratio:<8.2f} {result.max_drawdown:<12.2f} {result.total_trades:<8}")
            
            return results
            
        except Exception as e:
            logger.error(f"Error comparing strategies: {str(e)}")
            return {}
    
    def get_daily_recommendations(self) -> List:
        """Get daily trading recommendations"""
        try:
            logger.info("Generating daily recommendations")
            
            # Analyze market
            analysis_results = self.analyze_market()
            
            if not analysis_results:
                return []
            
            recommendations = analysis_results.get('top_recommendations', [])
            
            # Filter recommendations by confidence and risk
            filtered_recommendations = []
            
            for rec in recommendations:
                # Calculate position sizing
                stop_loss = self.risk_manager.calculate_stop_loss(rec.current_price)
                risk_metrics = self.risk_manager.calculate_position_size(
                    rec.symbol, rec.current_price, stop_loss, rec.confidence
                )
                
                if (rec.confidence > 0.6 and 
                    risk_metrics.position_score > 60 and 
                    rec.signal != SignalType.HOLD):
                    
                    filtered_recommendations.append({
                        'symbol': rec.symbol,
                        'signal': rec.signal.value,
                        'confidence': rec.confidence,
                        'current_price': rec.current_price,
                        'target_price': rec.target_price,
                        'stop_loss': rec.stop_loss,
                        'reasoning': rec.reasoning,
                        'position_size': risk_metrics.max_position_size,
                        'risk_amount': risk_metrics.risk_amount,
                        'reward_amount': risk_metrics.reward_amount,
                        'position_score': risk_metrics.position_score
                    })
            
            logger.info(f"Generated {len(filtered_recommendations)} recommendations")
            return filtered_recommendations
            
        except Exception as e:
            logger.error(f"Error generating recommendations: {str(e)}")
            return []
    
    def display_recommendations(self, recommendations: List):
        """Display recommendations in a formatted way"""
        try:
            if not recommendations:
                print("No recommendations available at this time.")
                return
            
            print("\n" + "="*80)
            print("DAILY TRADING RECOMMENDATIONS")
            print("="*80)
            print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print()
            
            for i, rec in enumerate(recommendations, 1):
                print(f"{i}. {rec['symbol']} - {rec['signal']}")
                print(f"   Current Price: ${rec['current_price']:.2f}")
                print(f"   Target Price:  ${rec['target_price']:.2f}")
                print(f"   Stop Loss:     ${rec['stop_loss']:.2f}")
                print(f"   Confidence:    {rec['confidence']:.1%}")
                print(f"   Position Size: {rec['position_size']} shares")
                print(f"   Risk Amount:   ${rec['risk_amount']:.2f}")
                print(f"   Reward Amount: ${rec['reward_amount']:.2f}")
                print(f"   Reasoning:     {rec['reasoning']}")
                print("-" * 50)
            
            print("\nDisclaimer: These are algorithmic recommendations for educational purposes.")
            print("Always do your own research and consider consulting a financial advisor.")
            print("="*80)
            
        except Exception as e:
            logger.error(f"Error displaying recommendations: {str(e)}")
    
    def save_analysis_to_file(self, analysis_results: Dict, filename: str = None):
        """Save analysis results to JSON file"""
        try:
            if not filename:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"market_analysis_{timestamp}.json"
            
            # Convert non-serializable objects
            serializable_results = self._make_serializable(analysis_results)
            
            with open(filename, 'w') as f:
                json.dump(serializable_results, f, indent=2, default=str)
            
            logger.info(f"Analysis saved to {filename}")
            
        except Exception as e:
            logger.error(f"Error saving analysis: {str(e)}")
    
    def _make_serializable(self, obj):
        """Convert objects to JSON-serializable format"""
        if isinstance(obj, dict):
            return {key: self._make_serializable(value) for key, value in obj.items()}
        elif isinstance(obj, list):
            return [self._make_serializable(item) for item in obj]
        elif hasattr(obj, '__dict__'):
            return self._make_serializable(obj.__dict__)
        elif isinstance(obj, (datetime, pd.Timestamp)):
            return obj.isoformat()
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, (np.integer, np.floating)):
            return float(obj)
        else:
            return obj
    
    def run_scheduled_analysis(self):
        """Run analysis on a schedule"""
        def job():
            print(f"\n{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - Running scheduled analysis...")
            recommendations = self.get_daily_recommendations()
            self.display_recommendations(recommendations)
        
        # Schedule analysis for market hours (9:30 AM Eastern)
        schedule.every().day.at("09:30").do(job)
        
        print("Scheduled analysis activated. Bot will run daily market analysis at 9:30 AM.")
        print("Press Ctrl+C to stop.")
        
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
        except KeyboardInterrupt:
            print("\nScheduled analysis stopped.")
    
    def interactive_mode(self):
        """Run bot in interactive mode"""
        print("\n" + "="*60)
        print("STOCK MARKET AI TRADING BOT")
        print("="*60)
        print("Welcome! Choose an option:")
        print()
        
        while True:
            print("\nOptions:")
            print("1. Get daily recommendations")
            print("2. Analyze specific stocks")
            print("3. Run strategy backtest")
            print("4. Compare all strategies")
            print("5. View market overview")
            print("6. Start scheduled analysis")
            print("7. Exit")
            
            try:
                choice = input("\nEnter your choice (1-7): ").strip()
                
                if choice == "1":
                    recommendations = self.get_daily_recommendations()
                    self.display_recommendations(recommendations)
                
                elif choice == "2":
                    symbols_input = input("Enter stock symbols (comma-separated): ").strip()
                    symbols = [s.strip().upper() for s in symbols_input.split(",") if s.strip()]
                    
                    if symbols:
                        analysis_results = self.analyze_market(symbols)
                        if analysis_results:
                            print(f"\nAnalysis completed for: {', '.join(symbols)}")
                            print(f"Market sentiment: {analysis_results['summary']['sentiment']}")
                            print(f"Average technical score: {analysis_results['summary']['avg_technical_score']}/100")
                    else:
                        print("Invalid symbols entered.")
                
                elif choice == "3":
                    print("\nAvailable strategies:")
                    for i, strategy in enumerate(self.strategy_manager.strategies.keys(), 1):
                        print(f"{i}. {strategy}")
                    
                    strategy_choice = input("Enter strategy name: ").strip().lower()
                    if strategy_choice in self.strategy_manager.strategies:
                        self.run_strategy_backtest(strategy_choice)
                    else:
                        print("Invalid strategy name.")
                
                elif choice == "4":
                    self.compare_all_strategies()
                
                elif choice == "5":
                    analysis_results = self.analyze_market()
                    if analysis_results:
                        print("\n=== MARKET OVERVIEW ===")
                        print(f"Market sentiment: {analysis_results['summary']['sentiment']}")
                        print(f"Stocks analyzed: {analysis_results['summary']['total_analyzed']}")
                        print(f"Buy signals: {analysis_results['summary']['buy_signals']}")
                        print(f"Sell signals: {analysis_results['summary']['sell_signals']}")
                        print(f"Hold signals: {analysis_results['summary']['hold_signals']}")
                        
                        # Display market indices
                        print("\n=== MARKET INDICES ===")
                        for symbol, data in analysis_results['market_indices'].items():
                            print(f"{data['name']}: {data['current_value']:.2f} "
                                  f"({data['change_percent']:+.2f}%)")
                
                elif choice == "6":
                    self.run_scheduled_analysis()
                
                elif choice == "7":
                    print("Goodbye!")
                    break
                
                else:
                    print("Invalid choice. Please try again.")
                    
            except KeyboardInterrupt:
                print("\n\nGoodbye!")
                break
            except Exception as e:
                print(f"Error: {str(e)}")

def main():
    """Main function to run the bot"""
    try:
        bot = StockMarketBot()
        
        # Run in interactive mode by default
        bot.interactive_mode()
        
    except Exception as e:
        logger.error(f"Error starting bot: {str(e)}")
        print(f"Error starting bot: {str(e)}")

if __name__ == "__main__":
    main()