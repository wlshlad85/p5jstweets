"""
Run Trading Engine in Staging Mode.

This script initializes the TradingEngine with ML enabled and runs it
on a loop, processing new data as it arrives (simulated or real).
"""
import time
import logging
import pandas as pd
from pathlib import Path
from src.execution.engine import TradingEngine
from src.ml.logging_config import setup_logging

def main():
    # Setup logging
    logger = setup_logging(name="RAATS.Staging")
    logger.info("Starting RAATS Trading Engine in STAGING mode")
    
    try:
        # Initialize Engine with ML enabled
        engine = TradingEngine(
            warm_up_bars=300,
            account_balance=100000.0, # Paper trading balance
            use_ml=True
        )
        
        logger.info("Engine initialized successfully")
        
        # TODO: Connect to live data feed or simulation loop
        # For now, we will just keep the process alive or run a demo loop
        # In a real scenario, this would subscribe to a websocket or poll an API
        
        logger.info("Entering main loop (Press Ctrl+C to stop)")
        while True:
            # Placeholder for main loop
            time.sleep(1)
            
    except KeyboardInterrupt:
        logger.info("Stopping engine...")
    except Exception as e:
        logger.exception(f"Engine crashed: {e}")
        raise

if __name__ == "__main__":
    main()
