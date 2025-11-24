#!/usr/bin/env python
"""Download historical market data for ML training"""
import argparse
import logging
from pathlib import Path
from datetime import datetime
import yfinance as yf
import pandas as pd

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

ASSETS = {
    "BTC-USD": {"start": "2021-01-01", "end": "2024-01-01"},
    "ETH-USD": {"start": "2021-01-01", "end": "2024-01-01"},
    "SPY": {"start": "2021-01-01", "end": "2024-01-01"},
}

def download_asset(symbol: str, start: str, end: str, output_dir: Path):
    """Download and save one asset"""
    logger.info(f"Downloading {symbol} from {start} to {end}...")
    
    try:
        # Note: yfinance free tier limits hourly data to last 730 days - using daily for now
        df = yf.download(symbol, start=start, end=end, interval="1d", progress=False, auto_adjust=True)
        
        # Validate
        if df.empty:
            logger.error(f"  ❌ No data returned for {symbol}")
            return False
        
        # Standardize columns (yfinance returns multiindex sometimes)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df.columns = [c.lower() for c in df.columns]
        df = df[['open', 'high', 'low', 'close', 'volume']]
        
        # Save
        symbol_dir = output_dir / symbol.replace("-", "_")
        symbol_dir.mkdir(parents=True, exist_ok=True)
        filepath = symbol_dir / f"ohlcv_{start}_{end}.parquet"
        df.to_parquet(filepath)
        
        logger.info(f"  ✅ Saved {len(df)} bars to {filepath}")
        return True
        
    except Exception as e:
        logger.error(f"  ❌ Error: {e}")
        return False

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="data", help="Output directory")
    args = parser.parse_args()
    
    output_dir = Path(args.output_dir)
    output_dir.mkdir(exist_ok=True)
    
    success_count = 0
    for symbol, config in ASSETS.items():
        if download_asset(symbol, config["start"], config["end"], output_dir):
            success_count += 1
    
    logger.info(f"\n✅ Downloaded {success_count}/{len(ASSETS)} assets")

if __name__ == "__main__":
    main()
