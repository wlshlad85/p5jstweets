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

# Load or download real market data
print("Loading market data...")
symbol = "BTC-USD"
try:
    from src.data.loader import OHLCVLoader
    from src.data.downloader import MarketDataDownloader
    
    # Check if data exists, if not download
    loader = OHLCVLoader()
    try:
        df = loader.load(symbol, timeframe="1h")
        print(f"✓ Loaded existing data for {symbol}")
    except FileNotFoundError:
        print(f"Data not found for {symbol}, downloading...")
        downloader = MarketDataDownloader()
        df = downloader.download_data(symbol, interval="1h")
        print(f"✓ Downloaded and loaded data for {symbol}")

    # Use last 500 bars for the single-point demo to match previous scale
    full_df = df
    df = df.iloc[-500:]
    
except Exception as e:
    print(f"Error loading data: {e}")
    print("Falling back to synthetic data...")
    # Fallback to synthetic if anything fails
    np.random.seed(42)
    n = 500
    trend = np.arange(n) * 0.3
    noise = np.random.randn(n) * 5
    close_prices = 100 + trend + noise
    dates = pd.date_range('2023-01-01', periods=n, freq='1h', tz='UTC')
    df = pd.DataFrame({
        'open': close_prices - np.random.uniform(0, 2, n),
        'high': close_prices + np.random.uniform(2, 8, n),
        'low': close_prices - np.random.uniform(2, 8, n),
        'close': close_prices,
        'volume': np.random.uniform(1000, 5000, n)
    }, index=dates)

print(f"✓ Using {len(df)} bars of data for initial analysis")
print()

# Initialize Trading Engine
print("Initializing Trading Engine...")
from src.execution.engine import TradingEngine

engine = TradingEngine(warm_up_bars=0) # Skip warm-up for demo

print("Running Strategy Execution...")
print("=" * 60)

# Run engine on the data
signals = []
for i in range(max(300, len(df)-100), len(df)):
    # Simulate real-time feed by slicing data up to current bar
    current_data = df.iloc[:i+1]
    
    signal = engine.process_bar(current_data)
    if signal:
        signals.append(signal)

# Display last few signals
print(f"Generated {len(signals)} signals over the test period.")
print("\nRecent Signals:")
for signal in signals[-10:]:
    print(f"  {signal}")
    if signal.metadata and 'position_size' in signal.metadata:
        size = signal.metadata['position_size']
        atr = signal.metadata.get('atr', 0)
        print(f"    → Position Size: {size:.4f} units (ATR: {atr:.2f})")

print()
print("=" * 60)
print("✓ Phase 5 Demo Complete!")
print("=" * 60)
print()
print("Next Steps:")
print("  1. Run unit tests: pytest tests/unit/ -v")
print("  2. Run integration tests: pytest tests/integration/ -v")
print("  3. Proceed to Phase 6: Validation (Walk-Forward Analysis)")
print()
