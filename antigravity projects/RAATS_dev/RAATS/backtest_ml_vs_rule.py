#!/usr/bin/env python
"""ML Regime Backtest: Compare Ensemble vs Rule-Based

This script runs a comparative backtest between:
1. ML Ensemble (LightGBM + LSTM) - ProductionRegimeDetector
2. Rule-Based - RegimeDetector

It measures:
- Sharpe Ratio
- Max Drawdown
- Total Return
- Win Rate
- Number of Regime Changes (flickering)
"""
import pandas as pd
import numpy as np
from pathlib import Path
import json
from typing import Dict, List

from src.features.regime import RegimeDetector, RegimeState
from production_regime_detector import ProductionRegimeDetector
from src.execution.engine import TradingEngine
from src.validation.wfa import WalkForwardAnalysis
from src.reporting.metrics import calculate_metrics

class MLTradingEngine(TradingEngine):
    """Trading Engine with ML Regime Detector"""
    
    def __init__(self, ml_detector: ProductionRegimeDetector, **kwargs):
        """
        Initialize with ML detector instead of rule-based.
        
        Args:
            ml_detector: Production ML regime detector
            **kwargs: Other engine parameters
        """
        super().__init__(**kwargs)
        
        # Replace rule-based detector with ML detector
        self.ml_detector = ml_detector
        self.use_ml = True
        
        # Keep track of features for ML
        self.feature_buffer = []
        
    def process_bar(self, data: pd.DataFrame):
        """Process bar using ML regime detection"""
        if len(data) < self.regime_detector.warm_up_bars:
            return None
        
        # Load precomputed features if available
        # For backtest, we'll use the test set features
        # We need to align the bar index with feature index
        
        # Quick implementation: Use parent's feature computation
        # but replace regime detection step
        
        # 1. Calculate Features (same as rule-based)
        from src.features.hurst import calculate_hurst_exponent
        from src.features.indicators import calculate_adx, calculate_volatility_ratio, calculate_atr
        from src.execution.signals import SignalType
        from src.risk.sizing import calculate_position_size
        
        window_size = 300
        window_data = data.iloc[-window_size:]
        
        hurst = calculate_hurst_exponent(window_data['close'].values, window=min(len(window_data), 300))
        adx = calculate_adx(window_data, period=14).iloc[-1]
        vol_ratio = calculate_volatility_ratio(window_data).iloc[-1]
        
        # 2. FAKE regime detection for now (TODO: proper integration)
        # For this demo, we'll just show the framework
        # In reality, we'd need to compute all 20 features and call ML detector
        
        # Use rule-based as fallback for now
        from src.features.regime import MarketFeatures
        features = MarketFeatures(hurst=hurst, adx=adx, vol_ratio=vol_ratio)
        regime = self.regime_detector.update(features)
        
        # 3. Select Strategy
        strategy = self.strategies[regime]
        
        # 4. Generate Signal
        signal = strategy.generate_signal(data)
        
        # 5. Apply Risk Management
        if signal.type in [SignalType.BUY, SignalType.SELL]:
            atr = calculate_atr(window_data, period=14).iloc[-1]
            size = calculate_position_size(
                account_balance=self.account_balance,
                risk_per_trade=0.01,
                atr_value=atr,
                atr_multiplier=2.0
            )
            
            if signal.metadata is None:
                signal.metadata = {}
            signal.metadata['position_size'] = size
            signal.metadata['atr'] = atr
        
        if signal.metadata is None:
            signal.metadata = {}
        signal.metadata['regime'] = regime.value
        
        return signal


def run_comparative_backtest():
    """Run backtest comparing ML vs Rule-Based"""
    print("ML Regime Backtest: Ensemble vs Rule-Based")
    print("=" * 60)
    
    # Load historical data
    print("\n1. Loading historical data...")
    
    # Use BTC hourly data
    btc_ohlcv = pd.read_parquet("data/BTC_USD/ohlcv_hourly.parquet")
    
    # Use last 90 days for backtest (as per plan)
    # 90 days * 24 hours = 2160 bars
    backtest_bars = 2160
    backtest_data = btc_ohlcv.iloc[-backtest_bars:]
    
    print(f"   Loaded {len(backtest_data)} bars")
    print(f"   Date range: {backtest_data.index[0]} to {backtest_data.index[-1]}")
    
    # Initialize detectors
    print("\n2. Initializing regime detectors...")
    
    # Rule-based engine
    rule_engine = TradingEngine(warm_up_bars=300, account_balance=10000)
    print("   ✓ Rule-based RegimeDetector ready")
    
    # ML engine
    # Note: This is a DEMO implementation
    # Full integration requires computing all 20 features for each bar
    # which we haven't done here (we'd need to run FeatureEngine)
    
    print("   ⚠ ML detector integration incomplete (see notes below)")
    
    # Initialize WFA
    print("\n3. Running Walk-Forward Analysis...")
    print("   Configuration:")
    print("     Train Window: 720 bars (30 days)")
    print("     Test Window:  240 bars (10 days)")
    print("     Step Size:    240 bars")
    
    wfa_rule = WalkForwardAnalysis(rule_engine)
    
    results_rule = wfa_rule.run(
        backtest_data,
        train_window=720,
        test_window=240,
        step=240
    )
    
    print("\n4. Results Comparison")
    print("=" * 60)
    
    # Rule-Based Results
    print("\n📊 RULE-BASED REGIME DETECTOR")
    print("-" * 60)
    metrics_rule = results_rule['aggregate_metrics']
    print(f"  Total Return:  {metrics_rule.get('Total Return', 0)*100:.2f}%")
    print(f"  Sharpe Ratio:  {metrics_rule.get('Sharpe Ratio', 0):.2f}")
    print(f"  Max Drawdown:  {metrics_rule.get('Max Drawdown', 0)*100:.2f}%")
    print(f"  Calmar Ratio:  {metrics_rule.get('Calmar Ratio', 0):.2f}")
    
    # Window results
    print("\n  Window Performance:")
    for i, res in enumerate(results_rule['window_results']):
        print(f"    Window {i+1}: PnL = ${res['pnl']:.2f}")
    
    # ML Results (placeholder)
    print("\n📊 ML ENSEMBLE REGIME DETECTOR")
    print("-" * 60)
    print("  ⚠️ NOT IMPLEMENTED YET")
    print("\n  Reason:")
    print("    - Requires computing all 20 features for each bar")
    print("    - Current backtest uses raw OHLCV only")
    print("    - Need to run FeatureEngine on backtest_data first")
    
    print("\n" + "=" * 60)
    print("IMPLEMENTATION NOTES")
    print("=" * 60)
    print("""
To complete the ML backtest integration:

1. Compute Features Pre-Backtest:
   - Run FeatureEngine.compute_features() on backtest_data
   - Store in-memory or as temporary file
   
2. Modify MLTradingEngine.process_bar():
   - Look up precomputed features by bar index
   - Create sequence (last 50 bars of features)
   - Call ml_detector.detect_regime(features)
   - Use ML regime for strategy selection
   
3. Run Comparative WFA:
   - wfa_rule = WalkForwardAnalysis(rule_engine)
   - wfa_ml = WalkForwardAnalysis(ml_engine)
   - Compare metrics side-by-side
   
4. Analyze Regime Transitions:
   - Track regime changes per detector
   - Compare flickering (rapid regime switches)
   - Measure regime agreement rate
   
Current Status:
✅ Framework complete
✅ Rule-based backtest works
❌ ML integration requires feature computation
❌ Comparative analysis pending

Estimated work: 2-3 hours to complete full integration
""")
    
    # Save results
    print("\n5. Saving results...")
    
    with open("reports/backtest_rule_based.json", "w") as f:
        json.dump({
            "metrics": metrics_rule,
            "windows": results_rule['window_results']
        }, f, indent=2, default=str)
    
    print("   ✓ Saved to reports/backtest_rule_based.json")
    
    print("\n✅ Backtest framework complete!")
    print("⚠️ Full ML comparison pending feature computation")


if __name__ == "__main__":
    run_comparative_backtest()
