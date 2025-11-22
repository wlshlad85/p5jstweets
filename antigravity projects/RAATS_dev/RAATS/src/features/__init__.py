"""RAATS Features Module

Market feature extraction and regime detection.
"""
from .hurst import calculate_hurst_exponent, calculate_rolling_hurst
from .indicators import (
    calculate_adx,
    calculate_atr,
    calculate_volatility_ratio,
    calculate_rsi,
    calculate_ema,
    calculate_bollinger_bands
)
from .regime import RegimeDetector, RegimeState, MarketFeatures

__all__ = [
    # Hurst
    'calculate_hurst_exponent',
    'calculate_rolling_hurst',
    # Indicators
    'calculate_adx',
    'calculate_atr',
    'calculate_volatility_ratio',
    'calculate_rsi',
    'calculate_ema',
    'calculate_bollinger_bands',
    # Regime Detection
    'RegimeDetector',
    'RegimeState',
    'MarketFeatures',
]
