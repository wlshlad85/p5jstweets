"""Market Data Downloader Module

Handles downloading historical market data from external sources (yfinance).
"""
import yfinance as yf
import pandas as pd
from pathlib import Path
from typing import Optional, Union

class MarketDataDownloader:
    """Download and save market data."""
    
    def __init__(self, data_dir: str = "data"):
        """Initialize downloader.
        
        Args:
            data_dir: Directory to save downloaded data
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
    def download_data(
        self,
        symbol: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        interval: str = "1h"
    ) -> pd.DataFrame:
        """Download data from yfinance and save to Parquet.
        
        Args:
            symbol: Ticker symbol (e.g., 'BTC-USD')
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            interval: Data interval ('1h', '1d', etc.)
            
        Returns:
            DataFrame with downloaded data
        """
        print(f"Downloading {symbol} data from yfinance...")
        
        # Map interval to yfinance format if needed, but 1h is standard
        ticker = yf.Ticker(symbol)
        
        # Download data
        # period="max" if dates not provided, else use dates
        if start_date and end_date:
            df = ticker.history(start=start_date, end=end_date, interval=interval)
        else:
            df = ticker.history(period="2y", interval=interval)
            
        if df.empty:
            raise ValueError(f"No data found for {symbol}")
            
        # Standardize columns
        df.columns = [c.lower() for c in df.columns]
        
        # Ensure UTC timezone
        if df.index.tz is None:
            df.index = df.index.tz_localize('UTC')
        else:
            df.index = df.index.tz_convert('UTC')
            
        # Save to disk
        symbol_dir = self.data_dir / symbol
        symbol_dir.mkdir(exist_ok=True)
        
        file_path = symbol_dir / f"{interval}.parquet"
        df.to_parquet(file_path)
        print(f"Saved {len(df)} bars to {file_path}")
        
        return df
