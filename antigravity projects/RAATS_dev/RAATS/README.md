# RAATS - Regime-Adaptive Algorithmic Trading System

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-Proprietary-red.svg)](LICENSE)

A sophisticated algorithmic trading system that adapts strategies based on ML-powered market regime classification. Features ensemble learning (LightGBM + LSTM) with automatic fallback to rule-based detection.

## 🚀 Features

### Core Capabilities

- **ML Ensemble Regime Detection**: LightGBM + LSTM achieving 92.63% accuracy
- **Automatic Fallback**: Graceful degradation to rule-based detection on errors
- **4 Market Regimes**: Quiet Trend, Volatile Trend, Quiet Range, Noise
- **Production-Ready**: Error tracking, health checks, model versioning, rollback support
- **Low Latency**: p99 <20ms inference time (target: <100ms)

### Technical Features

- **20 Technical Features**: Hurst exponent, ADX, ATR, volatility metrics, momentum indicators
- **Hysteresis State Machine**: Prevents regime flickering
- **GPU Acceleration**: CUDA support for ML inference
- **Structured Logging**: JSON formatter with prediction tracking
- **Model Versioning**: Structured model management with metadata

## 📊 Performance

| Metric | Target | Achieved |
|--------|--------|----------|
| Accuracy | >90% | **92.63%** |
| Latency (p99) | <100ms | **<20ms** |
| Error Rate | <5% | **0%** |
| Availability | >99% | **100%** |

## 🛠️ Installation

### Prerequisites

- Python 3.8+
- NVIDIA GPU with CUDA (optional, for ML acceleration)
- 8GB+ RAM

### Setup

```bash
# Clone repository
git clone https://github.com/YOUR_USERNAME/RAATS.git
cd RAATS

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# or: source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt
pip install -r requirements_ml.txt  # For ML features
```

## 🎯 Quick Start

### 1. Run Health Check

```bash
python health_check.py
```

### 2. Test Edge Cases

```bash
python test_edge_cases.py
```

### 3. Run Staging Engine (Paper Trading)

```bash
python -m src.execution.run_staging
```

### 4. Monitor Predictions

```bash
# View recent predictions
tail -f logs/predictions.csv

# Monitor main log
tail -f raats_debug.log
```

## 📖 Usage

### ML Regime Detection

```python
from src.ml.ml_regime_detector import MLRegimeDetector
import pandas as pd

# Initialize detector (loads v1.0.0 ensemble)
detector = MLRegimeDetector(warm_up_bars=300)

# Load OHLCV data
ohlcv = pd.read_parquet('data/BTC-USD/1h.parquet')

# Detect regime
regime = detector.update(ohlcv)
print(f"Current Regime: {regime.value}")

# Get statistics
stats = detector.get_stats()
print(f"ML Usage: {stats['ml_percentage']:.1f}%")
```

### Rule-Based Detection (Fallback)

```python
from src.features.regime import RegimeDetector, MarketFeatures
from src.features.hurst import calculate_hurst_exponent
from src.features.indicators import calculate_adx, calculate_volatility_ratio

# Calculate features
hurst = calculate_hurst_exponent(df['close'].values, window=300)
adx = calculate_adx(df, period=14).iloc[-1]
vol_ratio = calculate_volatility_ratio(df).iloc[-1]

# Detect regime
detector = RegimeDetector()
features = MarketFeatures(hurst=hurst, adx=adx, vol_ratio=vol_ratio)
regime = detector.update(features)
```

## 🏗️ Project Structure

```
RAATS/
├── src/
│   ├── ml/              # ML models, feature engine, error tracking
│   ├── data/            # OHLCV loading, preprocessing, storage
│   ├── features/        # Hurst, ADX, regime detection
│   ├── execution/       # Trading engine, staging runner
│   ├── strategies/      # Trading strategies
│   ├── risk/            # Position sizing, risk management
│   └── reporting/       # Metrics and reports
├── models/
│   ├── current_version.txt
│   └── v1.0.0/          # Model files, metadata, scaler
├── tests/               # Unit and integration tests
├── logs/                # Predictions, debug logs
├── DEPLOYMENT.md        # Staging deployment guide
└── README.md
```

## 🧠 Regime Logic

| Regime | Criteria | Strategy | ML Strength |
|--------|----------|----------|-------------|
| **QUIET TREND** | H>0.6 AND ADX>25 AND Vol<1.2 | Trend Following (aggressive) | ⭐⭐⭐ |
| **VOLATILE TREND** | H>0.6 AND ADX>25 AND Vol>1.2 | Trend Following (defensive) | ⭐⭐⭐⭐ LSTM excels |
| **QUIET RANGE** | H<0.4 AND ADX<20 AND Vol<1.0 | Mean Reversion | ⭐⭐⭐⭐⭐ LightGBM perfect |
| **NOISE** | (Vol>1.5 AND ADX<20) OR (0.4<H<0.6) | Preservation (cash) | ⭐⭐ |

## 🚢 Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for comprehensive staging deployment guide.

**Quick Deploy**:

```bash
# 1. Verify system
python health_check.py

# 2. Run staging engine
python -m src.execution.run_staging

# 3. Monitor for 1 week
tail -f logs/predictions.csv
```

## 🧪 Testing

```bash
# Run all tests
pytest

# Run specific test suite
pytest tests/unit/ -v
pytest tests/integration/ -v

# Edge case tests
python test_edge_cases.py

# Coverage report
pytest --cov=src --cov-report=html
```

## 📈 Model Versioning

```bash
# Check current version
cat models/current_version.txt

# Rollback to previous version
python rollback_model.py --version v0.9.0

# View model metadata
cat models/v1.0.0/metadata.json
```

## 🔧 Configuration

Edit `src/config/parameters.yaml`:

- Regime detection thresholds
- Risk parameters
- Position sizing multipliers
- Validation settings

## 📊 Monitoring

### Key Metrics

- **Prediction Latency**: Track in `logs/predictions.csv`
- **Error Rate**: Auto-disables ML if >5% in 60min window
- **Regime Distribution**: Should vary with market conditions
- **ML vs Fallback**: Target >80% ML predictions

### Health Check

```bash
python health_check.py
```

## 🛡️ Resilience Features

- **Automatic Fallback**: Switches to rule-based on ML errors
- **Error Rate Tracking**: Auto-disables ML if error rate >5%
- **Input Validation**: Detects NaN/Inf values
- **Graceful Degradation**: Handles insufficient data
- **Model Rollback**: Quick revert to previous version

## 🗺️ Roadmap

- [x] Phase 1-3: MVP (Regime Detection)
- [x] ML Ensemble (LightGBM + LSTM)
- [x] Production Hardening (Resilience, Monitoring, Versioning)
- [x] Staging Deployment
- [ ] Phase 4: Strategy Execution
- [ ] Phase 5: Dynamic Position Sizing
- [ ] Phase 6: Walk-Forward Validation
- [ ] Phase 7: Production Deployment

## 📄 License

Proprietary - Internal Use Only

## 👥 Contributing

Internal project. Contact RAATS Development Team for access.

## 📞 Support

For issues or questions:

- Check logs: `raats_debug.log`, `logs/predictions.csv`
- Run health check: `python health_check.py`
- Review tests: `python test_edge_cases.py`

---

**Built with**: Python, PyTorch, LightGBM, pandas, TA-Lib
