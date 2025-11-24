#!/usr/bin/env python
"""Resilience Test: ML Regime Detector

Tests the auto-disable functionality of the MLRegimeDetector.
Simulates errors to trigger the fallback mechanism.
"""
import pandas as pd
import numpy as np
import sys
from pathlib import Path
from unittest.mock import MagicMock

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from src.ml.ml_regime_detector import MLRegimeDetector
from src.features.regime import RegimeState, MarketFeatures

def test_resilience():
    print("=" * 70)
    print("RESILIENCE TEST: ML Regime Detector Auto-Disable")
    print("=" * 70)
    
    # Initialize detector
    detector = MLRegimeDetector(warm_up_bars=10)
    # Mock the internal ML detector to fail
    detector.ml_detector = MagicMock()
    detector.ml_detector.sequence_length = 50
    detector.ml_detector.detect_regime.side_effect = Exception("Simulated ML Failure")
    
    # Mock feature engine to return valid data (avoid NaN check fallback)
    detector.feature_engine = MagicMock()
    # Return 100 rows of valid features
    dummy_features = pd.DataFrame(np.random.randn(100, 20))
    detector.feature_engine.compute_features.return_value = dummy_features
    
    # Configure error tracker to disable quickly
    detector.error_tracker.error_threshold = 0.5  # 50% error rate
    # We need enough events to trigger (min 10)
    
    print("\n1. Simulating failures...")
    
    # Create dummy data
    ohlcv = pd.DataFrame({
        'open': np.random.randn(100),
        'high': np.random.randn(100),
        'low': np.random.randn(100),
        'close': np.random.randn(100),
        'volume': np.random.randn(100)
    })
    
    # Pre-compute features for fallback
    features = MarketFeatures(hurst=0.5, adx=20, vol_ratio=1.0)
    
    # Run 20 iterations
    for i in range(20):
        regime = detector.update(ohlcv, features)
        
        # Check status
        is_disabled = detector.ml_disabled
        rate = detector.error_tracker.error_rate()
        
        print(f"   Iter {i+1}: Result={regime.value}, ErrorRate={rate:.2f}, Disabled={is_disabled}")
        
        if is_disabled:
            print(f"\n   ✅ Detector auto-disabled at iteration {i+1}")
            break
            
    # Verify final state
    if detector.ml_disabled:
        print("\n2. Verifying fallback behavior...")
        # Should now use rule-based without trying ML (so no new errors recorded if we checked logs, 
        # but here we just check the flag)
        
        # Reset mock to stop raising errors (to see if it still uses fallback)
        detector.ml_detector.detect_regime.side_effect = None
        detector.ml_detector.detect_regime.return_value = RegimeState.VOLATILE_TREND
        
        regime = detector.update(ohlcv, features)
        print(f"   Post-disable result: {regime.value}")
        
        # If it was using ML, it would return VOLATILE_TREND
        # If it's using fallback (rule-based), it returns based on features (H=0.5 -> NOISE)
        
        if regime == RegimeState.NOISE:
            print("   ✅ Correctly using rule-based fallback even when ML is 'fixed' (because it's disabled)")
            return True
        else:
            print(f"   ❌ Unexpected result: {regime.value} (Expected NOISE from fallback)")
            return False
    else:
        print("\n   ❌ Detector failed to auto-disable")
        return False

if __name__ == "__main__":
    success = test_resilience()
    sys.exit(0 if success else 1)
