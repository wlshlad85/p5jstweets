"""Hurst Exponent Calculation using Rescaled Range (R/S) Method (T018)

Measures persistence/anti-persistence in time series for regime detection.
H > 0.6: Trending (persistent)
H ≈ 0.5: Random walk
H < 0.4: Mean-reverting (anti-persistent)
"""
import numpy as np
import pandas as pd
from typing import Union


def calculate_hurst_exponent(
    series: Union[np.ndarray, pd.Series],
    window: int = 300
) -> float:
    """Calculate Hurst Exponent using Rescaled Range (R/S) method.
    
    Args:
        series: Price series (numpy array or pandas Series)
        window: Number of bars to use for calculation (FR-012: warm-up 300)
        
    Returns:
        Hurst exponent (0 to 1)
        - H > 0.6: Trending (persistent)
        - H ≈ 0.5: Random walk  
        - H < 0.4: Mean-reverting (anti-persistent)
        
    Raises:
        ValueError: If insufficient data or NaN values present
    """
    # Convert to numpy array
    if isinstance(series, pd.Series):
        series = series.values
    
    # Validate input
    if len(series) < window:
        raise ValueError(
            f"Insufficient data for Hurst calculation: "
            f"need {window} bars, got {len(series)}"
        )
    
    if np.isnan(series).any():
        raise ValueError("Input series contains NaN values")
    
    # Use last 'window' bars
    data = series[-window:]
    
    # Calculate returns
    returns = np.diff(data)
    
    # Mean-adjusted cumulative sum
    mean_return = np.mean(returns)
    cumsum = np.cumsum(returns - mean_return)
    
    # Range (R)
    R = np.max(cumsum) - np.min(cumsum)
    
    # Standard deviation (S)
    S = np.std(returns, ddof=1)
    
    # Avoid division by zero
    if S == 0:
        return 0.5  # Default to random walk if no variance
    
    # R/S ratio
    RS = R / S
    
    # Hurst = log(R/S) / log(n)
    # For single window, use approximation
    n = len(returns)
    
    if RS <= 0:
        return 0.5  # Edge case: return neutral
    
    H = np.log(RS) / np.log(n)
    
    # Clamp to valid range [0, 1]
    H = np.clip(H, 0.0, 1.0)
    
    return float(H)


def calculate_rolling_hurst(
    series: Union[np.ndarray, pd.Series],
    window: int = 300,
    min_periods: int = None
) -> pd.Series:
    """Calculate rolling Hurst Exponent over time series.
    
    Args:
        series: Price series
        window: Window size for each calculation
        min_periods: Minimum periods required (default: window)
        
    Returns:
        pandas Series with rolling Hurst values
    """
    if isinstance(series, np.ndarray):
        series = pd.Series(series)
    
    if min_periods is None:
        min_periods = window
    
    hurst_values = []
    
    for i in range(len(series)):
        if i < min_periods - 1:
            hurst_values.append(np.nan)
        else:
            window_data = series.iloc[max(0, i - window + 1):i + 1]
            try:
                h = calculate_hurst_exponent(window_data.values, window=len(window_data))
                hurst_values.append(h)
            except ValueError:
                hurst_values.append(np.nan)
    
    return pd.Series(hurst_values, index=series.index)
