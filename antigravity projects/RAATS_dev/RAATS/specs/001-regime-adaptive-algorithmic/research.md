# Research: RAATS Technology Stack

**Feature**: Regime-Adaptive Algorithmic Trading System
**Date**: 2025-11-21
**Phase**: Phase 0 - Outline & Research

## Executive Summary

This document consolidates research findings for the technology stack and implementation patterns for RAATS. All "NEEDS CLARIFICATION" items from the Technical Context have been resolved through targeted research.

## Core Technology Decisions

### Python 3.10+ for Quantitative Trading

**Decision**: Use Python 3.10 or later as the core language

**Rationale**:

- Industry standard for quantitative finance (95%+ of quant teams use Python)
- Rich ecosystem: NumPy/SciPy for numerical computation, Pandas for time-series, TA-Lib for technical indicators
- Match-case statements (Python 3.10+) are perfect for regime state machines
- Type hints (3.10+ improvements) enable better IDE support and catch errors early

**Alternatives Considered**:

- **C++**: Too low-level; development velocity would be 5-10x slower
- **R**: Poor deployment story; not suitable for production trading systems
- **Julia**: Immature ecosystem for trading; lacks battle-tested libraries like CCXT

**Best Practices**:

- Use type hints everywhere (`from __future__ import annotations`)
- Leverage dataclasses for regime states and trade signals
- Use `match-case` for regime classification logic

---

### NumPy & SciPy for Statistical Computation

**Decision**: Use NumPy for array operations and SciPy for statistical functions (Hurst Exponent)

**Rationale**:

- NumPy provides vectorized operations (100-1000x faster than Python loops)
- SciPy's `scipy.stats` has battle-tested implementations of statistical measures
- Hurst Exponent calculation requires detrended fluctuation analysis (DFA), available in SciPy

**Implementation Pattern**:

```python
import numpy as np
from scipy import stats

def calculate_hurst_exponent(prices: np.ndarray, window: int = 100) -> float:
    """
    Calculate Hurst Exponent using Rescaled Range (R/S) method.
    H > 0.6: Trending (persistent)
    H < 0.4: Mean-reverting (anti-persistent)
    0.4 <= H <= 0.6: Random walk
    """
    # R/S method implementation
    ...
```

**Validation**: All Hurst calculations MUST be unit-tested against known synthetic time-series (Brownian motion H=0.5, trending H>0.6, mean-reverting H<0.4)

---

### Pandas for Time-Series Management

**Decision**: Use Pandas DataFrames for all OHLCV data and strategy signals

**Rationale**:

- Native time-series indexing with `DatetimeIndex`
- Built-in resampling (e.g., 1H bars → 4H bars)
- Vectorized operations with `.apply()`, `.rolling()`, `.shift()`
- Seamless integration with TA-Lib and NumPy

**Data Schema**:

```python
# Standard OHLCV DataFrame
columns = ['open', 'high', 'low', 'close', 'volume']
index = pd.DatetimeIndex  # Always UTC timezone
```

**Best Practices**:

- Always use UTC timestamps (avoid timezone hell)
- Use `.loc[]` for label-based indexing, `.iloc[]` for integer indexing
- Avoid chained indexing (`df['col'][row]` → use `df.loc[row, 'col']`)
- Use `.copy()` when creating derived DataFrames to avoid `SettingWithCopyWarning`

---

### TA-Lib for Technical Indicators

**Decision**: Use TA-Lib for ADX and ATR calculations

**Rationale**:

- Battle-tested C library (used by institutional traders for 20+ years)
- Optimized implementations (5-10x faster than pure Python)
- Standard indicator definitions (no ambiguity about ADX smoothing periods)

**Installation Note**:

- Windows: `pip install TA-Lib` requires pre-built binaries (download from unofficial Windows binaries)
- Linux/Mac: Requires `libta-lib` system dependency (`apt-get install ta-lib` or `brew install ta-lib`)

**Usage Pattern**:

```python
import talib as ta

def calculate_adx(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """
    Calculate Average Directional Index (ADX).
    ADX > 25: Strong trend
    ADX < 20: Weak trend / ranging
    """
    return ta.ADX(df['high'], df['low'], df['close'], timeperiod=period)
```

**Alternatives Considered**:

- **pandas-ta**: Pure Python implementation, easier to install but 5-10x slower
- **If TA-Lib installation fails**: Fall back to pandas-ta for development, document TA-Lib as production requirement

---

### Parquet for OHLCV Storage

**Decision**: Store all OHLCV historical data in Parquet format

**Rationale**:

- Columnar format → 10-20x compression vs CSV
- Fast read performance for backtests (only load needed columns)
- Native Pandas integration (`df.to_parquet()`, `pd.read_parquet()`)
- Schema enforcement (prevents data type corruption)

**File Organization**:

```
data/
├── BTC-USD/
│   └── 1h.parquet      # 1-hour OHLCV bars
├── ETH-USD/
│   └── 1h.parquet
└── EUR-USD/
    └── 1h.parquet
```

**Best Practices**:

- Partition by symbol (one file per asset-timeframe combo)
- Use `pyarrow` engine for best performance (`df.to_parquet(engine='pyarrow')`)
- Store metadata (data source, last update) in SQLite, not Parquet

---

### SQLite for Metadata & State

**Decision**: Use SQLite for portfolio state, trade logs, and configuration metadata

**Rationale**:

- Zero configuration (file-based, no server)
- ACID transactions (portfolio state integrity)
- Sufficient for single-trader scale (thousands of trades, not millions)
- Native Python support (`sqlite3` in stdlib)

**Schema Design**:

```sql
CREATE TABLE portfolio_state (
    timestamp TEXT PRIMARY KEY,
    position_count INTEGER,
    total_exposure REAL,
    cash REAL
);

CREATE TABLE trade_log (
    id INTEGER PRIMARY KEY,
    timestamp TEXT,
    symbol TEXT,
    side TEXT,  -- 'BUY' or 'SELL'
    regime TEXT,
    strategy TEXT,
    size REAL,
    price REAL
);
```

**Migration Path**: If scale exceeds SQLite (>1M trades), migrate to PostgreSQL. Design schema to be portable (avoid SQLite-specific features).

---

### CCXT for Multi-Asset Connectivity

**Decision**: Use CCXT library for exchange connectivity

**Rationale**:

- Unified API for 100+ exchanges (Binance, Kraken, FTX, etc.)
- Handles rate limiting, authentication, WebSocket subscriptions
- Active maintenance and community support

**Usage Pattern**:

```python
import ccxt

exchange = ccxt.binance({
    'apiKey': 'YOUR_KEY',
    'secret': 'YOUR_SECRET',
    'enableRateLimit': True
})

# Fetch OHLCV
ohlcv = exchange.fetch_ohlcv('BTC/USDT', '1h', limit=1000)
```

**Risk Mitigation**:

- ALWAYS use testnet/sandbox for development
- Implement retry logic with exponential backoff
- Log all API requests for auditing

---

### Custom Backtesting Engine

**Decision**: Build custom backtesting engine using Pandas (no third-party frameworks like Backtrader or Zipline)

**Rationale**:

- Full control over Walk-Forward Analysis (WFA) logic
- Regime switching requires custom event handling (state transitions)
- Most frameworks assume static parameters (RAATS changes parameters dynamically per regime)
- Simpler to debug and test

**Architecture**:

```python
class BacktestEngine:
    def __init__(self, data: pd.DataFrame, strategy: Strategy):
        self.data = data
        self.strategy = strategy
        self.portfolio = Portfolio()
    
    def run(self) -> pd.DataFrame:
        for timestamp, bar in self.data.iterrows():
            regime = self.detect_regime(bar)
            signal = self.strategy.generate_signal(bar, regime)
            if signal:
                self.execute_trade(signal, regime)
        return self.portfolio.get_performance()
```

**Alternatives Considered**:

- **Backtrader**: Too opinionated; hard to customize for regime switching
- **Zipline**: Heavy dependency; designed for single-asset equity strategies
- **VectorBT**: Good for vectorized backtests but lacks regime state machine support

---

## WFA & Monte Carlo Implementation

### Walk-Forward Analysis (WFA)

**Pattern**: Rolling window optimization with out-of-sample testing

```python
def walk_forward_analysis(data: pd.DataFrame, 
                         in_sample_months: int = 12,
                         out_sample_months: int = 3):
    """
    - Optimize on 12 months (in-sample)
    - Test on next 3 months (out-of-sample)
    - Roll forward 3 months, repeat
    """
    results = []
    for start in range(0, len(data), out_sample_months):
        train = data[start:start+in_sample_months]
        test = data[start+in_sample_months:start+in_sample_months+out_sample_months]
        
        # Optimize regime thresholds on train
        optimized_params = optimize(train)
        
        # Test with fixed params on test
        performance = backtest(test, optimized_params)
        results.append(performance)
    
    wfe = sum(out_sample_returns) / sum(in_sample_returns)
    return wfe  # Must be > 0.6 per Constitution
```

### Monte Carlo Stress Testing

**Pattern**: Trade sequence shuffling to find worst-case drawdown

```python
def monte_carlo_simulation(trades: List[Trade], iterations: int = 10000):
    """
    Shuffle trade sequence to simulate path dependency.
    Report 95th percentile worst-case  drawdown.
    """
    worst_drawdowns = []
    for _ in range(iterations):
        shuffled = random.sample(trades, len(trades))
        equity_curve = simulate_equity(shuffled)
        max_dd = calculate_max_drawdown(equity_curve)
        worst_drawdowns.append(max_dd)
    
    percentile_95 = np.percentile(worst_drawdowns, 95)
    return percentile_95  # Must be < 35% per Constitution
```

---

## Logging & Observability

**Decision**: Use Python `logging` module with structured logging

**Pattern**:

```python
import logging
import json

logger = logging.getLogger('raats')

def log_regime_change(old_regime: str, new_regime: str, metrics: dict):
    logger.info(json.dumps({
        'event': 'regime_change',
        'old_regime': old_regime,
        'new_regime': new_regime,
        'hurst': metrics['hurst'],
        'adx': metrics['adx'],
        'vol_ratio': metrics['vol_ratio']
    }))
```

**Best Practices**:

- Use JSON format for production (easy to parse with log aggregators)
- Log all regime changes with triggering metrics
- Log all trade signals with rejected trades (correlation filter, VaR cap)

---

## Testing Strategy

### Unit Tests (pytest)

**Coverage Requirements**:

- 100% coverage for calculation functions (Hurst, ADX, Regime Detection)
- 90%+ coverage for risk management (Position Sizing, Correlation Filter)

**Test Fixtures**:

```python
@pytest.fixture
def trending_data():
    """Generate synthetic trending series (H > 0.6)"""
    np.random.seed(42)
    return np.cumsum(np.random.randn(1000)) + np.arange(1000) * 0.1

@pytest.fixture
def ranging_data():
    """Generate synthetic mean-reverting series (H < 0.4)"""
    return np.random.randn(1000)  # White noise
```

### Integration Tests

**Focus Areas**:

- End-to-end pipeline: Data Load → Regime Detect → Signal → Execute
- WFA harness with sample data (verify WFE calculation)
- Portfolio correlation filter with multiple positions

---

## GPU Acceleration (Optional Enhancement)

**Decision**: GPU acceleration is OPTIONAL with automatic CPU fallback

**Hardware**: RTX 5079 (12GB VRAM) available for acceleration

**Rationale**:

- Maintains Constitution Principle IV (Simplicity): GPU is not required for core functionality
- High-impact acceleration points: Monte Carlo (10,000 iterations) and WFA (rolling windows)
- CuPy provides drop-in NumPy replacement with zero code changes
- Expected speedup: 10-100x for Monte Carlo, 5-20x for WFA

### Implementation Pattern (with Fallback)

```python
# Auto-detect GPU availability
try:
    import cupy as cp
    HAS_GPU = True
    xp = cp  # Use CuPy as array library
except ImportError:
    import numpy as np
    HAS_GPU = False
    xp = np  # Fall back to NumPy
    print("Warning: CuPy not available, using CPU (slower)")

def monte_carlo_simulation_gpu(trades: List[Trade], iterations: int = 10000):
    """
    GPU-accelerated Monte Carlo with automatic CPU fallback.
    """
    if HAS_GPU:
        print("Using GPU acceleration (CuPy)")
        # Vectorize all 10,000 iterations at once on GPU
        returns = xp.array([t.pnl for t in trades])
        shuffled_indices = xp.random.randint(0, len(returns), 
                                              size=(iterations, len(returns)))
        equity_curves = xp.cumsum(returns[shuffled_indices], axis=1)
        drawdowns = xp.minimum.accumulate(equity_curves, axis=1)
        max_dds = xp.max(equity_curves - drawdowns, axis=1)
        percentile_95 = float(xp.percentile(max_dds, 95))
        return percentile_95
    else:
        # CPU fallback (original implementation)
        return monte_carlo_simulation_cpu(trades, iterations)
```

### Installation (Optional)

**CUDA Toolkit Required**:

```bash
# Windows with CUDA 12.x
pip install cupy-cuda12x

# Verify installation
python -c "import cupy; print(cupy.cuda.runtime.getDeviceCount())"
```

**If CuPy installation fails**: System will automatically fall back to CPU (NumPy)

### Acceleration Targets

| Component | CPU Time | GPU Time (Estimated) | Priority |
|-----------|----------|----------------------|----------|
| Monte Carlo (10k iterations) | ~60 seconds | ~1 second | **High** |
| WFA Parameter Grid Search | ~300 seconds | ~15 seconds | **Medium** |
| Regime Detection | ~5 seconds | ~1 second | Low (not worth GPU overhead) |

**Implementation Priority**:

1. Monte Carlo first (highest impact, simplest to vectorize)
2. WFA grid search second (complex but high value)
3. Skip GPU for regime detection (overhead > benefit)

### Best Practices

- **Always provide CPU fallback**: Never require GPU for core functionality
- **Use `xp` abstraction**: Write code once, works on both CPU and GPU
- **Memory management**: 12GB VRAM is sufficient for 10,000+ iterations
- **Profile first**: Only GPU-accelerate bottlenecks, not everything

---

## Deployment Considerations

### Docker Containerization

**Purpose**: Ensure identical environment between dev and production

**Dockerfile**:

```dockerfile
FROM python:3.10-slim

# Install system dependencies for TA-Lib
RUN apt-get update && apt-get install -y ta-lib

# Copy requirements
COPY requirements.txt .
RUN pip install -r requirements.txt

# Copy source
COPY src/ /app/src/
WORKDIR /app

CMD ["python", "src/execution/engine.py"]
```

---

## Technology Risk Assessment

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| TA-Lib installation failure | Medium | High | Document pandas-ta fallback; provide pre-built binaries |
| CCXT rate limiting | High | Medium | Implement exponential backoff; use WebSocket for real-time data |
| SQLite lock contention | Low | Low | Use WAL mode (`PRAGMA journal_mode=WAL`) |
| Data gaps in OHLCV | High | Medium | Implement forward-fill; log gaps; reject bars with >10% missing data |

---

## Conclusion

The technology stack (Python 3.10+, NumPy/SciPy, Pandas, TA-Lib, Parquet, SQLite, CCXT) aligns with industry best practices for quantitative trading systems while maintaining simplicity per Constitution Principle IV. All dependencies are mature, well-documented, and have strong community support.

**Next Steps**: Proceed to Phase 1 (Data Model & Contracts).
