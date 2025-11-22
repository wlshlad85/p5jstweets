"""Unit tests for data preprocessor (T013)

Tests forward-fill, gap validation, and quality reporting per FR-013.
"""
import pytest
import pandas as pd
import numpy as np

from src.data.preprocessor import DataPreprocessor


@pytest.fixture
def clean_data():
    """Generate clean OHLCV data without gaps."""
    dates = pd.date_range('2023-01-01', periods=500, freq='1H', tz='UTC')
    return pd.DataFrame({
        'open': np.random.uniform(100, 200, 500),
        'high': np.random.uniform(200, 300, 500),
        'low': np.random.uniform(50, 100, 500),
        'close': np.random.uniform(100, 200, 500),
        'volume': np.random.uniform(1000, 5000, 500)
    }, index=dates)


@pytest.fixture
def data_with_small_gaps():
    """Generate data with small gaps (≤3 bars)."""
    dates = pd.date_range('2023-01-01', periods=500, freq='1H', tz='UTC')
    df = pd.DataFrame({
        'open': np.random.uniform(100, 200, 500),
        'high': np.random.uniform(200, 300, 500),
        'low': np.random.uniform(50, 100, 500),
        'close': np.random.uniform(100, 200, 500),
        'volume': np.random.uniform(1000, 5000, 500)
    }, index=dates)
    
    # Create small gaps (3 bars)
    df.loc[df.index[10:13], 'close'] = np.nan
    df.loc[df.index[50:53], 'close'] = np.nan
    
    return df


@pytest.fixture
def data_with_large_gaps():
    """Generate data with large gaps (>10 bars in window)."""
    dates = pd.date_range('2023-01-01', periods=500, freq='1H', tz='UTC')
    df = pd.DataFrame({
        'open': np.random.uniform(100, 200, 500),
        'high': np.random.uniform(200, 300, 500),
        'low': np.random.uniform(50, 100, 500),
        'close': np.random.uniform(100, 200, 500),
        'volume': np.random.uniform(1000, 5000, 500)
    }, index=dates)
    
    # Create large gap (15 bars - exceeds 10% of 100-bar window)
    df.loc[df.index[100:115], 'close'] = np.nan
    
    return df


def test_preprocessor_initialization():
    """Test DataPreprocessor initialization with default parameters."""
    preprocessor = DataPreprocessor()
    
    assert preprocessor.forward_fill_limit == 3
    assert preprocessor.gap_threshold == 0.10
    assert preprocessor.window_size == 100


def test_preprocessor_custom_parameters():
    """Test DataPreprocessor with custom parameters."""
    preprocessor = DataPreprocessor(
        forward_fill_limit=5,
        gap_threshold=0.15,
        window_size=200
    )
    
    assert preprocessor.forward_fill_limit == 5
    assert preprocessor.gap_threshold == 0.15
    assert preprocessor.window_size == 200


def test_process_clean_data(clean_data):
    """Test processing data without gaps."""
    preprocessor = DataPreprocessor()
    df_processed, report = preprocessor.process(clean_data)
    
    assert len(df_processed) == 500
    assert report['gaps_filled'] == 0
    assert report['validation_passed'] is True
    assert report['total_dropped'] == 0


def test_forward_fill_small_gaps(data_with_small_gaps):
    """Test forward-filling gaps within limit (FR-013: ≤3 bars)."""
    preprocessor = DataPreprocessor(forward_fill_limit=3)
    df_processed, report = preprocessor.process(data_with_small_gaps)
    
    # Should fill 6 total gaps (2 gaps of 3 bars each)
    assert report['gaps_filled'] == 6
    assert report['gaps_remaining'] == 0
    assert report['validation_passed'] is True
    
    # No NaN should remain
    assert df_processed

['close'].isna().sum() == 0


def test_reject_large_gaps(data_with_large_gaps):
    """Test rejection when >10% missing in 100-bar window (FR-013)."""
    preprocessor = DataPreprocessor(
        forward_fill_limit=3,
        gap_threshold=0.10,
        window_size=100
    )
    
    # Should raise ValueError due to >10% missing
    with pytest.raises(ValueError, match="Data quality validation failed"):
        preprocessor.process(data_with_large_gaps)


def test_max_consecutive_gap_tracking(data_with_small_gaps):
    """Test tracking of maximum consecutive gap size."""
    preprocessor = DataPreprocessor()
    _, report = preprocessor.process(data_with_small_gaps)
    
    assert report['max_consecutive_gap'] == 3


def test_quality_report_structure(clean_data):
    """Test quality report contains all expected fields."""
    preprocessor = DataPreprocessor()
    _, report = preprocessor.process(clean_data)
    
    expected_fields = [
        'original_bars',
        'gaps_filled',
        'gaps_remaining',
        'max_consecutive_gap',
        'validation_passed',
        'rejected_windows',
        'final_bars',
        'total_dropped'
    ]
    
    for field in expected_fields:
        assert field in report


def test_validate_completeness_pass(clean_data):
    """Test completeness validation on clean data."""
    preprocessor = DataPreprocessor()
    
    assert preprocessor.validate_completeness(clean_data) is True


def test_validate_completeness_fail(data_with_large_gaps):
    """Test completeness validation fails on large gaps."""
    preprocessor = DataPreprocessor()
    
    assert preprocessor.validate_completeness(data_with_large_gaps) is False


def test_forward_fill_limit_zero():
    """Test no forward-filling when limit is 0."""
    dates = pd.date_range('2023-01-01', periods=100, freq='1H', tz='UTC')
    df = pd.DataFrame({
        'open': np.random.uniform(100, 200, 100),
        'high': np.random.uniform(200, 300, 100),
        'low': np.random.uniform(50, 100, 100),
        'close': np.random.uniform(100, 200, 100),
        'volume': np.random.uniform(1000, 5000, 100)
    }, index=dates)
    
    # Add gap
    df.loc[df.index[10], 'close'] = np.nan
    
    preprocessor = DataPreprocessor(forward_fill_limit=0)
    df_processed, report = preprocessor.process(df)
    
    # Should drop the NaN row instead of filling
    assert report['gaps_filled'] == 0
    assert report['total_dropped'] == 1
    assert len(df_processed) == 99


def test_gap_threshold_custom():
    """Test custom gap threshold (e.g., 20% instead of 10%)."""
    dates = pd.date_range('2023-01-01', periods=200, freq='1H', tz='UTC')
    df = pd.DataFrame({
        'open': np.random.uniform(100, 200, 200),
        'high': np.random.uniform(200, 300, 200),
        'low': np.random.uniform(50, 100, 200),
        'close': np.random.uniform(100, 200, 200),
        'volume': np.random.uniform(1000, 5000, 200)
    }, index=dates)
    
    # Create 15% gap in 100-bar window (should fail with 10% threshold)
    df.loc[df.index[50:65], 'close'] = np.nan
    
    # With 20% threshold, should pass
    preprocessor = DataPreprocessor(gap_threshold=0.20)
    df_processed, report = preprocessor.process(df)
    
    assert report['validation_passed'] is True
