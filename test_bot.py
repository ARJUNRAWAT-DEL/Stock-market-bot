from main import StockMarketBot

print('Testing bot initialization...')
bot = StockMarketBot()
print('✓ Bot initialized successfully!')

# Test a simple analysis
print('\nTesting basic functionality...')
try:
    analysis = bot.analyze_market(['AAPL'])
    if analysis:
        print('✓ Market analysis working!')
    else:
        print('⚠ Analysis returned empty (might be market hours or network issue)')
except Exception as e:
    print(f'⚠ Analysis test failed: {str(e)}')

print('\nBot test completed!')