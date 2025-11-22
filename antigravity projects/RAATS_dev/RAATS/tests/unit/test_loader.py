"""Unit tests for OHLCV data loader (T012)

Tests Parquet loading, schema validation, and date filtering.
"""
import pytest
import pandas as pd
import numpy as np
from pathlib import Path
import tempfile
import shutil

from src.data.loader import OHLCVLoader, load_ohlcv


@pytest.fixture
def temp_data_dir(tmp_path):
    """Create temporary data directory with sample Parquet files."""
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    
    # Create BTC-USD directory
    btc_dir = data_dir / "BTC-USD"
    btc_dir.mkdir()
    
    # Generate sample OHLCV data
    dates = pd.date_range('2023-01-01', periods=1000, freq='1H', tz='UTC')
    df = pd.DataFrame({
        'open': np.random.uniform(20000, 25000, 1000),
        'high': np.random.uniform(25000, 26000, 1000),
        'low': np.random.uniform(19000, 20000, 1000),
        'close': np.random.uniform(20000, 25000, 1000),
        'volume': np.random.uniform(100, 1000, 1000)
    }, index=dates)
    
    # Save as Parquet
    df.to_parquet(btc_dir / "1h.parquet", engine='pyarrow')
    
    yield data_dir
    

def test_loader_initialization(temp_data_dir):
    """Test OHLCVLoader initialization."""
    loader = OHLCVLoader(data_dir=str(temp_data_dir))
    assert loader.data_dir == temp_data_dir
    assert loader.REQUIRED_COLUMNS == ['open', 'high', 'low', 'close', 'volume']


def test_load_valid_data(temp_data_dir):
    """Test loading valid OHLCV data."""
    loader = OHLCVLoader(data_dir=str(temp_data_dir))
    df = loader.load('BTC-USD', timeframe='1h')
    
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 1000
    assert list(df.columns) == ['open', 'high', 'low', 'close', 'volume']
    assert isinstance(df.index, pd.DatetimeIndex)
    assert df.index.tz.zone == 'UTC'


def test_load_missing_file():
    """Test error when Parquet file doesn't exist."""
    loader = OHLCVLoader(data_dir="nonexistent")
    
    with pytest.raises(FileNotFoundError, match="Parquet file not found"):
        loader.load('INVALID', timeframe='1h')


def test_load_with_date_filtering(temp_data_dir):
    """Test date range filtering."""
    loader = OHLCVLoader(data_dir=str(temp_data_dir))
    
    # Load with date filter
    df = loader.load('BTC-USD', start_date='2023-01-15', end_date='2023-01-20')
    
    assert len(df) < 1000  # Should be filtered
    assert df.index.min() >= pd.Timestamp('2023-01-15', tz='UTC')
    assert df.index.max() <= pd.Timestamp('2023-01-20', tz='UTC')


def test_schema_validation_missing_columns(temp_data_dir):
    """Test error when required columns are missing."""
    # Create invalid data (missing 'volume')
    invalid_dir = temp_data_dir / "INVALID"
    invalid_dir.mkdir()
    
    dates = pd.date_range('2023-01-01', periods=100, freq='1H', tz='UTC')
    df = pd.DataFrame({
        'open': np.random.uniform(100, 200, 100),
        'high': np.random.uniform(200, 300, 100),
        'low': np.random.uniform(50, 100, 100),
        'close': np.random.uniform(100, 200, 100),
        # Missing 'volume'
    }, index=dates)
    
    df.to_parquet(invalid_dir / "1h.parquet")
    
    loader = OHLCVLoader(data_dir=str(temp_data_dir))
    
    with pytest.raises(ValueError, match="Missing required columns"):
        loader.load('INVALID', timeframe='1h')


def test_schema_validation_nan_values(temp_data_dir):
    """Test error when NaN values present in OHLC."""
    # Create data with NaN
    nan_dir = temp_data_dir / "NAN-TEST"
    nan_dir.mkdir()
    
    dates = pd.date_range('2023-01-01', periods=100, freq='1H', tz='UTC')
    df = pd.DataFrame({
        'open': np.random.uniform(100, 200, 100),
        'high': np.random.uniform(200, 300, 100),
        'low': np.random.uniform(50, 100, 100),
        'close': [np.nan] * 10 + list(np.random.uniform(100, 200, 90)),  # NaN in first 10
        'volume': np.random.uniform(100, 1000, 100)
    }, index=dates)
    
    df.to_parquet(nan_dir / "1h.parquet")
    
    loader = OHLCVLoader(data_dir=str(temp_data_dir))
    
    with pytest.raises(ValueError, match="NaN values found"):
        loader.load('NAN-TEST', timeframe='1h')


def test_timezone_conversion(temp_data_dir):
    """Test timezone handling (always converts to UTC)."""
    loader = OHLCVLoader(data_dir=str(temp_data_dir))
    df = loader.load('BTC-USD')
    
    assert df.index.tz.zone == 'UTC'


def test_convenience_function(temp_data_dir):
    """Test load_ohlcv() convenience function."""
    # Test direct file path
    file_path = temp_data_dir / "BTC-USD" / "1h.parquet"
    df = load_ohlcv(str(file_path))
    
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 1000
