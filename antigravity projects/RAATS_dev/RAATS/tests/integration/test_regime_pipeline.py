"""Integration test for regime detection pipeline (T017)

Tests full flow: data → features → regime classification.
"""
import pytest
import pandas as pd
import numpy as np

from src.data.loader import OHLCVLoader
from src.data.preprocessor import DataPreprocessor
from src.features.hurst import calculate_hurst_exponent
from src.features.indicators import calculate_adx, calculate_atr, calculate_volatility_ratio
from src.features.regime import RegimeDetector, RegimeState, MarketFeatures


@pytest.fixture
def sample_trending_data():
    """Generate OHLCV data with strong trend."""
    np.random.seed(42)
    n = 500
    
    dates = pd.date_range('2023-01-01', periods=n, freq='1H', tz='UTC')
    
    # Create trending close prices
    trend = np.arange(n) * 0.5 + 100
    noise = np.random.randn(n) * 2
    close = trend + noise
    
    df = pd.DataFrame({
        'open': close - np.random.uniform(0, 2, n),
        'high': close + np.random.uniform(1, 5, n),
        'low': close - np.random.uniform(1, 5, n),
        'close': close,
        'volume': np.random.uniform(1000, 5000, n)
    }, index=dates)
    
    return df


@pytest.fixture
def sample_ranging_data():
    """Generate OHLCV data with mean-reverting behavior."""
    np.random.seed(42)
    n = 500
    
    dates = pd.date_range('2023-01-01', periods=n, freq='1H', tz='UTC')
    
    # Create oscillating prices
    close = np.sin(np.arange(n) * 0.05) * 20 + 100 + np.random.randn(n) * 2
    
    df = pd.DataFrame({
        'open': close - np.random.uniform(0, 1, n),
        'high': close + np.random.uniform(1, 3, n),
        'low': close - np.random.uniform(1, 3, n),
        'close': close,
        'volume': np.random.uniform(1000, 5000, n)
    }, index=dates)
    
    return df


@pytest.mark.integration
def test_full_regime_pipeline_trending(sample_trending_data):
    """Test complete pipeline on trending data."""
    df = sample_trending_data
    
    # Step 1: Preprocess data
    preprocessor = DataPreprocessor()
    df_clean, report = preprocessor.process(df)
    assert report['validation_passed']
    
    # Step 2: Calculate features
    hurst = calculate_hurst_exponent(df_clean['close'].values, window=300)
    adx = calculate_adx(df_clean, period=14).iloc[-1]
    vol_ratio = calculate_volatility_ratio(df_clean).iloc[-1]
    
    # Step 3: Detect regime
    features = MarketFeatures(hurst=hurst, adx=adx, vol_ratio=vol_ratio)
    detector = RegimeDetector(warm_up_bars=0)  # Skip warm-up for test
    regime = detector.update(features)
    
    # Trending data should detect trend regime
    assert regime in [RegimeState.QUIET_TREND, RegimeState.VOLATILE_TREND]
    assert hurst > 0.6  # Should have trending Hurst


@pytest.mark.integration
def test_full_regime_pipeline_ranging(sample_ranging_data):
    """Test complete pipeline on ranging data."""
    df = sample_ranging_data
    
    # Step 1: Preprocess
    preprocessor = DataPreprocessor()
    df_clean, report = preprocessor.process(df)
    assert report['validation_passed']
    
    # Step 2: Calculate features
    hurst = calculate_hurst_exponent(df_clean['close'].values, window=300)
    adx = calculate_adx(df_clean, period=14).iloc[-1]
    vol_ratio = calculate_volatility_ratio(df_clean).iloc[-1]
    
    # Step 3: Detect regime
    features = MarketFeatures(hurst=hurst, adx=adx, vol_ratio=vol_ratio)
    detector = RegimeDetector(warm_up_bars=0)
    regime = detector.update(features)
    
    # Mean-reverting data should have low Hurst
    assert hurst < 0.6


@pytest.mark.integration
def test_regime_classification_accuracy():
    """Test regime classification accuracy on synthetic data (SC-001: >80%)."""
    np.random.seed(42)
    n_samples = 100
    correct = 0
    
    # Test QUIET_TREND detection
    for _ in range(n_samples):
        df = generate_regime_data('QUIET_TREND', n_bars=400)
        regime = classify_regime(df)
        if regime == RegimeState.QUIET_TREND:
            correct += 1
    
    accuracy = correct / n_samples
    assert accuracy > 0.80, f"Accuracy {accuracy:.1%} below 80% threshold (SC-001)"


@pytest.mark.integration
def test_time_series_regime_detection():
    """Test regime detection over time series with regime changes."""
    # Generate data with regime transition
    np.random.seed(42)
    
    # First 250 bars: trending
    trend1 = np.arange(250) * 0.5 + 100
    df1 = pd.DataFrame({
        'close': trend1 + np.random.randn(250) * 2
    })
    
    # Next 250 bars: ranging
    range2 = np.sin(np.arange(250) * 0.1) * 20 + 200
    df2 = pd.DataFrame({
        'close': range2 + np.random.randn(250) * 2
    })
    
    df_full = pd.concat([df1, df2])
    df_full.index = pd.date_range('2023-01-01', periods=500, freq='1H', tz='UTC')
    
    # Add OHLV
    df_full['open'] = df_full['close'] - 1
    df_full['high'] = df_full['close'] + 2
    df_full['low'] = df_full['close'] - 2
    df_full['volume'] = 1000
    
    # Detect regimes over time
    detector = RegimeDetector(warm_up_bars=300)
    regimes = []
    
    for i in range(len(df_full)):
        window_data = df_full.iloc[max(0, i-300):i+1]
        
        if len(window_data) >= 300:
            hurst = calculate_hurst_exponent(window_data['close'].values, window=300)
            adx = calculate_adx(window_data, period=14).iloc[-1]
            vol_ratio = calculate_volatility_ratio(window_data).iloc[-1]
            
            features = MarketFeatures(hurst=hurst, adx=adx, vol_ratio=vol_ratio)
            regime = detector.update(features)
            regimes.append(regime)
    
    # Should have detected some regime changes
    unique_regimes = set(regimes)
    assert len(unique_regimes) > 1, "Should detect multiple regimes over time"


# Helper functions
def generate_regime_data(regime_type: str, n_bars: int = 400) -> pd.DataFrame:
    """Generate synthetic data for specific regime type."""
    np.random.seed(None)
    dates = pd.date_range('2023-01-01', periods=n_bars, freq='1H', tz='UTC')
    
    if regime_type == 'QUIET_TREND':
        # H>0.6, ADX>25, Vol<1.2
        close = np.arange(n_bars) * 0.3 + 100 + np.random.randn(n_bars) * 1
    elif regime_type == 'VOLATILE_TREND':
        # H>0.6, ADX>25, Vol>1.2
        close = np.arange(n_bars) * 0.5 + 100 + np.random.randn(n_bars) * 10
    elif regime_type == 'QUIET_RANGE':
        # H<0.4, ADX<20, Vol<1.0
        close = np.sin(np.arange(n_bars) * 0.1) * 10 + 100 + np.random.randn(n_bars) * 0.5
    else:  # NOISE
        close = np.random.randn(n_bars) * 20 + 100
    
    df = pd.DataFrame({
        'open': close - 1,
        'high': close + 2,
        'low': close - 2,
        'close': close,
        'volume': 1000
    }, index=dates)
    
    return df


def classify_regime(df: pd.DataFrame) -> RegimeState:
    """Classify regime for a DataFrame."""
    hurst = calculate_hurst_exponent(df['close'].values, window=min(300, len(df)))
    adx = calculate_adx(df, period=14).iloc[-1]
    vol_ratio = calculate_volatility_ratio(df).iloc[-1]
    
    features = MarketFeatures(hurst=hurst, adx=adx, vol_ratio=vol_ratio)
    detector = RegimeDetector(warm_up_bars=0)
    
    return detector.update(features)
