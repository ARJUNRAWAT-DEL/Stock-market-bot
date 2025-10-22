"""
Streamlit Dashboard for Stock Market AI Trading Bot
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import sys
import os

# Add parent directory to path to import modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import StockMarketBot
from config import Config

# Page configuration
st.set_page_config(
    page_title="Stock Market AI Trading Bot",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
.metric-card {
    background-color: #f0f2f6;
    padding: 1rem;
    border-radius: 0.5rem;
    border-left: 4px solid #1f77b4;
}
.buy-signal {
    color: #28a745;
    font-weight: bold;
}
.sell-signal {
    color: #dc3545;
    font-weight: bold;
}
.hold-signal {
    color: #ffc107;
    font-weight: bold;
}
</style>
""", unsafe_allow_html=True)

@st.cache_data(ttl=300)  # Cache for 5 minutes
def load_bot():
    """Load the trading bot"""
    return StockMarketBot()

@st.cache_data(ttl=300)
def get_market_analysis(_bot, symbols):
    """Get market analysis with caching"""
    return _bot.analyze_market(symbols)

@st.cache_data(ttl=300)
def get_recommendations(_bot):
    """Get recommendations with caching"""
    return _bot.get_daily_recommendations()

def main():
    st.title("📈 Stock Market AI Trading Bot")
    st.markdown("---")
    
    # Initialize bot
    try:
        bot = load_bot()
    except Exception as e:
        st.error(f"Error loading bot: {str(e)}")
        return
    
    # Sidebar
    st.sidebar.title("Navigation")
    page = st.sidebar.selectbox(
        "Choose a page",
        ["Dashboard", "Stock Analysis", "Recommendations", "Backtesting", "Portfolio"]
    )
    
    if page == "Dashboard":
        show_dashboard(bot)
    elif page == "Stock Analysis":
        show_stock_analysis(bot)
    elif page == "Recommendations":
        show_recommendations(bot)
    elif page == "Backtesting":
        show_backtesting(bot)
    elif page == "Portfolio":
        show_portfolio(bot)

def show_dashboard(bot):
    """Show main dashboard"""
    st.header("Market Overview")
    
    # Get market data
    with st.spinner("Loading market data..."):
        try:
            analysis_results = get_market_analysis(bot, bot.watchlist[:10])
            
            if not analysis_results:
                st.error("Unable to load market data")
                return
            
            # Market indices
            col1, col2, col3, col4 = st.columns(4)
            
            indices = analysis_results.get('market_indices', {})
            for i, (symbol, data) in enumerate(indices.items()):
                if i >= 4:
                    break
                    
                col = [col1, col2, col3, col4][i]
                
                with col:
                    change_color = "🟢" if data.get('change_percent', 0) >= 0 else "🔴"
                    st.metric(
                        label=f"{change_color} {data.get('name', symbol)}",
                        value=f"{data.get('current_value', 0):.2f}",
                        delta=f"{data.get('change_percent', 0):.2f}%"
                    )
            
            st.markdown("---")
            
            # Market summary
            summary = analysis_results.get('summary', {})
            
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                sentiment = summary.get('sentiment', 'Unknown')
                sentiment_color = "🟢" if sentiment == "Bullish" else "🔴" if sentiment == "Bearish" else "🟡"
                st.metric("Market Sentiment", f"{sentiment_color} {sentiment}")
            
            with col2:
                st.metric("Avg Technical Score", f"{summary.get('avg_technical_score', 0)}/100")
            
            with col3:
                st.metric("Buy Signals", summary.get('buy_signals', 0))
            
            with col4:
                st.metric("Sell Signals", summary.get('sell_signals', 0))
            
            # Recent analysis
            st.subheader("Recent Stock Analysis")
            
            analyses = analysis_results.get('stock_analyses', {})
            if analyses:
                df_data = []
                for symbol, analysis in analyses.items():
                    df_data.append({
                        'Symbol': symbol,
                        'Current Price': f"${analysis.current_price:.2f}",
                        'Signal': analysis.recommendation.signal.value,
                        'Confidence': f"{analysis.recommendation.confidence:.1%}",
                        'Technical Score': f"{analysis.technical_score:.1f}/100",
                        'Trend': analysis.trend_direction.replace('_', ' ').title()
                    })
                
                df = pd.DataFrame(df_data)
                
                # Style the dataframe
                def style_signal(val):
                    if 'BUY' in val:
                        return 'color: #28a745; font-weight: bold'
                    elif 'SELL' in val:
                        return 'color: #dc3545; font-weight: bold'
                    else:
                        return 'color: #ffc107; font-weight: bold'
                
                styled_df = df.style.applymap(style_signal, subset=['Signal'])
                st.dataframe(styled_df, use_container_width=True)
            
        except Exception as e:
            st.error(f"Error loading dashboard: {str(e)}")

def show_stock_analysis(bot):
    """Show individual stock analysis"""
    st.header("Stock Analysis")
    
    # Stock input
    col1, col2 = st.columns([3, 1])
    
    with col1:
        symbols_input = st.text_input(
            "Enter stock symbols (comma-separated)",
            value="AAPL,GOOGL,MSFT",
            help="Enter stock symbols separated by commas (e.g., AAPL,GOOGL,MSFT)"
        )
    
    with col2:
        analyze_button = st.button("Analyze", type="primary")
    
    if analyze_button and symbols_input:
        symbols = [s.strip().upper() for s in symbols_input.split(",") if s.strip()]
        
        if symbols:
            with st.spinner("Analyzing stocks..."):
                try:
                    analysis_results = get_market_analysis(bot, symbols)
                    
                    if analysis_results and analysis_results.get('stock_analyses'):
                        analyses = analysis_results['stock_analyses']
                        
                        for symbol, analysis in analyses.items():
                            with st.expander(f"📊 {symbol} Analysis", expanded=True):
                                col1, col2, col3 = st.columns(3)
                                
                                with col1:
                                    st.metric("Current Price", f"${analysis.current_price:.2f}")
                                    st.metric("Technical Score", f"{analysis.technical_score:.1f}/100")
                                
                                with col2:
                                    signal = analysis.recommendation.signal.value
                                    signal_color = "🟢" if "BUY" in signal else "🔴" if "SELL" in signal else "🟡"
                                    st.metric("Signal", f"{signal_color} {signal}")
                                    st.metric("Confidence", f"{analysis.recommendation.confidence:.1%}")
                                
                                with col3:
                                    st.metric("Target Price", f"${analysis.recommendation.target_price:.2f}")
                                    st.metric("Stop Loss", f"${analysis.recommendation.stop_loss:.2f}")
                                
                                # Reasoning
                                st.markdown("**Analysis Reasoning:**")
                                st.write(analysis.recommendation.reasoning)
                                
                                # Key indicators
                                st.markdown("**Key Technical Indicators:**")
                                indicators = analysis.key_indicators
                                
                                indicator_col1, indicator_col2, indicator_col3 = st.columns(3)
                                
                                with indicator_col1:
                                    st.write(f"RSI: {indicators.get('rsi', 0):.1f}")
                                    st.write(f"MACD: {indicators.get('macd', 0):.4f}")
                                
                                with indicator_col2:
                                    st.write(f"SMA 20: ${indicators.get('sma_20', 0):.2f}")
                                    st.write(f"SMA 50: ${indicators.get('sma_50', 0):.2f}")
                                
                                with indicator_col3:
                                    st.write(f"Support: ${analysis.support_level:.2f}")
                                    st.write(f"Resistance: ${analysis.resistance_level:.2f}")
                    else:
                        st.warning("No analysis data available for the provided symbols")
                        
                except Exception as e:
                    st.error(f"Error analyzing stocks: {str(e)}")

def show_recommendations(bot):
    """Show trading recommendations"""
    st.header("Trading Recommendations")
    
    col1, col2 = st.columns([4, 1])
    
    with col2:
        if st.button("Refresh Recommendations", type="primary"):
            st.cache_data.clear()
    
    with st.spinner("Generating recommendations..."):
        try:
            recommendations = get_recommendations(bot)
            
            if recommendations:
                st.success(f"Found {len(recommendations)} trading recommendations")
                
                for i, rec in enumerate(recommendations, 1):
                    with st.container():
                        # Header with signal
                        signal = rec['signal']
                        signal_emoji = "🟢" if "BUY" in signal else "🔴" if "SELL" in signal else "🟡"
                        
                        st.subheader(f"{signal_emoji} {i}. {rec['symbol']} - {signal}")
                        
                        # Metrics
                        col1, col2, col3, col4 = st.columns(4)
                        
                        with col1:
                            st.metric("Current Price", f"${rec['current_price']:.2f}")
                        
                        with col2:
                            st.metric("Target Price", f"${rec['target_price']:.2f}")
                        
                        with col3:
                            st.metric("Stop Loss", f"${rec['stop_loss']:.2f}")
                        
                        with col4:
                            st.metric("Confidence", f"{rec['confidence']:.1%}")
                        
                        # Additional details
                        col1, col2, col3 = st.columns(3)
                        
                        with col1:
                            st.write(f"**Position Size:** {rec['position_size']} shares")
                            st.write(f"**Risk Amount:** ${rec['risk_amount']:.2f}")
                        
                        with col2:
                            st.write(f"**Reward Amount:** ${rec['reward_amount']:.2f}")
                            st.write(f"**Position Score:** {rec['position_score']:.1f}/100")
                        
                        with col3:
                            risk_reward = rec['reward_amount'] / rec['risk_amount'] if rec['risk_amount'] > 0 else 0
                            st.write(f"**Risk/Reward Ratio:** {risk_reward:.2f}")
                        
                        # Reasoning
                        st.markdown("**Reasoning:**")
                        st.write(rec['reasoning'])
                        
                        st.markdown("---")
                
                # Disclaimer
                st.warning("""
                **Disclaimer:** These are algorithmic recommendations for educational purposes only. 
                Always conduct your own research and consider consulting with a financial advisor before making investment decisions.
                """)
                
            else:
                st.info("No trading recommendations available at this time.")
                
        except Exception as e:
            st.error(f"Error generating recommendations: {str(e)}")

def show_backtesting(bot):
    """Show backtesting interface"""
    st.header("Strategy Backtesting")
    
    # Backtesting parameters
    col1, col2 = st.columns(2)
    
    with col1:
        strategy = st.selectbox(
            "Select Strategy",
            list(bot.strategy_manager.strategies.keys())
        )
        
        symbols_input = st.text_input(
            "Symbols to test",
            value="AAPL,GOOGL,MSFT"
        )
    
    with col2:
        start_date = st.date_input(
            "Start Date",
            value=datetime(2023, 1, 1)
        )
        
        end_date = st.date_input(
            "End Date",
            value=datetime(2023, 12, 31)
        )
    
    if st.button("Run Backtest", type="primary"):
        symbols = [s.strip().upper() for s in symbols_input.split(",") if s.strip()]
        
        if symbols and strategy:
            with st.spinner(f"Running backtest for {strategy} strategy..."):
                try:
                    results = bot.run_strategy_backtest(
                        strategy,
                        symbols,
                        start_date.strftime("%Y-%m-%d"),
                        end_date.strftime("%Y-%m-%d")
                    )
                    
                    if results:
                        # Performance metrics
                        st.subheader("Backtest Results")
                        
                        col1, col2, col3, col4 = st.columns(4)
                        
                        with col1:
                            st.metric("Total Return", f"{results.total_return:.2f}%")
                            st.metric("Annualized Return", f"{results.annualized_return:.2f}%")
                        
                        with col2:
                            st.metric("Sharpe Ratio", f"{results.sharpe_ratio:.2f}")
                            st.metric("Volatility", f"{results.volatility:.2f}%")
                        
                        with col3:
                            st.metric("Max Drawdown", f"{results.max_drawdown:.2f}%")
                            st.metric("Win Rate", f"{results.win_rate:.1f}%")
                        
                        with col4:
                            st.metric("Total Trades", results.total_trades)
                            st.metric("Profit Factor", f"{results.profit_factor:.2f}")
                        
                        # Equity curve chart
                        if not results.equity_curve.empty:
                            st.subheader("Equity Curve")
                            
                            fig = go.Figure()
                            fig.add_trace(go.Scatter(
                                x=results.equity_curve.index,
                                y=results.equity_curve.values,
                                mode='lines',
                                name='Portfolio Value',
                                line=dict(color='#1f77b4', width=2)
                            ))
                            
                            fig.update_layout(
                                title=f"{strategy.title()} Strategy Performance",
                                xaxis_title="Date",
                                yaxis_title="Portfolio Value ($)",
                                hovermode='x unified'
                            )
                            
                            st.plotly_chart(fig, use_container_width=True)
                        
                        # Trade summary
                        if results.trades:
                            st.subheader("Trade Summary")
                            
                            trade_data = []
                            for trade in results.trades[-10:]:  # Show last 10 trades
                                trade_data.append({
                                    'Date': trade.timestamp.strftime("%Y-%m-%d"),
                                    'Symbol': trade.symbol,
                                    'Action': trade.action.upper(),
                                    'Quantity': trade.quantity,
                                    'Price': f"${trade.price:.2f}",
                                    'Strategy': trade.strategy
                                })
                            
                            if trade_data:
                                df = pd.DataFrame(trade_data)
                                st.dataframe(df, use_container_width=True)
                    
                except Exception as e:
                    st.error(f"Error running backtest: {str(e)}")

def show_portfolio(bot):
    """Show portfolio management interface"""
    st.header("Portfolio Management")
    
    # Portfolio metrics
    try:
        metrics = bot.portfolio.get_portfolio_metrics()
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Value", f"${metrics.total_value:,.2f}")
        
        with col2:
            st.metric("Cash", f"${metrics.total_cash:,.2f}")
        
        with col3:
            st.metric("Invested", f"${metrics.total_invested:,.2f}")
        
        with col4:
            pnl_color = "normal" if metrics.unrealized_pnl >= 0 else "inverse"
            st.metric(
                "Unrealized P&L", 
                f"${metrics.unrealized_pnl:,.2f}",
                delta=f"{metrics.unrealized_pnl_percent:.2f}%"
            )
        
        # Portfolio composition
        if bot.portfolio.positions:
            st.subheader("Current Positions")
            
            position_summary = bot.portfolio.get_position_summary()
            
            if not position_summary.empty:
                # Style the dataframe
                def style_pnl(val):
                    if isinstance(val, str) and '%' in val:
                        pnl_val = float(val.replace('%', ''))
                        return 'color: #28a745' if pnl_val >= 0 else 'color: #dc3545'
                    return ''
                
                styled_df = position_summary.style.applymap(style_pnl, subset=['PnL %'])
                st.dataframe(styled_df, use_container_width=True)
                
                # Portfolio allocation chart
                fig = px.pie(
                    values=position_summary['Position Value'],
                    names=position_summary['Symbol'],
                    title="Portfolio Allocation"
                )
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No positions in portfolio")
        
        # Risk metrics
        st.subheader("Risk Metrics")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Number of Positions", metrics.number_of_positions)
        
        with col2:
            st.metric("Largest Position", f"{metrics.largest_position_percent:.1f}%")
        
        with col3:
            st.metric("Risk Exposure", f"{metrics.risk_exposure:.1f}%")
        
        # Suggestions
        suggestions = bot.portfolio.suggest_position_adjustments()
        if suggestions:
            st.subheader("Risk Management Suggestions")
            for suggestion in suggestions:
                st.warning(f"⚠️ {suggestion}")
        
    except Exception as e:
        st.error(f"Error loading portfolio: {str(e)}")

if __name__ == "__main__":
    main()