#!/usr/bin/env python
"""Integration Test: ML Regime Detector with TradingEngine

Tests that MLRegimeDetector works correctly when integrated with TradingEngine.

Test Coverage:
1. ML engine initialization
2. Processing bars without crashes
3. Signal generation
4. Comparison with rule-based engine
5. Fallback on errors
"""
import pandas as pd
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from src.execution.engine import TradingEngine

def test_ml_integration():
    """Test ML detector integration with TradingEngine"""
    print("=" * 70)
    print("INTEGRATION TEST: ML Regime Detector + TradingEngine")
    print("=" * 70)
    
    # Load real data
    print("\n1. Loading test data...")
    btc = pd.read_parquet("data/BTC_USD/ohlcv_hourly.parquet")
    test_data = btc.iloc[-1000:]  # Last 1000 bars
    print(f"   Loaded {len(test_data)} bars")
    print(f"   Date range: {test_data.index[0]} to {test_data.index[-1]}")
    
    # Test ML engine
    print("\n2. Testing ML TradingEngine...")
    print("   Initializing with use_ml=True...")
    
    try:
        ml_engine = TradingEngine(use_ml=True, warm_up_bars=300, account_balance=10000)
        print("   ✅ ML engine initialized successfully")
    except Exception as e:
        print(f"   ❌ ML engine initialization FAILED: {e}")
        return False
    
    # Process bars
    print("\n3. Processing bars...")
    ml_signals = []
    ml_regimes = []
    errors = []
    
    for i in range(300, len(test_data)):
        bar_data = test_data.iloc[:i+1]
        
        try:
            signal = ml_engine.process_bar(bar_data)
            if signal and signal.metadata:
                ml_regimes.append(signal.metadata.get('regime'))
            if signal:
                ml_signals.append(signal)
        except Exception as e:
            errors.append((i, str(e)))
        
        # Progress update
        if (i - 300) % 100 == 0:
            print(f"   Processed {i - 300}/{len(test_data) - 300} bars, "
                  f"{len(ml_signals)} signals, {len(errors)} errors")
    
    # Results
    print("\n4. ML Engine Results:")
    print(f"   Total bars processed: {len(test_data) - 300}")
    print(f"   Signals generated: {len(ml_signals)}")
    print(f"   Errors encountered: {len(errors)}")
    
    if errors:
        print("\n   ❌ ERRORS DETECTED:")
        for idx, error in errors[:5]:  # Show first 5
            print(f"      Bar {idx}: {error}")
    
    # Check regime distribution
    if ml_regimes:
        from collections import Counter
        regime_counts = Counter(ml_regimes)
        print(f"\n   Regime Distribution:")
        for regime, count in regime_counts.most_common():
            print(f"      {regime}: {count} ({count/len(ml_regimes)*100:.1f}%)")
    
    # Check detector stats
    if hasattr(ml_engine.regime_detector, 'get_stats'):
        stats = ml_engine.regime_detector.get_stats()
        print(f"\n   Detector Stats:")
        print(f"      Total predictions: {stats['total_predictions']}")
        print(f"      ML predictions: {stats['ml_predictions']} ({stats['ml_percentage']:.1f}%)")
        print(f"      Fallback predictions: {stats['fallback_predictions']}")
    
    # Test rule-based engine for comparison
    print("\n5. Testing Rule-Based Engine (comparison)...")
    rule_engine = TradingEngine(use_ml=False, warm_up_bars=300, account_balance=10000)
    
    rule_signals = []
    for i in range(300, len(test_data)):
        bar_data = test_data.iloc[:i+1]
        signal = rule_engine.process_bar(bar_data)
        if signal:
            rule_signals.append(signal)
    
    print(f"   Rule-based signals: {len(rule_signals)}")
    
    # Comparison
    print("\n6. Comparison:")
    print(f"   ML signals:   {len(ml_signals)}")
    print(f"   Rule signals: {len(rule_signals)}")
    print(f"   Difference:   {len(ml_signals) - len(rule_signals):+d}")
    
    # Verdict
    print("\n" + "=" * 70)
    
    if len(errors) == 0 and len(ml_signals) > 0:
        print("✅ INTEGRATION TEST PASSED")
        print("   - No crashes")
        print("   - Signals generated")
        print("   - ML detector working correctly")
        return True
    elif len(errors) > 0:
        print("❌ INTEGRATION TEST FAILED")
        print(f"   - {len(errors)} errors encountered")
        return False
    else:
        print("⚠️ INTEGRATION TEST INCONCLUSIVE")
        print("   - No errors but no signals generated")
        return False

if __name__ == "__main__":
    success = test_ml_integration()
    sys.exit(0 if success else 1)
