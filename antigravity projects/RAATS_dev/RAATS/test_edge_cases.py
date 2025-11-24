#!/usr/bin/env python
"""Edge Case Verification Script

Tests the resilience of the ML Regime Detector against:
1. NaN/Inf values in input
2. Insufficient history (short sequences)
3. Extreme values (outliers)

Ensures that the system falls back to rule-based detection instead of crashing.
"""
import sys
import unittest
import pandas as pd
import numpy as np
from unittest.mock import MagicMock, patch

from src.ml.ml_regime_detector import MLRegimeDetector
from src.features.regime import RegimeState, MarketFeatures

class TestEdgeCases(unittest.TestCase):
    def setUp(self):
        # Initialize detector with short warm-up for testing
        self.detector = MLRegimeDetector(warm_up_bars=10)
        
        # Mock the internal ML detector to avoid loading actual models (speed)
        # But we want to test the *wrapper's* handling of exceptions raised by the ML detector
        # So we will mock the detect_regime method to raise errors
        self.detector.ml_detector = MagicMock()
        self.detector.ml_detector.sequence_length = 50
        
        # Force ML available to ensure we test the ML path
        self.detector.ml_available = True
        
        # Mock feature engine to return dummy features
        self.detector.feature_engine = MagicMock()
        
    def test_nan_handling(self):
        """Test handling of NaN values in features."""
        print("\nTesting NaN Handling...")
        
        # Setup: ML detector raises ValueError for NaN
        self.detector.ml_detector.detect_regime.side_effect = ValueError("Input features contain NaN")
        
        # Input with NaNs
        ohlcv = pd.DataFrame(np.random.randn(100, 5), columns=['open', 'high', 'low', 'close', 'volume'])
        
        # Mock feature return with NaNs
        features_df = pd.DataFrame(np.random.randn(100, 20))
        features_df.iloc[-1, 0] = np.nan # Inject NaN
        self.detector.feature_engine.compute_features.return_value = features_df
        
        # Execute
        regime = self.detector.update(ohlcv)
        
        # Verify
        print(f"  Result: {regime}")
        self.assertIsInstance(regime, RegimeState)
        # Should have recorded an error (check events deque)
        error_count = sum(1 for _, success in self.detector.error_tracker.events if not success)
        self.assertEqual(error_count, 1)
        print("  ✅ NaN handled gracefully (fallback triggered)")

    def test_insufficient_history(self):
        """Test handling of insufficient history."""
        print("\nTesting Insufficient History...")
        
        # Setup: ML detector raises ValueError for short sequence
        self.detector.ml_detector.detect_regime.side_effect = ValueError("Need at least 50 samples")
        
        # Short input (10 bars)
        ohlcv = pd.DataFrame(np.random.randn(10, 5), columns=['open', 'high', 'low', 'close', 'volume'])
        
        # Mock feature return (short)
        features_df = pd.DataFrame(np.random.randn(10, 20))
        self.detector.feature_engine.compute_features.return_value = features_df
        
        # Execute
        regime = self.detector.update(ohlcv)
        
        # Verify
        print(f"  Result: {regime}")
        self.assertIsInstance(regime, RegimeState)
        # Insufficient data is NOT an error - it's expected behavior that triggers fallback
        # Verify fallback was used (no error should be recorded)
        error_count = sum(1 for _, success in self.detector.error_tracker.events if not success)
        self.assertEqual(error_count, 0, "Insufficient data should not record an error")
        print("  ✅ Insufficient history handled gracefully (fallback triggered)")

    def test_extreme_values(self):
        """Test handling of extreme values (Infinity)."""
        print("\nTesting Extreme Values...")
        
        # Setup: ML detector raises ValueError for Inf
        self.detector.ml_detector.detect_regime.side_effect = ValueError("Input features contain Infinity")
        
        # Input
        ohlcv = pd.DataFrame(np.random.randn(100, 5), columns=['open', 'high', 'low', 'close', 'volume'])
        
        # Mock feature return with Inf
        features_df = pd.DataFrame(np.random.randn(100, 20))
        features_df.iloc[-1, 0] = np.inf # Inject Inf
        self.detector.feature_engine.compute_features.return_value = features_df
        
        # Execute
        regime = self.detector.update(ohlcv)
        
        # Verify
        print(f"  Result: {regime}")
        self.assertIsInstance(regime, RegimeState)
        # Should have recorded an error (check events deque)
        error_count = sum(1 for _, success in self.detector.error_tracker.events if not success)
        self.assertEqual(error_count, 1)
        print("  ✅ Extreme values handled gracefully (fallback triggered)")

if __name__ == '__main__':
    unittest.main()
