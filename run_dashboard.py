"""
Run the Streamlit dashboard
Usage: python run_dashboard.py
"""
import subprocess
import sys
import os

def run_dashboard():
    """Run the Streamlit dashboard"""
    dashboard_path = os.path.join(os.path.dirname(__file__), "dashboard", "streamlit_app.py")
    
    try:
        print("Starting Stock Market AI Trading Bot Dashboard...")
        print("Dashboard will open in your browser at http://localhost:8501")
        print("Press Ctrl+C to stop the dashboard")
        
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", dashboard_path,
            "--server.port", "8501",
            "--server.address", "localhost"
        ])
        
    except KeyboardInterrupt:
        print("\nDashboard stopped.")
    except Exception as e:
        print(f"Error running dashboard: {str(e)}")

if __name__ == "__main__":
    run_dashboard()