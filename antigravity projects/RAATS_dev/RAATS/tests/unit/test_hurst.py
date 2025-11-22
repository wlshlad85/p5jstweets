"""Unit tests for Hurst Exponent calculation (T014)

Tests R/S method for trending, mean-reverting, and random walk series.
Constitution: Validation-First - write tests FIRST, ensure they FAIL.
"""
import pytest
import numpy as np
import pandas as pd

from src.features.hurst import calculate_hurst_exponent


@pytest.fixture
def random_walk_series():
    """Generate random walk series (H ≈ 0.5)."""
    np.random.seed(42)
    return np.cumsum(np.random.randn(1000))


@pytest.fixture
def trending_series():
    """Generate trending series (H > 0.6)."""
    np.random.seed(42)
    # Add strong trend component
    trend = np.arange(1000) * 0.1
    noise = np.random.randn(1000) * 5
    return trend + noise


@pytest.fixture
def mean_reverting_series():
    """Generate mean-reverting series (H < 0.4)."""
    np.random.seed(42)
    # Oscillating around mean
    return np.sin(np.arange(1000) * 0.1) * 50 + np.random.randn(1000) * 10


def test_hurst_random_walk(random_walk_series):
    """Test Hurst Exponent on random walk (should be ≈ 0.5)."""
    h = calculate_hurst_exponent(random_walk_series, window=300)
    
    # Random walk should have H close to 0.5 (±0.1 tolerance)
    assert 0.4 <= h <= 0.6, f"Expected H ≈ 0.5 for random walk, got {h:.3f}"


def test_hurst_trending_series(trending_series):
    """Test Hurst Exponent on trending series (should be > 0.6)."""
    h = calculate_hurst_exponent(trending_series, window=300)
    
    # Trending series should have H > 0.6 (persistent)
    assert h > 0.6, f"Expected H > 0.6 for trending series, got {h:.3f}"


def test_hurst_mean_reverting_series(mean_reverting_series):
    """Test Hurst Exponent on mean-reverting series (should be < 0.4)."""
    h = calculate_hurst_exponent(mean_reverting_series, window=300)
    
    # Mean-reverting series should have H < 0.4 (anti-persistent)
    assert h < 0.4, f"Expected H < 0.4 for mean-reverting series, got {h:.3f}"


def test_hurst_minimum_data_requirement():
    """Test that Hurst calculation requires minimum data."""
    short_series = np.random.randn(50)  # Too short for 100-bar window
    
    with pytest.raises(ValueError, match="Insufficient data"):
        calculate_hurst_exponent(short_series, window=100)


def test_hurst_window_sizes():
    """Test different window sizes (FR-001: 100-300 bars)."""
    series = np.random.randn(500)
    
    # Test with 100-bar window
    h_100 = calculate_hurst_exponent(series, window=100)
    assert 0 <= h_100 <= 1
    
    # Test with 200-bar window
    h_200 = calculate_hurst_exponent(series, window=200)
    assert 0 <= h_100 <= 1
    
    # Test with 300-bar window
    h_300 = calculate_hurst_exponent(series, window=300)
    assert 0 <= h_300 <= 1


def test_hurst_pandas_series_input():
    """Test Hurst calculation accepts pandas Series."""
    dates = pd.date_range('2023-01-01', periods=500, freq='1H')
    series = pd.Series(np.cumsum(np.random.randn(500)), index=dates)
    
    h = calculate_hurst_exponent(series, window=300)
    assert isinstance(h, (float, np.floating))
    assert 0 <= h <= 1


def test_hurst_return_type():
    """Test that Hurst Exponent returns float."""
    series = np.random.randn(500)
    h = calculate_hurst_exponent(series, window=300)
    
    assert isinstance(h, (float, np.floating))


def test_hurst_bounds():
    """Test that Hurst Exponent is always between 0 and 1."""
    # Test with various series
    for seed in range(10):
        np.random.seed(seed)
        series = np.cumsum(np.random.randn(500))
        h = calculate_hurst_exponent(series, window=300)
        
        assert 0 <= h <= 1, f"Hurst {h:.3f} out of bounds [0, 1]"


def test_hurst_deterministic():
    """Test that Hurst calculation is deterministic (same input → same output)."""
    np.random.seed(42)
    series = np.cumsum(np.random.randn(500))
    
    h1 = calculate_hurst_exponent(series, window=300)
    h2 = calculate_hurst_exponent(series, window=300)
    
    assert h1 == h2, "Hurst calculation should be deterministic"


def test_hurst_with_nan_values():
    """Test error handling when input contains NaN."""
    series = np.random.randn(500)
    series[100:110] = np.nan
    
    with pytest.raises(ValueError, match="NaN"):
        calculate_hurst_exponent(series, window=300)
