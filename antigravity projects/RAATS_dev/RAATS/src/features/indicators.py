"""Technical Indicators for Regime Detection (T019-T020)

ADX, ATR, and Volatility Ratio calculations using TA-Lib.
"""
import pandas as pd
import numpy as np
import talib


def calculate_adx(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Calculate Average Directional Index (ADX).
    
    ADX measures trend strength (0-100):
    - ADX > 25: Strong trend (FR-001 entry threshold)
    - ADX < 20: Weak trend/ranging (FR-001 exit threshold with hysteresis)
    
    Args:
        df: DataFrame with 'high', 'low', 'close' columns
        period: Lookback period (default 14)
        
    Returns:
        pandas Series with ADX values
        
    Raises:
        KeyError: If required columns missing
    """
    if not all(col in df.columns for col in ['high', 'low', 'close']):
        raise KeyError("DataFrame must contain 'high', 'low', 'close' columns")
    
    adx = talib.ADX(
        df['high'].values,
        df['low'].values,
        df['close'].values,
        timeperiod=period
    )
    
    return pd.Series(adx, index=df.index, name='adx')


def calculate_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Calculate Average True Range (ATR).
    
    ATR measures volatility (always positive).
    Used in Volatility Ratio calculation (ATR14 / ATR100).
    
    Args:
        df: DataFrame with 'high', 'low', 'close' columns
        period: Lookback period (default 14)
        
    Returns:
        pandas Series with ATR values
        
    Raises:
        KeyError: If required columns missing
    """
    if not all(col in df.columns for col in ['high', 'low', 'close']):
        raise KeyError("DataFrame must contain 'high', 'low', 'close' columns")
    
    atr = talib.ATR(
        df['high'].values,
        df['low'].values,
        df['close'].values,
        timeperiod=period
    )
    
    return pd.Series(atr, index=df.index, name=f'atr_{period}')


def calculate_volatility_ratio(df: pd.DataFrame) -> pd.Series:
    """Calculate Volatility Ratio (ATR14 / ATR100).
    
    Volatility Ratio thresholds (FR-001):
    - Vol < 1.0: Quiet
    - Vol < 1.2: Moderate
    - Vol > 1.2: High (volatile)
    - Vol > 1.5: Extreme (noise if ADX < 20)
    
    Args:
        df: DataFrame with 'high', 'low', 'close' columns
        
    Returns:
        pandas Series with volatility ratio values
    """
    atr_14 = calculate_atr(df, period=14)
    atr_100 = calculate_atr(df, period=100)
    
    # Avoid division by zero
    vol_ratio = atr_14 / atr_100.replace(0, np.nan)
    vol_ratio.name = 'volatility_ratio'
    
    return vol_ratio


def calculate_rsi(df: pd.DataFrame, period: int = 2) -> pd.Series:
    """Calculate Relative Strength Index (RSI).
    
    Used in Mean Reversion strategy (future - US2).
    RSI < 10: Oversold (buy signal)
    RSI > 90: Overbought (sell signal)
    
    Args:
        df: DataFrame with 'close' column
        period: Lookback period (default 2 for mean reversion)
        
    Returns:
        pandas Series with RSI values
    """
    rsi = talib.RSI(df['close'].values, timeperiod=period)
    return pd.Series(rsi, index=df.index, name=f'rsi_{period}')


def calculate_ema(df: pd.DataFrame, period: int = 20) -> pd.Series:
    """Calculate Exponential Moving Average (EMA).
    
    Used in Trend Following strategy (future - US2).
    
    Args:
        df: DataFrame with 'close' column
        period: Lookback period
        
    Returns:
        pandas Series with EMA values
    """
    ema = talib.EMA(df['close'].values, timeperiod=period)
    return pd.Series(ema, index=df.index, name=f'ema_{period}')


def calculate_bollinger_bands(
    df: pd.DataFrame,
    period: int = 20,
    num_std: float = 2.0
) -> pd.DataFrame:
    """Calculate Bollinger Bands.
    
    Used in Mean Reversion strategy (future - US2).
    
    Args:
        df: DataFrame with 'close' column
        period: Lookback period
        num_std: Number of standard deviations
        
    Returns:
        DataFrame with 'bb_upper', 'bb_middle', 'bb_lower' columns
    """
    upper, middle, lower = talib.BBANDS(
        df['close'].values,
        timeperiod=period,
        nbdevup=num_std,
        nbdevdn=num_std
    )
    
    return pd.DataFrame({
        'bb_upper': upper,
        'bb_middle': middle,
        'bb_lower': lower
    }, index=df.index)
