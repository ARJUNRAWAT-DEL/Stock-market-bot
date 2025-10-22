# Stock Market AI Trading Bot 📈

A sophisticated, AI-powered stock market analysis bot that combines technical indicators, multiple trading strategies, and risk management to provide intelligent buy/sell recommendations and maximize trading profits.

## 🚀 Features

### Core Analysis Engine
- **Real-time stock data collection** using Yahoo Finance API
- **Advanced technical indicators**: RSI, MACD, Moving Averages, Bollinger Bands, Stochastic, Williams %R, ATR, CCI, OBV, MFI, VWAP
- **Multi-timeframe analysis** with support for various intervals
- **Market sentiment analysis** and sector performance tracking

### Trading Strategies
- **Momentum Strategy**: Trend-following based on momentum indicators
- **Mean Reversion Strategy**: Contrarian approach using Bollinger Bands and RSI
- **Trend Following Strategy**: Moving average crossovers and trend confirmation
- **Breakout Strategy**: Support/resistance level breakouts with volume confirmation
- **Strategy consensus signals** combining multiple approaches

### Risk Management
- **Position sizing** based on portfolio risk percentage
- **Stop-loss and take-profit** automatic calculation
- **Portfolio diversification** monitoring and suggestions
- **Risk-reward ratio** optimization
- **Maximum drawdown** protection

### Backtesting Framework
- **Historical strategy testing** with detailed performance metrics
- **Multiple strategy comparison** with statistical analysis
- **Equity curve visualization** and drawdown analysis
- **Trade-by-trade breakdown** with entry/exit points
- **Performance reporting** with Sharpe ratio, win rate, profit factor

### Notifications & Alerts
- **Email notifications** for trading signals and market updates
- **Desktop notifications** (Windows) for important alerts
- **Risk management alerts** for portfolio protection
- **Scheduled daily summaries** and market reports

### Web Dashboard
- **Interactive Streamlit dashboard** with real-time data
- **Market overview** with indices and sentiment analysis
- **Individual stock analysis** with detailed charts
- **Portfolio management** interface
- **Strategy backtesting** with visual results

## 🛠️ Installation

### Quick Setup
1. **Clone or download** this repository to your local machine
2. **Navigate** to the project directory:
   ```bash
   cd "Stock Market AI/stock_market_bot"
   ```
3. **Run the setup script**:
   ```bash
   python setup.py
   ```

### Manual Installation
1. **Install Python 3.8+** if not already installed
2. **Install required packages**:
   ```bash
   pip install -r requirements.txt
   ```
3. **Create environment file**:
   ```bash
   copy .env.example .env
   ```
4. **Edit `.env` file** with your configuration (optional)

## 🎯 Quick Start

### 1. Interactive Bot
Run the main interactive interface:
```bash
python main.py
```

Choose from options:
- Get daily recommendations
- Analyze specific stocks
- Run strategy backtests
- Compare all strategies
- View market overview
- Start scheduled analysis

### 2. Web Dashboard
Launch the Streamlit web interface:
```bash
python run_dashboard.py
```
Then open http://localhost:8501 in your browser

### 3. Examples
See example usage:
```bash
python examples.py
```

## 📊 Usage Guide

### Basic Market Analysis
```python
from main import StockMarketBot

# Initialize bot
bot = StockMarketBot()

# Analyze specific stocks
analysis = bot.analyze_market(['AAPL', 'GOOGL', 'MSFT'])

# Get daily recommendations
recommendations = bot.get_daily_recommendations()
bot.display_recommendations(recommendations)
```

### Strategy Backtesting
```python
# Run backtest for momentum strategy
results = bot.run_strategy_backtest(
    strategy_name='momentum',
    symbols=['AAPL', 'GOOGL', 'MSFT'],
    start_date='2023-01-01',
    end_date='2023-12-31'
)

# Compare all strategies
comparison = bot.compare_all_strategies(
    symbols=['AAPL', 'GOOGL'],
    start_date='2023-01-01',
    end_date='2023-12-31'
)
```

### Portfolio Management
```python
from utils.risk_management import PortfolioManager, RiskManager

# Initialize portfolio
portfolio = PortfolioManager(initial_cash=100000)

# Calculate position size with risk management
risk_manager = RiskManager()
risk_metrics = risk_manager.calculate_position_size(
    symbol="AAPL",
    entry_price=150.0,
    stop_loss_price=142.5,
    confidence=0.8
)

# Add position to portfolio
portfolio.add_position("AAPL", risk_metrics.max_position_size, 150.0)
```

## 🔧 Configuration

### Environment Variables (.env file)
```env
# API Keys (optional - uses free data by default)
ALPHA_VANTAGE_API_KEY=your_key_here

# Email Notifications (optional)
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USER=your_email@gmail.com
EMAIL_PASSWORD=your_app_password

# Trading Configuration
DEFAULT_PORTFOLIO_SIZE=10000
RISK_PERCENTAGE=2
STOP_LOSS_PERCENTAGE=5
TAKE_PROFIT_PERCENTAGE=15
```

### Custom Configuration (config.py)
- Modify technical indicator parameters
- Adjust risk management settings
- Change default watchlist
- Set backtesting parameters

## 📁 Project Structure

```
stock_market_bot/
├── main.py                 # Main bot interface
├── config.py              # Configuration settings
├── setup.py               # Installation script
├── run_dashboard.py       # Dashboard launcher
├── examples.py            # Usage examples
├── requirements.txt       # Dependencies
├── data/
│   ├── data_collector.py   # Data fetching and processing
│   └── __init__.py
├── analysis/
│   ├── technical_indicators.py  # Technical analysis
│   ├── market_analysis.py      # Market analysis engine
│   └── __init__.py
├── strategies/
│   ├── trading_strategies.py   # Trading strategies
│   └── __init__.py
├── utils/
│   ├── risk_management.py     # Risk and portfolio management
│   ├── notifications.py      # Alert system
│   └── __init__.py
├── backtesting/
│   ├── backtester.py         # Backtesting framework
│   └── __init__.py
└── dashboard/
    ├── streamlit_app.py      # Web dashboard
    └── __init__.py
```

## 📈 Key Features Explained

### Technical Indicators
- **RSI**: Identifies overbought/oversold conditions
- **MACD**: Momentum and trend following signals
- **Bollinger Bands**: Volatility and mean reversion signals
- **Moving Averages**: Trend direction and support/resistance
- **Stochastic**: Momentum oscillator for entry/exit timing
- **ATR**: Volatility measurement for position sizing

### Trading Strategies
1. **Momentum**: Follows price momentum with trend confirmation
2. **Mean Reversion**: Trades against extreme price movements
3. **Trend Following**: Rides established trends with moving averages
4. **Breakout**: Captures price breakouts from consolidation

### Risk Management
- **2% Rule**: Never risk more than 2% of portfolio on single trade
- **Position Sizing**: Automatically calculates optimal position size
- **Stop Loss**: Protects against large losses
- **Diversification**: Limits concentration risk
- **Risk-Reward**: Ensures favorable risk-reward ratios

## 🎨 Dashboard Features

### Market Overview
- Real-time market indices (S&P 500, NASDAQ, Dow Jones)
- Market sentiment analysis
- Sector performance heatmap
- Signal distribution charts

### Stock Analysis
- Individual stock technical analysis
- Multi-timeframe charts
- Key indicator values
- Buy/sell signal generation

### Portfolio Management
- Current positions overview
- P&L tracking
- Risk metrics dashboard
- Allocation charts

### Backtesting
- Strategy performance comparison
- Equity curve visualization
- Trade history analysis
- Performance metrics

## 🔔 Notifications

### Email Alerts
- Daily trading recommendations
- Market summary reports
- Portfolio performance updates
- Risk management alerts

### Desktop Notifications
- Real-time trading signals
- Important market events
- Portfolio alerts

## 📊 Performance Metrics

### Backtesting Metrics
- **Total Return**: Overall performance percentage
- **Annualized Return**: Yearly performance rate
- **Sharpe Ratio**: Risk-adjusted returns
- **Maximum Drawdown**: Largest peak-to-trough decline
- **Win Rate**: Percentage of winning trades
- **Profit Factor**: Ratio of gross profits to losses

### Risk Metrics
- **Portfolio Value at Risk (VaR)**
- **Position concentration limits**
- **Sector exposure limits**
- **Correlation analysis**

## 🚀 Advanced Usage

### Custom Strategies
Extend the `TradingStrategy` base class to create custom strategies:

```python
from strategies.trading_strategies import TradingStrategy

class MyCustomStrategy(TradingStrategy):
    def __init__(self):
        super().__init__("My Custom Strategy")
    
    def should_buy(self, data, index):
        # Implement custom buy logic
        return buy_signal, confidence
    
    def should_sell(self, data, index, position=None):
        # Implement custom sell logic
        return sell_signal, confidence
```

### Scheduled Trading
Set up automated daily analysis:

```python
bot = StockMarketBot()
bot.run_scheduled_analysis()  # Runs daily at 9:30 AM
```

### API Integration
Extend data sources by modifying `data_collector.py`:
- Alpha Vantage integration
- Custom data feeds
- Real-time streaming data

## 🛡️ Risk Disclaimer

**IMPORTANT**: This software is for educational and research purposes only. 

- **Not Financial Advice**: This bot does not provide financial advice
- **Paper Trading**: Start with paper trading to test strategies
- **Risk Management**: Never invest more than you can afford to lose
- **Professional Advice**: Consider consulting a financial advisor
- **Market Risk**: Past performance does not guarantee future results
- **Technical Risk**: Algorithmic trading carries technical risks

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is for educational purposes. Please ensure compliance with your local regulations regarding algorithmic trading.

## 🆘 Support

### Common Issues
1. **ImportError**: Run `python setup.py` to install dependencies
2. **Data Issues**: Check internet connection and market hours
3. **Dashboard Not Loading**: Ensure Streamlit is installed correctly

### Getting Help
- Check the examples in `examples.py`
- Review configuration in `config.py`
- Test with sample data first
- Start with small position sizes

## 🎯 Roadmap

- [ ] Machine learning price prediction models
- [ ] Options trading strategies
- [ ] Cryptocurrency support
- [ ] Real-time paper trading simulation
- [ ] Mobile app interface
- [ ] Advanced charting capabilities
- [ ] Social sentiment analysis
- [ ] News impact analysis

---

**Happy Trading! 📈🚀**

Remember: The best investment strategy is education and continuous learning!