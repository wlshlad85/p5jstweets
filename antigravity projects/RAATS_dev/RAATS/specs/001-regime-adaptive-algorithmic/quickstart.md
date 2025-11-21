# RAATS Quickstart Guide

**Feature**: Regime-Adaptive Algorithmic Trading System  
**Last Updated**: 2025-11-21

## Prerequisites

- Python 3.10 or later
- pip or uv for package management
- Git (for cloning repository)

## Installation

### 1. Clone the Repository

```bash
git clone <repo-url>
cd RAATS
git checkout 001-regime-adaptive-algorithmic
```

### 2. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

#### Core Dependencies

```bash
pip install pandas numpy scipy pyarrow pyyaml
```

#### Technical Analysis

**Option A: TA-Lib (Recommended)**

Windows:

```bash
# Download pre-built wheel from: https://github.com/cgohlke/talib-build/releases
pip install TA_Lib-0.4.XX-cpXX-cpXX-win_amd64.whl
```

Linux/Mac:

```bash
# Install system library first
sudo apt-get install ta-lib  # Debian/Ubuntu
# or
brew install ta-lib  # macOS

# Then install Python bindings
pip install TA-Lib
```

**Option B: pandas-ta (Fallback)**

If TA-Lib installation fails:

```bash
pip install pandas-ta
```

#### Exchange Connectivity (Optional for live trading)

```bash
pip install ccxt
```

#### Testing

```bash
pip install pytest pytest-cov
```

### 4. Verify Installation

```bash
python -c "import pandas, numpy, scipy, talib; print('All dependencies installed!')"
```

## Project Structure

```
RAATS/
├── src/
│   ├── data/           # Data loading and storage
│   ├── features/       # Hurst, ADX, regime detection
│   ├── strategies/     # Trend, mean reversion, preservation
│   ├── risk/           # Position sizing, correlation filter
│   ├── execution/      # Trading engine, broker integration
│   └── validation/     # WFA, Monte Carlo
├── tests/
│   ├── unit/           # Unit tests for calculations
│   └── integration/    # End-to-end pipeline tests
├── data/               # Parquet files (OHLCV data)
├── specs/              # Design documents
└── config/             # Configuration files (YAML)
```

## Quick Start (Backtesting)

### Step 1: Prepare Sample Data

Create `data/BTC-USD/1h.parquet` with sample OHLCV data:

```python
import pandas as pd
import numpy as np

# Generate synthetic data (replace with real data for production)
dates = pd.date_range('2023-01-01', '2025-01-01', freq='1H', tz='UTC')
np.random.seed(42)

df = pd.DataFrame({
    'open': 40000 + np.cumsum(np.random.randn(len(dates)) * 100),
    'close': 40000 + np.cumsum(np.random.randn(len(dates)) * 100),
}, index=dates)

df['high'] = df[['open', 'close']].max(axis=1) + np.random.rand(len(df)) * 50
df['low'] = df[['open', 'close']].min(axis=1) - np.random.rand(len(df)) * 50
df['volume'] = np.random.rand(len(df)) * 1000

df.to_parquet('data/BTC-USD/1h.parquet', engine='pyarrow')
print(f"Created sample data: {len(df)} bars")
```

### Step 2: Calculate Features

```python
from src.features.hurst import calculate_hurst
from src.features.indicators import calculate_adx, calculate_volatility_ratio

# Load data
df = pd.read_parquet('data/BTC-USD/1h.parquet')

# Calculate features
df['hurst'] = df['close'].rolling(200).apply(lambda x: calculate_hurst(x.values))
df['adx'] = calculate_adx(df, period=14)
df['vol_ratio'] = calculate_volatility_ratio(df)

print(df[['close', 'hurst', 'adx', 'vol_ratio']].tail())
```

### Step 3: Detect Regimes

```python
from src.features.regime import RegimeDetector, RegimeFeatures

detector = RegimeDetector()

for idx, row in df.iterrows():
    features = RegimeFeatures(
        hurst=row['hurst'],
        adx=row['adx'],
        volatility_ratio=row['vol_ratio']
    )
    regime = detector.detect(features, idx)
    df.loc[idx, 'regime'] = regime.state.value

print(df['regime'].value_counts())
```

### Step 4: Run Backtest

```python
from src.validation.wfa import walk_forward_analysis

results = walk_forward_analysis(
    data=df,
    in_sample_months=12,
    out_sample_months=3
)

print(f"Walk-Forward Efficiency: {results['wfe']:.2f}")
print(f"Out-of-Sample Sharpe: {results['sharpe']:.2f}")
```

## Configuration

Edit `src/config/parameters.yaml`:

```yaml
# Regime Detection Thresholds
regime:
  hurst_trend: 0.6
  hurst_range: 0.4
  adx_trend: 25
  adx_exit: 20
  vol_high: 1.2
  vol_low: 1.0

# Position Sizing
risk:
  base_risk_pct: 0.02  # 2% per trade
  regime_multipliers:
    QUIET_TREND: 1.5
    QUIET_RANGE: 1.0
    VOLATILE_TREND: 0.6
    NOISE: 0.0

# Portfolio Risk
portfolio:
  max_correlation: 0.7
  max_drawdown_pct: 0.35  # 35%
```

## Running Tests

### Unit Tests

```bash
pytest tests/unit/ -v
```

### Integration Tests

```bash
pytest tests/integration/ -v
```

### Coverage Report

```bash
pytest --cov=src --cov-report=html
# Open htmlcov/index.html in browser
```

## Development Workflow

### 1. Implement a Feature Module

Example: Implementing Hurst Exponent

```python
# src/features/hurst.py
import numpy as np

def calculate_hurst(prices: np.ndarray, window: int = 100) -> float:
    """
    Calculate Hurst Exponent using R/S method.
    
    Args:
        prices: Price series
        window: Rolling window size
    
    Returns:
        Hurst exponent [0.0, 1.0]
    """
    # TODO: Implement R/S method
    pass
```

### 2. Write Tests First (TDD)

```python
# tests/unit/test_hurst.py
def test_random_walk_hurst():
    """Brownian motion should have H ≈ 0.5"""
    np.random.seed(42)
    prices = np.cumsum(np.random.randn(1000))
    hurst = calculate_hurst(prices)
    assert 0.45 < hurst < 0.55

def test_trending_hurst():
    """Trending series should have H > 0.6"""
    prices = np.arange(1000) + np.random.randn(1000) * 10
    hurst = calculate_hurst(prices)
    assert hurst > 0.6
```

### 3. Implement Feature

Make tests pass.

### 4. Verify Constitution Compliance

- [x] **Data-Driven**: Uses statistical calculation
- [x] **Testable**: Unit tests validate behavior
- [x] **Observable**: Returns concrete value
- [x] **Simple**: Single-purpose function

## Troubleshooting

### TA-Lib Installation Fails

**Solution**: Use pandas-ta as fallback

```python
# Replace in src/features/indicators.py
try:
    import talib as ta
except ImportError:
    import pandas_ta as ta
    print("Warning: Using pandas-ta instead of TA-Lib (slower)")
```

### "No Module Named 'src'"

**Solution**: Add project root to PYTHONPATH

```bash
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
# Or on Windows PowerShell:
$env:PYTHONPATH = "$env:PYTHONPATH;$(pwd)"
```

### Data Gaps in OHLCV

**Solution**: Use forward-fill with validation

```python
df = pd.read_parquet('data/BTC-USD/1h.parquet')
df = df.ffill(limit=10)  # Forward-fill max 10 bars
gaps = df.isnull().sum()
if gaps.any():
    print(f"Warning: {gaps.sum()} gaps remain after forward-fill")
```

## Next Steps

1. **Phase 2**: Generate detailed task breakdown using `/speckit.tasks`
2. **Implementation**: Execute tasks using `/speckit.implement`
3. **Validation**: Run WFA and Monte Carlo stress tests
4. **Live Deployment**: Integrate with CCXT for real exchange connectivity

## Resources

- [Spec Document](./spec.md)
- [Implementation Plan](./plan.md)
- [Data Model](./data-model.md)
- [Research Notes](./research.md)

## Support

For questions or issues, refer to:

- Constitution: `.specify/memory/constitution.md`
- Project README: `README.md`
