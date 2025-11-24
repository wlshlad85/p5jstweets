import numpy as np
import pandas as pd
from typing import Dict
import talib
from src.features.hurst import calculate_hurst_exponent
from src.features.indicators import calculate_adx, calculate_volatility_ratio

class FeatureEngine:
    """Compute all 20 features for ML model"""
    
    FEATURE_NAMES = [
        'hurst_300', 'adx_14', 'atr_14', 'atr_100', 'vol_ratio',
        'bb_width_20', 'roc_1h', 'roc_4h', 'roc_24h', 'rsi_14',
        'stoch_k', 'stoch_d', 'ema_slope_12', 'ema_slope_26', 'macd_hist',
        'volume_ratio_30', 'obv_slope_14', 'hl_range_pct',
        'close_position', 'price_std_20'
    ]
    
    def compute_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Input: DataFrame with OHLCV columns
        Output: DataFrame with 20 feature columns
        """
        features = pd.DataFrame(index=df.index)
        
        # Trend features
        features['hurst_300'] = self._rolling_hurst(df['close'], 300)
        features['adx_14'] = talib.ADX(df['high'], df['low'], df['close'], timeperiod=14)
        features['ema_slope_12'] = self._ema_slope(df['close'], 12)
        features['ema_slope_26'] = self._ema_slope(df['close'], 26)
        features['macd_hist'] = talib.MACD(df['close'])[2]  # histogram
        
        # Volatility features
        features['atr_14'] = talib.ATR(df['high'], df['low'], df['close'], timeperiod=14)
        features['atr_100'] = talib.ATR(df['high'], df['low'], df['close'], timeperiod=100)
        features['vol_ratio'] = features['atr_14'] / features['atr_100']
        features['bb_width_20'] = self._bollinger_width(df['close'], 20)
        features['price_std_20'] = df['close'].rolling(20).std()
        
        # Momentum features
        features['roc_1h'] = df['close'].pct_change(1)
        features['roc_4h'] = df['close'].pct_change(4)
        features['roc_24h'] = df['close'].pct_change(24)
        features['rsi_14'] = talib.RSI(df['close'], timeperiod=14)
        features['stoch_k'], features['stoch_d'] = talib.STOCH(
            df['high'], df['low'], df['close'],
            fastk_period=14, slowk_period=3, slowd_period=3
        )
        
        # Volume features
        features['volume_ratio_30'] = df['volume'] / df['volume'].rolling(30).mean()
        features['obv_slope_14'] = self._obv_slope(df, 14)
        
        # Price action
        features['hl_range_pct'] = (df['high'] - df['low']) / df['close'] * 100
        features['close_position'] = (df['close'] - df['low']) / (df['high'] - df['low'])
        
        return features
    
    def _rolling_hurst(self, series: pd.Series, window: int) -> pd.Series:
        """Rolling Hurst exponent"""
        return series.rolling(window).apply(
            lambda x: calculate_hurst_exponent(x.values) if len(x) == window else np.nan,
            raw=False
        )
    
    def _ema_slope(self, series: pd.Series, period: int) -> pd.Series:
        """EMA slope (degrees)"""
        ema = talib.EMA(series, timeperiod=period)
        slope = ema.diff() / ema.shift(1) * 100  # percentage slope
        return slope
    
    def _bollinger_width(self, series: pd.Series, period: int) -> pd.Series:
        """Bollinger Band width"""
        upper, middle, lower = talib.BBANDS(series, timeperiod=period)
        return (upper - lower) / middle * 100
    
    def _obv_slope(self, df: pd.DataFrame, period: int) -> pd.Series:
        """On-Balance Volume slope"""
        obv = talib.OBV(df['close'], df['volume'])
        slope = obv.diff(period) / period  # linear slope
        return slope
