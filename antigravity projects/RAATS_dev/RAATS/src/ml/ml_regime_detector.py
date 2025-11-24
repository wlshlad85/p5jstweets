"""ML Regime Detector: Drop-in replacement for RegimeDetector

This module provides MLRegimeDetector which integrates the ML ensemble
(LightGBM + LSTM) with the existing TradingEngine infrastructure.

Key Features:
- Compatible with RegimeDetector interface
- Computes all 20 features from OHLCV data
- Falls back to rule-based on errors or insufficient data
- GPU-accelerated inference
"""
import pandas as pd
import numpy as np
import logging
from typing import Optional

from src.features.regime import RegimeDetector, RegimeState, MarketFeatures
from src.ml.feature_engine import FeatureEngine
from src.ml.error_tracker import ErrorRateTracker
from production_regime_detector import ProductionRegimeDetector

logger = logging.getLogger(__name__)


class MLRegimeDetector(RegimeDetector):
    """
    ML-based regime detector compatible with RegimeDetector interface.
    
    Extends the rule-based RegimeDetector to use ML ensemble while
    maintaining backward compatibility and fallback capability.
    
    Usage:
        detector = MLRegimeDetector(warm_up_bars=300)
        regime = detector.update(ohlcv_data, features)
    """
    
    def __init__(self, warm_up_bars: int = 300):
        """
        Initialize ML regime detector.
        
        Args:
            warm_up_bars: Minimum bars required before making predictions
        """
        super().__init__(warm_up_bars=warm_up_bars)
        
        # Initialize ML ensemble
        try:
            self.ml_detector = ProductionRegimeDetector()
            self.ml_available = True
            logger.info(f"ML detector initialized successfully (device: {self.ml_detector.device})")
        except Exception as e:
            self.ml_available = False
            logger.error(f"Failed to initialize ML detector: {e}. Will use rule-based fallback.")
        
        # Feature engine for computing 20 features
        self.feature_engine = FeatureEngine()
        
        # Rule-based detector for fallback
        self.rule_detector = RegimeDetector(warm_up_bars=warm_up_bars)
        
        # Stats tracking
        self.predictions_made = 0
        self.ml_predictions = 0
        self.fallback_predictions = 0
        
        # Resilience
        self.error_tracker = ErrorRateTracker(window_minutes=60, error_threshold=0.05)
        self.ml_disabled = False
    
    def update(self, ohlcv_data: Optional[pd.DataFrame] = None, 
               features: Optional[MarketFeatures] = None) -> RegimeState:
        """
        Detect market regime using ML ensemble with automatic fallback.
        
        This method maintains compatibility with the original RegimeDetector
        interface while adding ML capability.
        
        Args:
            ohlcv_data: DataFrame with OHLCV columns (required for ML)
                       Must have columns: ['open', 'high', 'low', 'close', 'volume']
            features: Pre-computed MarketFeatures (hurst, adx, vol_ratio)
                     Used for fallback if ML unavailable
        
        Returns:
            RegimeState enum (QUIET_TREND, VOLATILE_TREND, QUIET_RANGE, or NOISE)
        
        Raises:
            ValueError: If both ohlcv_data and features are None
        """
        self.predictions_made += 1
        
        # Check if we have the data we need
        if ohlcv_data is None and features is None:
            raise ValueError("Must provide either ohlcv_data or features")
        
        # If ML not available or disabled, use rule-based
        if not self.ml_available or self.ml_disabled:
            if self.ml_disabled and self.predictions_made % 100 == 0:
                logger.warning("ML detector is auto-disabled due to high error rate. Using rule-based.")
                
            # Ensure we have features for fallback
            # Ensure we have features for fallback
            if features is None:
                features = self._compute_basic_features(ohlcv_data)
            self.fallback_predictions += 1
            return self.rule_detector.update(features=features)
        
        # If no OHLCV data provided, fall back to rule-based
        if ohlcv_data is None:
            logger.debug("No OHLCV data provided, using rule-based detector")
            if features is None:
                raise ValueError("Fallback requires either OHLCV data or precomputed features")
            self.fallback_predictions += 1
            return self.rule_detector.update(features=features)
        
        # Try ML detection
        try:
            # Check if we have enough data
            if len(ohlcv_data) < self.ml_detector.sequence_length:
                logger.debug(
                    f"Insufficient data for ML ({len(ohlcv_data)} bars), "
                    f"need {self.ml_detector.sequence_length}. Using rule-based."
                )
                self.fallback_predictions += 1
                if features is None:
                    features = self._compute_basic_features(ohlcv_data)
                return self.rule_detector.update(features=features)
            
            # Compute all 20 features
            all_features = self.feature_engine.compute_features(ohlcv_data)
            
            # Drop rows with NaN (expected for early bars due to rolling windows)
            all_features_clean = all_features.dropna()
            
            # Check if we have enough clean data after dropping NaN
            if len(all_features_clean) < self.ml_detector.sequence_length:
                logger.debug(
                    f"Insufficient clean data after dropping NaN "
                    f"({len(all_features_clean)} rows), need {self.ml_detector.sequence_length}. "
                    f"Using rule-based fallback."
                )
                self.fallback_predictions += 1
                if features is None:
                    features = self._compute_basic_features(ohlcv_data)
                return self.rule_detector.update(features=features)
            
            # Get feature sequence for ML (last sequence_length rows)
            seq_len = self.ml_detector.sequence_length
            feature_sequence = all_features_clean.iloc[-seq_len:].values
            
            # ML prediction
            regime = self.ml_detector.detect_regime(feature_sequence)
            self.ml_predictions += 1
            self.error_tracker.record_success()
            
            # Log occasionally for monitoring
            if self.predictions_made % 100 == 0:
                logger.info(
                    f"ML detector stats: {self.ml_predictions} ML, "
                    f"{self.fallback_predictions} fallback "
                    f"({self.ml_predictions/self.predictions_made*100:.1f}% ML)"
                )
            
            return regime
            
        except Exception as e:
            # Log error and fall back to rule-based
            logger.error(f"ML detection failed: {e}. Using rule-based fallback.", exc_info=True)
            self.fallback_predictions += 1
            self.error_tracker.record_error(e)
            
            # Check if we should disable ML
            if self.error_tracker.should_disable() and not self.ml_disabled:
                self.ml_disabled = True
                logger.critical(
                    f"ML detector DISABLED after error rate {self.error_tracker.error_rate():.1%} > 5%. "
                    f"Falling back to rule-based detector."
                )
            
            if features is not None:
                return self.rule_detector.update(features=features)
            else:
                # No features available, return NOISE as safe default
                logger.warning("No fallback features available, returning NOISE")
                return self._get_noise()

    def _compute_basic_features(self, ohlcv_data: pd.DataFrame) -> MarketFeatures:
        """Compute the three basic features required by the rule‑based detector.
        
        This helper is used by fallback paths when only OHLCV data is available.
        """
        from src.features.hurst import calculate_hurst_exponent
        from src.features.indicators import calculate_adx, calculate_volatility_ratio
        window_size = 300
        window_data = ohlcv_data.iloc[-window_size:]
        hurst = calculate_hurst_exponent(window_data['close'].values, window=min(len(window_data), 300))
        adx = calculate_adx(window_data, period=14).iloc[-1]
        vol_ratio = calculate_volatility_ratio(window_data).iloc[-1]
        return MarketFeatures(hurst=hurst, adx=adx, vol_ratio=vol_ratio)

    def _get_noise(self) -> RegimeState:
        """Return NOISE regime (safe default)"""
        return RegimeState.NOISE    
    def get_stats(self) -> dict:
        """
        Get detector usage statistics.
        
        Returns:
            Dictionary with prediction counts and percentages
        """
        return {
            'total_predictions': self.predictions_made,
            'ml_predictions': self.ml_predictions,
            'fallback_predictions': self.fallback_predictions,
            'ml_percentage': (self.ml_predictions / self.predictions_made * 100) 
                            if self.predictions_made > 0 else 0.0
        }
