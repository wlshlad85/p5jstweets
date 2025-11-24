#!/usr/bin/env python
"""Complete ML Backtest Integration

Step 1: Compute features for backtest period
Step 2: Run ML vs Rule-Based comparative backtest
Step 3: Generate full report
"""
import pandas as pd
import numpy as np
from pathlib import Path
import json
from typing import Dict
import sys

from src.ml.feature_engine import FeatureEngine
from src.features.regime import RegimeDetector, RegimeState
from production_regime_detector import ProductionRegimeDetector
from src.execution.engine import TradingEngine
from src.validation.wfa import WalkForwardAnalysis

print("=" * 70)
print("STEP 1: Computing Features for Backtest Period")
print("=" * 70)

# Load BTC hourly data
print("\n1.1 Loading BTC hourly data...")
btc_ohlcv = pd.read_parquet("data/BTC_USD/ohlcv_hourly.parquet")

# Use last 90 days (2160 bars)
backtest_bars = 2160
backtest_data = btc_ohlcv.iloc[-backtest_bars:].copy()

print(f"   Loaded {len(backtest_data)} bars")
print(f"   Date range: {backtest_data.index[0]} to {backtest_data.index[-1]}")

# Compute features
print("\n1.2 Computing 20 features...")
print("   This may take a few minutes...")

feature_engine = FeatureEngine()
features_df = feature_engine.compute_features(backtest_data)

print(f"   ✓ Features computed: {features_df.shape}")
print(f"   ✓ Feature columns: {len(features_df.columns)}")

# Save temporarily
features_df.to_hdf("temp_backtest_features.h5", key='features', mode='w')
print("   ✓ Saved to temp_backtest_features.h5")

print("\n" + "=" * 70)
print("STEP 2: Modifying Trading Engines")
print("=" * 70)

class MLTradingEngine(TradingEngine):
    """Trading Engine using ML Regime Detector with precomputed features"""
    
    def __init__(self, ml_detector: ProductionRegimeDetector, 
                 features_df: pd.DataFrame, **kwargs):
        super().__init__(**kwargs)
        self.ml_detector = ml_detector
        self.features_df = features_df
        self.current_index = 0
        
    def process_bar(self, data: pd.DataFrame):
        """Process bar using ML regime detection with precomputed features"""
        if len(data) < self.regime_detector.warm_up_bars:
            return None
        
        # Get current bar timestamp
        current_timestamp = data.index[-1]
        
        # Find corresponding features
        try:
            # Get index in features dataframe
            feature_idx = self.features_df.index.get_loc(current_timestamp)
            
            # Need sequence of 50 bars
            seq_len = self.ml_detector.sequence_length
            if feature_idx < seq_len:
                return None  # Not enough history
            
            # Extract feature sequence
            feature_sequence = self.features_df.iloc[feature_idx - seq_len + 1:feature_idx + 1].values
            
            # Detect regime using ML
            regime = self.ml_detector.detect_regime(feature_sequence)
            
        except (KeyError, IndexError):
            # Fallback to rule-based if feature lookup fails
            from src.features.hurst import calculate_hurst_exponent
            from src.features.indicators import calculate_adx, calculate_volatility_ratio
            from src.features.regime import MarketFeatures
            
            window_data = data.iloc[-300:]
            hurst = calculate_hurst_exponent(window_data['close'].values, window=300)
            adx = calculate_adx(window_data, period=14).iloc[-1]
            vol_ratio = calculate_volatility_ratio(window_data).iloc[-1]
            
            features = MarketFeatures(hurst=hurst, adx=adx, vol_ratio=vol_ratio)
            regime = self.regime_detector.update(features)
        
        # 3. Select Strategy (same as parent)
        strategy = self.strategies[regime]
        
        # 4. Generate Signal
        signal = strategy.generate_signal(data)
        
        # 5. Apply Risk Management
        from src.execution.signals import SignalType
        from src.risk.sizing import calculate_position_size
        from src.features.indicators import calculate_atr
        
        if signal.type in [SignalType.BUY, SignalType.SELL]:
            window_data = data.iloc[-300:]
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

print("\n2.1 Initializing ML Regime Detector...")
ml_detector = ProductionRegimeDetector()
print("   ✓ ML Ensemble loaded")

print("\n2.2 Creating ML Trading Engine...")
ml_engine = MLTradingEngine(
    ml_detector=ml_detector,
    features_df=features_df,
    warm_up_bars=300,
    account_balance=10000
)
print("   ✓ ML Engine ready")

print("\n2.3 Creating Rule-Based Trading Engine...")
rule_engine = TradingEngine(warm_up_bars=300, account_balance=10000)
print("   ✓ Rule Engine ready")

print("\n" + "=" * 70)
print("STEP 3: Running Comparative Backtest")
print("=" * 70)

print("\n3.1 Configuration:")
print("   Train Window: 720 bars (30 days)")
print("   Test Window:  240 bars (10 days)")
print("   Step Size:    240 bars")
print("   Total Period: 90 days")

print("\n3.2 Running Rule-Based Backtest...")
wfa_rule = WalkForwardAnalysis(rule_engine)
results_rule = wfa_rule.run(
    backtest_data,
    train_window=720,
    test_window=240,
    step=240
)
print("   ✓ Complete")

print("\n3.3 Running ML Ensemble Backtest...")
wfa_ml = WalkForwardAnalysis(ml_engine)
results_ml = wfa_ml.run(
    backtest_data,
    train_window=720,
    test_window=240,
    step=240
)
print("   ✓ Complete")

print("\n" + "=" * 70)
print("STEP 4: Results Comparison")
print("=" * 70)

metrics_rule = results_rule['aggregate_metrics']
metrics_ml = results_ml['aggregate_metrics']

print("\n" + "=" * 70)
print("📊 RULE-BASED REGIME DETECTOR")
print("=" * 70)
print(f"Total Return:  {metrics_rule.get('Total Return', 0)*100:>7.2f}%")
print(f"Sharpe Ratio:  {metrics_rule.get('Sharpe Ratio', 0):>7.2f}")
print(f"Max Drawdown:  {metrics_rule.get('Max Drawdown', 0)*100:>7.2f}%")
print(f"Calmar Ratio:  {metrics_rule.get('Calmar Ratio', 0):>7.2f}")

print("\n" + "=" * 70)
print("🤖 ML ENSEMBLE REGIME DETECTOR")
print("=" * 70)
print(f"Total Return:  {metrics_ml.get('Total Return', 0)*100:>7.2f}%")
print(f"Sharpe Ratio:  {metrics_ml.get('Sharpe Ratio', 0):>7.2f}")
print(f"Max Drawdown:  {metrics_ml.get('Max Drawdown', 0)*100:>7.2f}%")
print(f"Calmar Ratio:  {metrics_ml.get('Calmar Ratio', 0):>7.2f}")

print("\n" + "=" * 70)
print("📈 COMPARISON")
print("=" * 70)

return_diff = (metrics_ml.get('Total Return', 0) - metrics_rule.get('Total Return', 0)) * 100
sharpe_diff = metrics_ml.get('Sharpe Ratio', 0) - metrics_rule.get('Sharpe Ratio', 0)
dd_diff = (metrics_ml.get('Max Drawdown', 0) - metrics_rule.get('Max Drawdown', 0)) * 100

print(f"Return Difference:   {return_diff:>+7.2f}%  {'✅' if return_diff > 0 else '❌'}")
print(f"Sharpe Difference:   {sharpe_diff:>+7.2f}   {'✅' if sharpe_diff > 0 else '❌'}")
print(f"Drawdown Difference: {dd_diff:>+7.2f}%  {'✅' if dd_diff > 0 else '❌'} (lower is better)")

# Determine winner
ml_wins = 0
ml_wins += 1 if metrics_ml.get('Total Return', 0) > metrics_rule.get('Total Return', 0) else 0
ml_wins += 1 if metrics_ml.get('Sharpe Ratio', 0) > metrics_rule.get('Sharpe Ratio', 0) else 0
ml_wins += 1 if metrics_ml.get('Max Drawdown', 0) > metrics_rule.get('Max Drawdown', 0) else 0

print("\n" + "="*70)
if ml_wins >= 2:
    print("🏆 WINNER: ML ENSEMBLE")
else:
    print("🏆 WINNER: RULE-BASED")
print("="*70)

# Window-by-window comparison
print("\n" + "="*70)
print("WINDOW-BY-WINDOW PERFORMANCE")
print("="*70)
print(f"{'Window':<10} {'Rule PnL':>12} {'ML PnL':>12} {'Winner':>12}")
print("-" * 70)

for i, (r, m) in enumerate(zip(results_rule['window_results'], results_ml['window_results'])):
    rule_pnl = r['pnl']
    ml_pnl = m['pnl']
    winner = "ML" if ml_pnl > rule_pnl else "Rule" if rule_pnl > ml_pnl else "Tie"
    print(f"Window {i+1:<3} ${rule_pnl:>11.2f} ${ml_pnl:>11.2f}   {winner:>8}")

print("\n" + "="*70)
print("STEP 5: Saving Results")
print("="*70)

# Save detailed report
report = {
    "summary": {
        "period": f"{backtest_data.index[0]} to {backtest_data.index[-1]}",
        "bars": len(backtest_data),
        "windows": len(results_rule['window_results']),
        "winner": "ML" if ml_wins >= 2 else "Rule-Based"
    },
    "rule_based": {
        "metrics": metrics_rule,
        "windows": results_rule['window_results']
    },
    "ml_ensemble": {
        "metrics": metrics_ml,
        "windows": results_ml['window_results']
    },
    "comparison": {
        "return_diff_pct": return_diff,
        "sharpe_diff": sharpe_diff,
        "drawdown_diff_pct": dd_diff,
        "ml_wins": ml_wins,
        "rule_wins": 3 - ml_wins
    }
}

with open("reports/backtest_ml_vs_rule_full.json", "w") as f:
    json.dump(report, f, indent=2, default=str)

print("✓ Saved to reports/backtest_ml_vs_rule_full.json")

# Clean up temp file
import os
try:
    os.remove("temp_backtest_features.h5")
    print("✓ Cleaned up temporary files")
except:
    pass

print("\n" + "="*70)
print("✅ COMPARATIVE BACKTEST COMPLETE")
print("="*70)
