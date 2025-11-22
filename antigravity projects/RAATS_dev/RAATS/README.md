# RAATS - Regime-Adaptive Algorithmic Trading System

A sophisticated backtesting system that adapts trading strategies based on market regime classification.

## Features

- **Regime Detection**: Automatically classifies markets into 4 regimes (Quiet Trend, Volatile Trend, Quiet Range, Noise)
- **Hurst Exponent**: Measures market persistence/anti-persistence for regime classification
- **Technical Indicators**: ADX, ATR, Volatility Ratio for trend strength and volatility measurement
- **Hysteresis State Machine**: Prevents regime flickering (FR-003)
- **Data Quality**: Forward-fill gaps ≤3 bars, reject if >10% missing (FR-013)
- **SQLite Storage**: Persistent storage for trades, portfolio state, and regime history
- **Structured Logging**: JSON formatter for production monitoring

## MVP Status (Phase 1-3 Complete)

✅ **Setup**: Project structure, dependencies, configuration  
✅ **Foundational**: Data loading, preprocessing, storage, logging  
✅ **US1 Regime Detection**: Hurst, ADX, RegimeDetector with hysteresis  

**24/24 MVP tasks complete** (T001-T024)

## Installation

```bash
# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# or: source venv/bin/activate  # Linux/Mac

# Install TA-Lib first (Windows - download pre-built wheel)
# From: https://github.com/cgohlke/talib-build/releases
pip install TA_Lib-0.4.XX-cpXX-cpXX-win_amd64.whl

# Install other dependencies
pip install -r requirements.txt
```

## Quick Start

### 1. Run MVP Demo

```bash
python demo_mvp.py
```

This demonstrates regime detection on synthetic data.

### 2. Run Tests

```bash
# Unit tests
pytest tests/unit/ -v

# Integration tests
pytest tests/integration/ -v

# Coverage report
pytest --cov=src --cov-report=html
# View htmlcov/index.html
```

### 3. Use Regime Detector

```python
from src.features import (
    calculate_hurst_exponent,
    calculate_adx,
    calculate_volatility_ratio,
    RegimeDetector,
    MarketFeatures
)
from src.data import load_ohlcv

# Load data
df = load_ohlcv('data/BTC-USD/1h.parquet')

# Calculate features
hurst = calculate_hurst_exponent(df['close'].values, window=300)
adx = calculate_adx(df, period=14).iloc[-1]
vol_ratio = calculate_volatility_ratio(df).iloc[-1]

# Detect regime
detector = RegimeDetector()
features = MarketFeatures(hurst=hurst, adx=adx, vol_ratio=vol_ratio)
regime = detector.update(features)

print(f"Current Regime: {regime.value}")
```

## Project Structure

```
RAATS/
├── src/
│   ├── data/          # OHLCV loading, preprocessing, SQLite storage
│   ├── features/      # Hurst, ADX, regime detection
│   ├── config/        # YAML parameters, logging setup
│   ├── strategies/    # (Future) Trading strategies
│   ├── risk/          # (Future) Position sizing, correlation
│   ├── execution/     # (Future) Backtesting engine
│   ├── validation/    # (Future) Walk-Forward Analysis, Monte Carlo
│   └── reporting/     # (Future) Metrics and reports
├── tests/
│   ├── unit/          # Unit tests (TDD)
│   └── integration/   # Integration tests
├── specs/             # Design documents
├── data/              # Parquet files (OHLCV data)
└── docs/              # Documentation
```

## Regime Logic

| Regime | Criteria | Strategy |
|--------|----------|----------|
| **QUIET TREND** | H>0.6 AND ADX>25 AND Vol<1.2 | Trend Following (aggressive) |
| **VOLATILE TREND** | H>0.6 AND ADX>25 AND Vol>1.2 | Trend Following (defensive) |
| **QUIET RANGE** | H<0.4 AND ADX<20 AND Vol<1.0 | Mean Reversion |
| **NOISE** | (Vol>1.5 AND ADX<20) OR (0.4<H<0.6) | Preservation (cash) |

## Configuration

Edit `src/config/parameters.yaml` to adjust:

- Regime detection thresholds
- Risk parameters
- Position sizing multipliers
- Validation settings (WFA, Monte Carlo)

## Development

### Constitution Principles

1. **Data-Driven Truth**: All decisions based on quantifiable metrics
2. **Validation-First**: TDD required, WFE >0.6, 90% test coverage
3. **Regime Logic Integrity**: Hysteresis prevents flickering
4. **Simplicity Over Sophistication**: Linear pipeline, no microservices
5. **Observable and Testable**: Structured logging, independent tests

### Next Phases

- **Phase 4 (US2)**: Strategy Execution (Trend Following, Mean Reversion)
- **Phase 5 (US3)**: Dynamic Position Sizing (Inverse Volatility + Regime Multipliers)
- **Phase 6 (US4)**: Validation (Walk-Forward Analysis, Monte Carlo)
- **Phase 7**: Reporting & Visualization
- **Phase 8**: Execution Engine (Integration)
- **Phase 9**: Polish & Production Readiness

## Testing

All tests follow TDD methodology (tests written FIRST):

```bash
# Run specific test file
pytest tests/unit/test_hurst.py -v
pytest tests/unit/test_regime.py -v

# Run with coverage
pytest --cov=src --cov-fail-under=90
```

## License

Proprietary - Internal Use Only

## Author

RAATS Development Team
