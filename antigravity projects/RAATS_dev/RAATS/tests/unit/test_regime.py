"""Unit tests for RegimeDetector (T016)

Tests hysteresis state machine, NOISE warm-up, state transitions per FR-002, FR-003, FR-012.
"""
import pytest
import pandas as pd
import numpy as np

from src.features.regime import RegimeDetector, RegimeState, MarketFeatures


def test_regime_state_enum():
    """Test RegimeState enum has all 4 states."""
    assert hasattr(RegimeState, 'QUIET_TREND')
    assert hasattr(RegimeState, 'VOLATILE_TREND')
    assert hasattr(RegimeState, 'QUIET_RANGE')
    assert hasattr(RegimeState, 'NOISE')


def test_regime_detector_initialization():
    """Test RegimeDetector initialization."""
    detector = RegimeDetector()
    
    assert detector.current_state == RegimeState.NOISE  # FR-012: default NOISE
    assert detector.bar_count == 0


def test_quiet_trend_detection():
    """Test QUIET_TREND: H>0.6 AND ADX>25 AND Vol<1.2."""
    detector = RegimeDetector()
    
    features = MarketFeatures(
        hurst=0.7,      # > 0.6 ✓
        adx=30,         # > 25 ✓
        vol_ratio=1.0   # < 1.2 ✓
    )
    
    regime = detector.update(features)
    assert regime == RegimeState.QUIET_TREND


def test_volatile_trend_detection():
    """Test VOLATILE_TREND: H>0.6 AND ADX>25 AND Vol>1.2."""
    detector = RegimeDetector()
    
    features = MarketFeatures(
        hurst=0.7,      # > 0.6 ✓
        adx=30,         # > 25 ✓
        vol_ratio=1.5   # > 1.2 ✓
    )
    
    regime = detector.update(features)
    assert regime == RegimeState.VOLATILE_TREND


def test_quiet_range_detection():
    """Test QUIET_RANGE: H<0.4 AND ADX<20 AND Vol<1.0."""
    detector = RegimeDetector()
    
    features = MarketFeatures(
        hurst=0.3,      # < 0.4 ✓
        adx=15,         # < 20 ✓
        vol_ratio=0.8   # < 1.0 ✓
    )
    
    regime = detector.update(features)
    assert regime == RegimeState.QUIET_RANGE


def test_noise_detection():
    """Test NOISE: (Vol>1.5 AND ADX<20) OR (0.4<H<0.6)."""
    detector = RegimeDetector()
    
    # Case 1: High vol + low ADX
    features1 = MarketFeatures(hurst=0.5, adx=15, vol_ratio=1.6)
    assert detector.update(features1) == RegimeState.NOISE
    
    # Case 2: Random walk (H≈0.5)
    detector2 = RegimeDetector()
    features2 = MarketFeatures(hurst=0.5, adx=30, vol_ratio=1.0)
    assert detector2.update(features2) == RegimeState.NOISE


def test_hysteresis_adx_exit():
    """Test hysteresis: Enter trend at ADX 25, exit at ADX 20 (FR-003)."""
    detector = RegimeDetector()
    
    # Enter trend
    features_enter = MarketFeatures(hurst=0.7, adx=26, vol_ratio=1.0)
    detector.update(features_enter)
    assert detector.current_state == RegimeState.QUIET_TREND
    
    # ADX drops to 22 (still > 20 exit threshold) - should STAY in trend
    features_stay = MarketFeatures(hurst=0.7, adx=22, vol_ratio=1.0)
    detector.update(features_stay)
    assert detector.current_state == RegimeState.QUIET_TREND  # Hysteresis!
    
    # ADX drops to 19 (< 20 exit threshold) - should EXIT trend
    features_exit = MarketFeatures(hurst=0.7, adx=19, vol_ratio=1.0)
    regime = detector.update(features_exit)
    assert regime != RegimeState.QUIET_TREND  # Exited


def test_noise_during_warmup():
    """Test NOISE default during warm-up period (FR-012: <300 bars)."""
    detector = RegimeDetector(warm_up_bars=300)
    
    # Even with perfect trend signals, should return NOISE during warm-up
    for i in range(299):
        features = MarketFeatures(hurst=0.7, adx=30, vol_ratio=1.0)
        regime = detector.update(features)
        assert regime == RegimeState.NOISE, f"Bar {i+1}: should be NOISE during warm-up"
    
    # After 300 bars, should detect regime normally
    features = MarketFeatures(hurst=0.7, adx=30, vol_ratio=1.0)
    regime = detector.update(features)
    assert regime == RegimeState.QUIET_TREND  # Now detecting normally


def test_state_counting():
    """Test bar_count increments correctly."""
    detector = RegimeDetector()
    
    assert detector.bar_count == 0
    
    features = MarketFeatures(hurst=0.5, adx=15, vol_ratio=1.0)
    detector.update(features)
    assert detector.bar_count == 1
    
    detector.update(features)
    assert detector.bar_count == 2


def test_regime_transitions_logged():
    """Test that regime changes are tracked."""
    detector = RegimeDetector()
    
    # Start in NOISE
    assert detector.current_state == RegimeState.NOISE
    
    # Transition to QUIET_TREND
    features_trend = MarketFeatures(hurst=0.7, adx=30, vol_ratio=1.0)
    detector.update(features_trend)
    assert detector.current_state == RegimeState.QUIET_TREND
    
    # Transition to VOLATILE_TREND
    features_volatile = MarketFeatures(hurst=0.7, adx=30, vol_ratio=1.5)
    detector.update(features_volatile)
    assert detector.current_state == RegimeState.VOLATILE_TREND


def test_market_features_dataclass():
    """Test MarketFeatures dataclass."""
    features = MarketFeatures(hurst=0.6, adx=25, vol_ratio=1.0)
    
    assert features.hurst == 0.6
    assert features.adx == 25
    assert features.vol_ratio == 1.0
