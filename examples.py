"""
Example usage scripts for the Stock Market AI Trading Bot
"""
from main import StockMarketBot
from utils.notifications import NotificationManager
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)

def example_basic_analysis():
    """Example: Basic market analysis"""
    print("=== BASIC MARKET ANALYSIS EXAMPLE ===")
    
    # Initialize bot
    bot = StockMarketBot()
    
    # Analyze specific stocks
    symbols = ['AAPL', 'GOOGL', 'MSFT', 'TSLA', 'NVDA']
    analysis_results = bot.analyze_market(symbols)
    
    if analysis_results:
        print(f"Market Sentiment: {analysis_results['summary']['sentiment']}")
        print(f"Stocks Analyzed: {analysis_results['summary']['total_analyzed']}")
        print(f"Buy Signals: {analysis_results['summary']['buy_signals']}")
        print(f"Sell Signals: {analysis_results['summary']['sell_signals']}")
        
        # Show top recommendations
        recommendations = analysis_results.get('top_recommendations', [])
        if recommendations:
            print(f"\nTop {len(recommendations)} Recommendations:")
            for i, rec in enumerate(recommendations, 1):
                print(f"{i}. {rec.symbol} - {rec.signal.value} (Confidence: {rec.confidence:.1%})")

def example_strategy_backtest():
    """Example: Strategy backtesting"""
    print("\n=== STRATEGY BACKTESTING EXAMPLE ===")
    
    bot = StockMarketBot()
    
    # Run backtest for momentum strategy
    symbols = ['AAPL', 'GOOGL', 'MSFT']
    results = bot.run_strategy_backtest(
        strategy_name='momentum',
        symbols=symbols,
        start_date='2023-01-01',
        end_date='2023-12-31'
    )
    
    if results:
        print(f"Total Return: {results.total_return:.2f}%")
        print(f"Sharpe Ratio: {results.sharpe_ratio:.2f}")
        print(f"Max Drawdown: {results.max_drawdown:.2f}%")
        print(f"Win Rate: {results.win_rate:.1f}%")
        print(f"Total Trades: {results.total_trades}")

def example_daily_recommendations():
    """Example: Get daily recommendations"""
    print("\n=== DAILY RECOMMENDATIONS EXAMPLE ===")
    
    bot = StockMarketBot()
    recommendations = bot.get_daily_recommendations()
    
    if recommendations:
        bot.display_recommendations(recommendations)
    else:
        print("No recommendations available today.")

def example_notifications():
    """Example: Send notifications"""
    print("\n=== NOTIFICATIONS EXAMPLE ===")
    
    notification_manager = NotificationManager()
    
    # Test email notification
    email_result = notification_manager.send_email_alert(
        subject="Test Alert",
        message="This is a test message from your Stock Market AI Trading Bot."
    )
    
    print(f"Email notification: {'✓ Sent' if email_result else '✗ Failed'}")
    
    # Test desktop notification (Windows only)
    desktop_result = notification_manager.send_desktop_notification(
        title="Trading Bot Alert",
        message="Test desktop notification"
    )
    
    print(f"Desktop notification: {'✓ Sent' if desktop_result else '✗ Failed/Not Available'}")

def example_strategy_comparison():
    """Example: Compare all strategies"""
    print("\n=== STRATEGY COMPARISON EXAMPLE ===")
    
    bot = StockMarketBot()
    
    # Compare all strategies
    symbols = ['AAPL', 'GOOGL']  # Limited for faster execution
    results = bot.compare_all_strategies(
        symbols=symbols,
        start_date='2023-06-01',
        end_date='2023-12-31'
    )
    
    print("Strategy comparison completed!")

def run_all_examples():
    """Run all examples"""
    try:
        example_basic_analysis()
        example_daily_recommendations()
        example_notifications()
        example_strategy_backtest()
        example_strategy_comparison()
        
        print("\n=== ALL EXAMPLES COMPLETED ===")
        print("Check the output above for results.")
        print("\nTo run the interactive bot, use: python main.py")
        print("To run the dashboard, use: python run_dashboard.py")
        
    except Exception as e:
        print(f"Error running examples: {str(e)}")

if __name__ == "__main__":
    run_all_examples()