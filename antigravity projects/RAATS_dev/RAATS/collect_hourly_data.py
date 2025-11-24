#!/usr/bin/env python
"""Download hourly market data (Binance + yfinance) - Phase 1 Upgrade"""
import pandas as pd
from binance.client import Client
import yfinance as yf
from pathlib import Path
from datetime import datetime, timedelta
import time

def get_binance_data(symbol, start_date, output_path):
    """Download hourly data from Binance (Free, Public)"""
    print(f"Downloading {symbol} from Binance...")
    client = Client() # Public access
    
    # Download
    klines = client.get_historical_klines(
        symbol, 
        Client.KLINE_INTERVAL_1HOUR, 
        start_date
    )
    
    # Process
    df = pd.DataFrame(klines, columns=[
        'timestamp', 'open', 'high', 'low', 'close', 'volume',
        'close_time', 'quote_volume', 'trades', 
        'taker_buy_base', 'taker_buy_quote', 'ignore'
    ])
    
    # Convert types
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    for col in ['open', 'high', 'low', 'close', 'volume']:
        df[col] = df[col].astype(float)
    
    # Select columns
    df = df[['timestamp', 'open', 'high', 'low', 'close', 'volume']]
    df.set_index('timestamp', inplace=True)
    
    # Save
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(output_path)
    print(f"  ✅ Saved {len(df)} hourly bars to {output_path}")
    return df

def get_yfinance_data(symbol, output_path):
    """Download hourly data from yfinance (Last 730 days limit)"""
    print(f"Downloading {symbol} from yfinance (Hourly)...")
    
    # Calculate start date (729 days ago to be safe)
    start_date = (datetime.now() - timedelta(days=729)).strftime('%Y-%m-%d')
    
    try:
        df = yf.download(
            symbol, 
            start=start_date, 
            interval="1h", 
            progress=False,
            auto_adjust=True
        )
        
        if df.empty:
            print(f"  ❌ No data found for {symbol}")
            return None
            
        # Handle MultiIndex if present
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
            
        # Standardize
        df.columns = [c.lower() for c in df.columns]
        df = df[['open', 'high', 'low', 'close', 'volume']]
        
        # Save
        output_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(output_path)
        print(f"  ✅ Saved {len(df)} hourly bars to {output_path}")
        return df
        
    except Exception as e:
        print(f"  ❌ Error downloading {symbol}: {e}")
        return None

def main():
    print("Phase 1 Upgrade: Collecting Hourly Data")
    print("-" * 60)
    
    # 1. Crypto (Binance) - Full History since 2021
    get_binance_data(
        "BTCUSDT", 
        "1 Jan, 2021", 
        Path("data/BTC_USD/ohlcv_hourly.parquet")
    )
    
    get_binance_data(
        "ETHUSDT", 
        "1 Jan, 2021", 
        Path("data/ETH_USD/ohlcv_hourly.parquet")
    )
    
    # 2. Stocks (yfinance) - Last ~2 years (API limit)
    get_yfinance_data(
        "SPY", 
        Path("data/SPY/ohlcv_hourly.parquet")
    )
    
    print("-" * 60)
    print("[SUCCESS] Hourly data collection complete")

if __name__ == "__main__":
    main()
