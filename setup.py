"""
Setup and Installation Script for Stock Market AI Trading Bot
"""
import subprocess
import sys
import os
from pathlib import Path

def install_requirements():
    """Install required packages"""
    print("Installing required packages...")
    
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", "requirements.txt"
        ])
        print("✓ All packages installed successfully!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ Error installing packages: {e}")
        return False

def create_env_file():
    """Create .env file from example"""
    env_example = Path(".env.example")
    env_file = Path(".env")
    
    if env_example.exists() and not env_file.exists():
        try:
            content = env_example.read_text()
            env_file.write_text(content)
            print("✓ Created .env file from example")
            print("  Please edit .env file with your API keys and configuration")
            return True
        except Exception as e:
            print(f"✗ Error creating .env file: {e}")
            return False
    elif env_file.exists():
        print("✓ .env file already exists")
        return True
    else:
        print("✗ .env.example file not found")
        return False

def create_logs_directory():
    """Create logs directory"""
    logs_dir = Path("logs")
    try:
        logs_dir.mkdir(exist_ok=True)
        print("✓ Created logs directory")
        return True
    except Exception as e:
        print(f"✗ Error creating logs directory: {e}")
        return False

def test_installation():
    """Test if installation is working"""
    print("Testing installation...")
    
    try:
        # Test imports
        import yfinance
        import pandas
        import numpy
        import streamlit
        
        print("✓ All core packages imported successfully")
        
        # Test basic functionality
        from data.data_collector import StockDataCollector
        collector = StockDataCollector()
        
        # Test with a simple stock
        test_data = collector.fetch_stock_data('AAPL', period='5d')
        if not test_data.empty:
            print("✓ Data collection working")
        else:
            print("⚠ Data collection test returned empty data (might be market hours)")
        
        return True
        
    except ImportError as e:
        print(f"✗ Import error: {e}")
        return False
    except Exception as e:
        print(f"✗ Test error: {e}")
        return False

def main():
    """Main setup function"""
    print("=" * 60)
    print("STOCK MARKET AI TRADING BOT - SETUP")
    print("=" * 60)
    
    success = True
    
    # Install requirements
    if not install_requirements():
        success = False
    
    # Create .env file
    if not create_env_file():
        success = False
    
    # Create logs directory
    if not create_logs_directory():
        success = False
    
    # Test installation
    if success and not test_installation():
        success = False
    
    print("\n" + "=" * 60)
    
    if success:
        print("🎉 SETUP COMPLETED SUCCESSFULLY!")
        print("\nNext steps:")
        print("1. Edit the .env file with your API keys (optional)")
        print("2. Run the bot: python main.py")
        print("3. Or run the dashboard: python run_dashboard.py")
        print("4. Or see examples: python examples.py")
        print("\nFor help, check the README.md file")
    else:
        print("❌ SETUP ENCOUNTERED ERRORS")
        print("Please fix the errors above and run setup again")
    
    print("=" * 60)

if __name__ == "__main__":
    main()