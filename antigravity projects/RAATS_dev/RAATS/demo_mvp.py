"""RAATS MVP Demo - Regime Detection

Demonstrates the regime classifier on synthetic data.
Run this to validate the MVP implementation (T001-T024).
"""
import numpy as np
import pandas as pd
import sys
sys.path.insert(0, 'src')

from features import (
    calculate_hurst_exponent,
    calculate_adx,
    calculate_volatility_ratio,
    RegimeDetector,
    RegimeState,
    MarketFeatures
)

print("=" * 60)
print("RAATS MVP Demo - Regime Detection System")
print("=" * 60)
print()

# Generate synthetic OHLCV data
print("Generating synthetic market data...")
np.random.seed(42)
n = 500

# Create trending data
trend = np.arange(n) * 0.3
noise = np.random.randn(n) * 5
close_prices = 100 + trend + noise

dates = pd.date_range('2023-01-01', periods=n, freq='1H', tz='UTC')
df = pd.DataFrame({
    'open': close_prices - np.random.uniform(0, 2, n),
    'high': close_prices + np.random.uniform(2, 8, n),
    'low': close_prices - np.random.uniform(2, 8, n),
    'close': close_prices,
    'volume': np.random.uniform(1000, 5000, n)
}, index=dates)

print(f"✓ Generated {len(df)} bars of OHLCV data")
print()

# Calculate features
print("Calculating market features...")
hurst = calculate_hurst_exponent(df['close'].values, window=300)
adx = calculate_adx(df, period=14).iloc[-1]
vol_ratio = calculate_volatility_ratio(df).iloc[-1]

print(f"  Hurst Exponent: {hurst:.3f}")
print(f"  ADX: {adx:.1f}")
print(f"  Volatility Ratio: {vol_ratio:.2f}")
print()

# Classify regime
print("Detecting regime...")
detector = RegimeDetector(warm_up_bars=0)  # Skip warm-up for demo
features = MarketFeatures(hurst=hurst, adx=adx, vol_ratio=vol_ratio)
regime = detector.update(features)

print(f"  Detected Regime: {regime.value}")
print()

# Interpret results
print("Regime Logic:")
print("  QUIET_TREND: H>0.6 AND ADX>25 AND Vol<1.2")
print("  VOLATILE_TREND: H>0.6 AND ADX>25 AND Vol>1.2")
print("  QUIET_RANGE: H<0.4 AND ADX<20 AND Vol<1.0")
print("  NOISE: (Vol>1.5 AND ADX<20) OR (0.4<H<0.6)")
print()

# Regime implications
regime_strategies = {
    RegimeState.QUIET_TREND: "→ Strategy: Trend Following (EMA Crossover, Donchian)",
    RegimeState.VOLATILE_TREND: "→ Strategy: Trend Following (Reduced Size)",
    RegimeState.QUIET_RANGE: "→ Strategy: Mean Reversion (RSI, Bollinger Bands)",
    RegimeState.NOISE: "→ Strategy: Preservation (Cash, No Trades)"
}

print(f"Recommended Action:")
print(f"  {regime_strategies[regime]}")
print()

# Test regime detection over time series
print("=" * 60)
print("Time Series Regime Classification (Last 100 bars)")
print("=" * 60)
print()

regimes_over_time = []
window_size = 300

for i in range(max(window_size,len(df)-100), len(df)):
    window_data = df.iloc[i-window_size:i+1]
    
    h = calculate_hurst_exponent(window_data['close'].values, window=window_size)
    a = calculate_adx(window_data, period=14).iloc[-1]
    v = calculate_volatility_ratio(window_data).iloc[-1]
    
    detector_ts = RegimeDetector(warm_up_bars=0)
    f = MarketFeatures(hurst=h, adx=a, vol_ratio=v)
    r = detector_ts.update(f)
    
    regimes_over_time.append(r)

# Count regime distribution
from collections import Counter
regime_counts = Counter(regimes_over_time)

print("Regime Distribution:")
for regime_state, count in regime_counts.most_common():
    pct = (count / len(regimes_over_time)) * 100
    print(f"  {regime_state.value:20s}: {count:3d} bars ({pct:5.1f}%)")
print()

# Validate warm-up period
print("=" * 60)
print("Testing Warm-Up Period (FR-012)")
print("=" * 60)
print()

detector_warmup = RegimeDetector(warm_up_bars=300)
print(f"Warm-up requirement: {detector_warmup.warm_up_bars} bars")
print()

# Test with bars < 300
for i in range(5):
    features_warmup = MarketFeatures(hurst=0.7, adx=30, vol_ratio=1.0)
    regime_warmup = detector_warmup.update(features_warmup)
    print(f"  Bar {detector_warmup.bar_count}: {regime_warmup.value}")

print(f"  ...")
print(f"  (All bars < 300 should be NOISE)")
print()

print("=" * 60)
print("✓ MVP Demo Complete!")
print("=" * 60)
print()
print("Next Steps:")
print("  1. Run unit tests: pytest tests/unit/ -v")
print("  2. Run integration tests: pytest tests/integration/ -v")
print("  3. Test on real BTC-USD data")
print("  4. Continue with Phase 4: Strategy Execution (US2)")
print()
