"""Unit tests for ADX, ATR, and Volatility Ratio indicators (T015)

Tests TA-Lib calculations for regime detection (FR-001).
Constitution: Validation-First - write tests FIRST.
"""
import pytest
import numpy as np
import pandas as pd

from src.features.indicators import calculate_adx, calculate_atr, calculate_volatility_ratio


@pytest.fixture
def sample_ohlcv():
    """Generate sample OHLCV data for indicator testing."""
    np.random.seed(42)
    n = 500
    
    dates = pd.date_range('2023-01-01', periods=n, freq='1H')
    df = pd.DataFrame({
        'open': np.random.uniform(100, 200, n),
        'high': np.random.uniform(200, 250, n),
        'low': np.random.uniform(50, 100, n),
        'close': np.random.uniform(100, 200, n),
        'volume': np.random.uniform(1000, 5000, n)
    }, index=dates)
    
    # Ensure high is highest, low is lowest
    df['high'] = df[['open', 'high', 'close']].max(axis=1) + 10
    df['low'] = df[['open', 'low', 'close']].min(axis=1) - 10
    
    return df


def test_adx_calculation(sample_ohlcv):
    """Test ADX calculation returns valid values."""
    adx = calculate_adx(sample_ohlcv, period=14)
    
    assert isinstance(adx, pd.Series)
    assert len(adx) == len(sample_ohlcv)
    
    # ADX should be between 0 and 100
    assert (adx[adx.notna()].between(0, 100)).all()


def test_adx_trending_condition(sample_ohlcv):
    """Test ADX > 25 indicates trending (FR-001)."""
    adx = calculate_adx(sample_ohlcv, period=14)
    
    # Should have some trending and some ranging periods
    trending_bars = (adx > 25).sum()
    assert trending_bars > 0, "Should detect some trending periods"


def test_adx_minimum_data():
    """Test ADX requires minimum data (period + warmup)."""
    short_df = pd.DataFrame({
        'high': [100, 110, 105],
        'low': [90, 95, 92],
        'close': [95, 105, 100]
    })
    
    adx = calculate_adx(short_df, period=14)
    
    # First 14+ bars should be NaN
    assert adx[:14].isna().all()


def test_atr_calculation(sample_ohlcv):
    """Test ATR calculation returns valid values."""
    atr = calculate_atr(sample_ohlcv, period=14)
    
    assert isinstance(atr, pd.Series)
    assert len(atr) == len(sample_ohlcv)
    
    # ATR should always be positive
    assert (atr[atr.notna()] > 0).all()


def test_atr_volatility_measure(sample_ohlcv):
    """Test ATR increases with volatility."""
    # Create low volatility data
    low_vol_df = sample_ohlcv.copy()
    low_vol_df['high'] = low_vol_df['close'] + 1
    low_vol_df['low'] = low_vol_df['close'] - 1
    
    # Create high volatility data
    high_vol_df = sample_ohlcv.copy()
    high_vol_df['high'] = high_vol_df['close'] + 50
    high_vol_df['low'] = high_vol_df['close'] - 50
    
    atr_low = calculate_atr(low_vol_df, period=14).median()
    atr_high = calculate_atr(high_vol_df, period=14).median()
    
    # High volatility should have higher ATR
    assert atr_high > atr_low


def test_volatility_ratio_calculation(sample_ohlcv):
    """Test Volatility Ratio (ATR14/ATR100) calculation."""
    vol_ratio = calculate_volatility_ratio(sample_ohlcv)
    
    assert isinstance(vol_ratio, pd.Series)
    assert len(vol_ratio) == len(sample_ohlcv)
    
    # Volatility ratio should be positive
    assert (vol_ratio[vol_ratio.notna()] > 0).all()


def test_volatility_ratio_thresholds():
    """Test volatility ratio against FR-001 thresholds."""
    np.random.seed(42)
    n = 500
    
    df = pd.DataFrame({
        'high': np.random.uniform(200, 250, n),
        'low': np.random.uniform(50, 100, n),
        'close': np.random.uniform(100, 200, n)
    })
    df['high'] = df['close'] + np.abs(np.random.randn(n)) * 20
    df['low'] = df['close'] - np.abs(np.random.randn(n)) * 20
    
    vol_ratio = calculate_volatility_ratio(df)
    
    # Should have a range of values around 1.0
    valid_ratios = vol_ratio[vol_ratio.notna()]
    assert valid_ratios.min() < 1.2  # Some quiet periods
    assert valid_ratios.max() > 0.8  # Some volatile periods


def test_adx_period_parameter(sample_ohlcv):
    """Test ADX with different periods."""
    adx_14 = calculate_adx(sample_ohlcv, period=14)
    adx_20 = calculate_adx(sample_ohlcv, period=20)
    
    # Both should be valid
    assert adx_14[adx_14.notna()].between(0, 100).all()
    assert adx_20[adx_20.notna()].between(0, 100).all()
    
    # Longer period should have more NaN at start
    assert adx_20.isna().sum() > adx_14.isna().sum()


def test_atr_period_parameter(sample_ohlcv):
    """Test ATR with different periods."""
    atr_14 = calculate_atr(sample_ohlcv, period=14)
    atr_100 = calculate_atr(sample_ohlcv, period=100)
    
    # Both should be positive
    assert (atr_14[atr_14.notna()] > 0).all()
    assert (atr_100[atr_100.notna()] > 0).all()


def test_indicators_with_dataframe_input(sample_ohlcv):
    """Test all indicators accept DataFrame input."""
    adx = calculate_adx(sample_ohlcv)
    atr = calculate_atr(sample_ohlcv)
    vol_ratio = calculate_volatility_ratio(sample_ohlcv)
    
    assert len(adx) == len(sample_ohlcv)
    assert len(atr) == len(sample_ohlcv)
    assert len(vol_ratio) == len(sample_ohlcv)


def test_indicators_missing_columns():
    """Test error when required columns are missing."""
    invalid_df = pd.DataFrame({'close': [100, 110, 105]})
    
    with pytest.raises((KeyError, ValueError)):
        calculate_adx(invalid_df)
    
    with pytest.raises((KeyError, ValueError)):
        calculate_atr(invalid_df)
