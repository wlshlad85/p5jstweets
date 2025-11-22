"""RAATS Data Loading Module

Handles OHLCV data loading from Parquet files with schema validation.
"""
from pathlib import Path
from typing import Optional
import pandas as pd
import pyarrow.parquet as pq


class OHLCVLoader:
    """Load and validate OHLCV data from Parquet files."""
    
    REQUIRED_COLUMNS = ['open', 'high', 'low', 'close', 'volume']
    
    def __init__(self, data_dir: str = "data"):
        """Initialize loader with data directory path.
        
        Args:
            data_dir: Root directory containing Parquet files
        """
        self.data_dir = Path(data_dir)
        
    def load(
        self,
        symbol: str,
        timeframe: str = "1h",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """Load OHLCV data for a symbol.
        
        Args:
            symbol: Trading pair (e.g., 'BTC-USD')
            timeframe: Timeframe (e.g., '1h', '4h', '1d')
            start_date: ISO format date string (e.g., '2023-01-01')
            end_date: ISO format date string (e.g., '2023-12-31')
            
        Returns:
            DataFrame with DatetimeIndex and OHLCV columns
            
        Raises:
            FileNotFoundError: If Parquet file doesn't exist
            ValueError: If data schema is invalid
        """
        file_path = self.data_dir / symbol / f"{timeframe}.parquet"
        
        if not file_path.exists():
            raise FileNotFoundError(
                f"Parquet file not found: {file_path}\n"
                f"Expected structure: {self.data_dir}/{{symbol}}/{{timeframe}}.parquet"
            )
        
        # Load with PyArrow for better performance
        df = pd.read_parquet(file_path, engine='pyarrow')
        
        # Validate schema
        self._validate_schema(df, symbol)
        
        # Ensure index is datetime
        if not isinstance(df.index, pd.DatetimeIndex):
            if 'timestamp' in df.columns:
                df = df.set_index('timestamp')
            else:
                raise ValueError(
                    f"No datetime index or 'timestamp' column found in {file_path}"
                )
        
        # Convert to UTC if not already
        if df.index.tz is None:
            df.index = df.index.tz_localize('UTC')
        elif df.index.tz != 'UTC':
            df.index = df.index.tz_convert('UTC')
            
        # Filter by date range if specified
        if start_date:
            df = df[df.index >= pd.Timestamp(start_date, tz='UTC')]
        if end_date:
            df = df[df.index <= pd.Timestamp(end_date, tz='UTC')]
            
        # Sort by index
        df = df.sort_index()
        
        return df
    
    def _validate_schema(self, df: pd.DataFrame, symbol: str) -> None:
        """Validate that DataFrame has required OHLCV columns.
        
        Args:
            df: DataFrame to validate
            symbol: Symbol name (for error messages)
            
        Raises:
            ValueError: If required columns are missing
        """
        missing = set(self.REQUIRED_COLUMNS) - set(df.columns)
        if missing:
            raise ValueError(
                f"Missing required columns for {symbol}: {missing}\n"
                f"Required: {self.REQUIRED_COLUMNS}\n"
                f"Found: {list(df.columns)}"
            )
        
        # Check for NaN in OHLC (volume can be 0)
        ohlc_cols = ['open', 'high', 'low', 'close']
        nan_counts = df[ohlc_cols].isna().sum()
        if nan_counts.any():
            raise ValueError(
                f"NaN values found in OHLC data for {symbol}:\n{nan_counts[nan_counts > 0]}"
            )


def load_ohlcv(file_path: str, **kwargs) -> pd.DataFrame:
    """Convenience function to load OHLCV data.
    
    Args:
        file_path: Path to Parquet file or symbol name
        **kwargs: Additional arguments passed to OHLCVLoader.load()
        
    Returns:
        DataFrame with OHLCV data
    """
    if '/' in file_path or '\\' in file_path:
        # Direct file path
        return pd.read_parquet(file_path, engine='pyarrow')
    else:
        # Symbol name
        loader = OHLCVLoader()
        return loader.load(file_path, **kwargs)
