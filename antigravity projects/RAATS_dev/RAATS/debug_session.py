"""Debug Session

Runs the RAATS engine with DEBUG logging enabled.
Useful for inspecting regime transitions and signal generation logic.
"""
import logging
import pandas as pd
import numpy as np
from src.config.logging_config import setup_logging
from src.execution.engine import TradingEngine

def generate_debug_data(n=500):
    """Generate synthetic data with clear regime changes."""
    dates = pd.date_range('2023-01-01', periods=n, freq='1h', tz='UTC')
    
    # 1. Quiet Trend (Low Vol, Strong Trend)
    trend1 = np.linspace(100, 150, 200)
    noise1 = np.random.randn(200) * 0.2
    close1 = trend1 + noise1
    
    # 2. Volatile Trend (High Vol, Strong Trend)
    trend2 = np.linspace(150, 200, 150)
    noise2 = np.random.randn(150) * 2.0
    close2 = trend2 + noise2
    
    # 3. Range (Mean Reverting)
    trend3 = np.ones(150) * 200
    noise3 = np.sin(np.linspace(0, 20, 150)) * 5 + np.random.randn(150) * 0.5
    close3 = trend3 + noise3
    
    close = np.concatenate([close1, close2, close3])
    
    df = pd.DataFrame({
        'open': close - 0.5,
        'high': close + 1.0,
        'low': close - 1.0,
        'close': close,
        'volume': 1000.0
    }, index=dates)
    
    return df

def main():
    # 1. Setup Logging
    logger = setup_logging(logging.DEBUG, "raats_debug.log")
    logger.info("Starting Debug Session...")
    
    # 2. Generate Data
    logger.info("Generating synthetic data...")
    df = generate_debug_data(500)
    
    # 3. Initialize Engine
    logger.info("Initializing Trading Engine...")
    engine = TradingEngine(warm_up_bars=100) # Short warm-up for debug
    
    # 4. Run Simulation
    logger.info("Running simulation...")
    for i in range(100, len(df)):
        # Feed data bar by bar
        current_data = df.iloc[:i+1]
        signal = engine.process_bar(current_data)
        
        if signal:
            # Signal details are already logged by the engine at INFO level
            pass
            
    logger.info("Debug Session Complete. Check raats_debug.log for details.")
    print("Debug Session Complete. Check raats_debug.log for details.")

if __name__ == "__main__":
    main()
