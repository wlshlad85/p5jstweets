# Data Model: RAATS Entities & Schemas

**Feature**: Regime-Adaptive Algorithmic Trading System  
**Date**: 2025-11-21  
**Phase**: Phase 1 - Design & Contracts

## Overview

This document defines all core entities, their relationships, and validation rules for RAATS. The data model follows the linear pipeline architecture: Data → Sensors → Logic → Execution → Risk → Validation.

---

## Entity Definitions

### 1. MarketData

**Purpose**: Represents OHLCV (Open, High, Low, Close, Volume) time-series data for a single asset.

**Fields**:

| Field | Type | Description | Constraints |
|-------|------|-------------|-------------|
| `timestamp` | `datetime` | Bar timestamp (UTC) | Primary key; must be timezone-aware |
| `symbol` | `str` | Asset symbol (e.g., "BTC/USDT") | Required; format: "BASE/QUOTE" |
| `open` | `float` | Opening price | > 0 |
| `high` | `float` | Highest price | >= open, >= close |
| `low` | `float` | Lowest price | <= open, <= close |
| `close` | `float` | Closing price | > 0 |
| `volume` | `float` | Trading volume | >= 0 |

**Validation Rules**:

- `high >= max(open, close)`
- `low <= min(open, close)`
- No gaps > 10% of expected bar count in rolling window

**Storage**: Parquet files partitioned by symbol and timeframe (`data/{symbol}/{timeframe}.parquet`)

**Python Representation**:

```python
import pandas as pd
from datetime import datetime

# DataFrame with DatetimeIndex
market_data = pd.DataFrame({
    'open': float,
    'high': float,
    'low': float,
    'close': float,
    'volume': float
}, index=pd.DatetimeIndex(name='timestamp', tz='UTC'))
```

---

### 2. MarketFeatures

**Purpose**: Derived statistical metrics calculated from MarketData.

**Fields**:

| Field | Type | Description | Range |
|-------|------|-------------|-------|
| `timestamp` | `datetime` | Corresponding bar timestamp | Matches MarketData |
| `hurst` | `float` | Hurst Exponent (persistence measure) | [0.0, 1.0] |
| `adx` | `float` | Average Directional Index (trend strength) | [0, 100] |
| `atr_current` | `float` | Current ATR(14) | > 0 |
| `atr_average` | `float` | Average ATR(100) | > 0 |
| `volatility_ratio` | `float` | atr_current / atr_average | > 0 |

**Validation Rules**:

- `hurst` must be calculable from at least 100 bars
- `adx` requires at least 14 bars for calculation
- `volatility_ratio = atr_current / atr_average`

**Python Representation**:

```python
@dataclass
class MarketFeatures:
    timestamp: datetime
    hurst: float  # [0.0, 1.0]
    adx: float    # [0, 100]
    atr_current: float
    atr_average: float
    volatility_ratio: float
```

---

### 3. RegimeState

**Purpose**: Represents the classified market regime at a given timestamp.

**Enum Values**:

| State | Numeric Code | Description |
|-------|--------------|-------------|
| `QUIET_TREND` | 1 | H > 0.6 AND ADX > 25 AND Vol < 1.2 |
| `VOLATILE_TREND` | 2 | H > 0.6 AND ADX > 25 AND Vol > 1.2 |
| `QUIET_RANGE` | 3 | H < 0.4 AND ADX < 20 AND Vol < 1.0 |
| `NOISE` | 4 | (Vol > 1.5 AND ADX < 20) OR (0.4 <= H <= 0.6) |

**Fields**:

| Field | Type | Description | Constraints |
|-------|------|-------------|-------------|
| `timestamp` | `datetime` | Bar timestamp | Matches MarketData |
| `state` | `RegimeState` | Current regime | One of the 4 enum values |
| `previous_state` | `RegimeState` | Previous regime | null if first bar |
| `bars_in_state` | `int` | Count of bars in current state | >= 1 |
| `features` | `MarketFeatures` | Triggering metrics | Snapshot of features at transition |

**State Transitions** (with Hysteresis):

```
QUIET_TREND entry: ADX > 25
QUIET_TREND exit: ADX < 20  (not 25 - this is hysteresis!)

VOLATILE_TREND entry: Vol > 1.2
VOLATILE_TREND exit: Vol < 1.0

QUIET_RANGE entry: H < 0.4
QUIET_RANGE exit: H > 0.5

NOISE: Default fallback state
```

**Python Representation**:

```python
from enum import Enum

class RegimeState(Enum):
    QUIET_TREND = 1
    VOLATILE_TREND = 2
    QUIET_RANGE = 3
    NOISE = 4

@dataclass
class Regime:
    timestamp: datetime
    state: RegimeState
    previous_state: RegimeState | None
    bars_in_state: int
    features: MarketFeatures
```

---

### 4. TradingStrategy

**Purpose**: Abstract representation of a trading strategy (Trend, Mean Reversion, Preservation).

**Base Fields**:

| Field | Type | Description |
|-------|------|-------------|
| `name` | `str` | Strategy identifier |
| `active_regimes` | `List[RegimeState]` | Regimes where strategy is active |

**Concrete Strategies**:

#### TrendFollowingStrategy

- **Active Regimes**: `QUIET_TREND`, `VOLATILE_TREND`
- **Signals**: EMA Crossover or Donchian Channel Breakout
- **Exit**: ATR-based Chandelier Stop

#### MeanReversionStrategy

- **Active Regimes**: `QUIET_RANGE`
- **Signals**: RSI(2) extremes or Bollinger Band reversal
- **Exit**: Return to mean or time-based

#### PreservationStrategy

- **Active Regimes**: `NOISE`
- **Action**: Close all positions, reject new entries

**Python Representation**:

```python
from abc import ABC, abstractmethod

class Strategy(ABC):
    name: str
    active_regimes: List[RegimeState]
    
    @abstractmethod
    def generate_signal(self, bar: pd.Series, regime: Regime) -> Signal | None:
        pass
```

---

### 5. TradeSignal

**Purpose**: Represents a buy/sell signal generated by a strategy.

**Fields**:

| Field | Type | Description | Constraints |
|-------|------|-------------|-------------|
| `timestamp` | `datetime` | Signal generation time | Matches current bar |
| `symbol` | `str` | Asset to trade | Required |
| `side` | `Side` | BUY or SELL | Enum: Side.BUY, Side.SELL |
| `regime` | `RegimeState` | Current regime | Required |
| `strategy` | `str` | Strategy name | Required |
| `price` | `float` | Entry price | > 0 |
| `stop_loss` | `float` | Stop loss price | Required for risk calculation |

**Python Representation**:

```python
from enum import Enum

class Side(Enum):
    BUY = "BUY"
    SELL = "SELL"

@dataclass
class TradeSignal:
    timestamp: datetime
    symbol: str
    side: Side
    regime: RegimeState
    strategy: str
    price: float
    stop_loss: float
```

---

### 6. Position

**Purpose**: Represents an active trade position.

**Fields**:

| Field | Type | Description | Validation |
|-------|------|-------------|------------|
| `id` | `int` | Unique position ID | Auto-increment |
| `symbol` | `str` | Asset symbol | Required |
| `side` | `Side` | BUY or SELL | Required |
| `size` | `float` | Position size (# of units) | > 0 |
| `entry_price` | `float` | Entry price | > 0 |
| `entry_time` | `datetime` | Entry timestamp | Required |
| `stop_loss` | `float` | Stop loss price | Required |
| `regime_at_entry` | `RegimeState` | Regime when entered | Required |
| `strategy` | `str` | Originating strategy | Required |

**Derived Fields**:

- `unrealized_pnl` = `(current_price - entry_price) * size` (for BUY)
- `risk_amount` = `abs(entry_price - stop_loss) * size`

**Python Representation**:

```python
@dataclass
class Position:
    id: int
    symbol: str
    side: Side
    size: float
    entry_price: float
    entry_time: datetime
    stop_loss: float
    regime_at_entry: RegimeState
    strategy: str
    
    def unrealized_pnl(self, current_price: float) -> float:
        if self.side == Side.BUY:
            return (current_price - self.entry_price) * self.size
        else:
            return (self.entry_price - current_price) * self.size
```

---

### 7. Portfolio

**Purpose**: Aggregates all active positions and computes portfolio-level metrics.

**Fields**:

| Field | Type | Description |
|-------|------|-------------|
| `timestamp` | `datetime` | Current portfolio timestamp |
| `positions` | `List[Position]` | All active positions |
| `cash` | `float` | Available cash |
| `equity` | `float` | Total equity (cash + unrealized PnL) |

**Computed Metrics**:

- `total_exposure` = sum of all position risk amounts
- `position_count` = len(positions)
- `portfolio_heat` = `sqrt(position_count) * base_risk_per_position`

**Validation Rules** (per Constitution):

- `total_exposure` <= `portfolio_heat`
- Correlation(new_position, existing_positions) < 0.7
- If Monte Carlo 95th percentile DD > 35%, reject new positions

**Python Representation**:

```python
@dataclass
class Portfolio:
    timestamp: datetime
    positions: List[Position]
    cash: float
    
    @property
    def equity(self) -> float:
        unrealized_pnl = sum(p.unrealized_pnl(market_price) for p in self.positions)
        return self.cash + unrealized_pnl
    
    def total_exposure(self) -> float:
        return sum(p.risk_amount for p in self.positions)
```

---

### 8. PositionSizingParameters

**Purpose**: Configuration for inverse volatility position sizing.

**Fields**:

| Field | Type | Value | Description |
|-------|------|-------|-------------|
| `account_equity` | `float` | Variable | Current account balance |
| `base_risk_pct` | `float` | 0.02 | 2% risk per trade (default) |
| `regime_multipliers` | `dict` | See below | Regime-specific sizing |

**Regime Multipliers** (per Constitution):

```python
regime_multipliers = {
    RegimeState.QUIET_TREND: 1.5,      # Aggressive
    RegimeState.QUIET_RANGE: 1.0,      # Neutral
    RegimeState.VOLATILE_TREND: 0.6,   # Defensive
    RegimeState.NOISE: 0.0             # Flat
}
```

**Position Size Formula**:

```
position_size = (account_equity * base_risk_pct / stop_loss_distance) * regime_multiplier
```

**Python Representation**:

```python
@dataclass
class PositionSizingParams:
    account_equity: float
    base_risk_pct: float = 0.02
    regime_multipliers: dict[RegimeState, float] = field(default_factory=lambda: {
        RegimeState.QUIET_TREND: 1.5,
        RegimeState.QUIET_RANGE: 1.0,
        RegimeState.VOLATILE_TREND: 0.6,
        RegimeState.NOISE: 0.0
    })
    
    def calculate_size(self, signal: TradeSignal, regime: RegimeState) -> float:
        stop_distance = abs(signal.price - signal.stop_loss)
        multiplier = self.regime_multipliers[regime]
        return (self.account_equity * self.base_risk_pct / stop_distance) * multiplier
```

---

## Entity Relationships

```mermaid
graph TD
    A[MarketData] --> B[MarketFeatures]
    B --> C[Regime]
    C --> D[Strategy]
    D --> E[TradeSignal]
    C --> F[PositionSizing]
    E --> F
    F --> G[Position]
    G --> H[Portfolio]
    H --> I[CorrelationFilter]
    I --> J[RiskManager]
```

**Flow**:

1. `MarketData` ➔ `MarketFeatures` (Hurst, ADX, ATR calculated)
2. `MarketFeatures` ➔ `Regime` (State machine classification)
3. `Regime` ➔ `Strategy` (Select active strategy)
4. `Strategy` ➔ `TradeSignal` (Generate buy/sell signal)
5. `TradeSignal` + `Regime` ➔ `PositionSizing` (Calculate size)
6. `PositionSizing` ➔ `Position` (Create position)
7. `Position` ➔ `Portfolio` (Add to portfolio)
8. `Portfolio` ➔ `CorrelationFilter` (Check correlation)
9. `CorrelationFilter` ➔ `RiskManager` (VaR check)

---

## Database Schema (SQLite)

### Table: `trades`

```sql
CREATE TABLE trades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    symbol TEXT NOT NULL,
    side TEXT NOT NULL,  -- 'BUY' or 'SELL'
    size REAL NOT NULL,
    entry_price REAL NOT NULL,
    stop_loss REAL NOT NULL,
    regime TEXT NOT NULL,
    strategy TEXT NOT NULL,
    exit_price REAL,
    exit_time TEXT,
    pnl REAL,
    CONSTRAINT side_check CHECK(side IN ('BUY', 'SELL'))
);
```

### Table: `portfolio_snapshots`

```sql
CREATE TABLE portfolio_snapshots (
    timestamp TEXT PRIMARY KEY,
    cash REAL NOT NULL,
    equity REAL NOT NULL,
    position_count INTEGER NOT NULL,
    total_exposure REAL NOT NULL
);
```

### Table: `regime_log`

```sql
CREATE TABLE regime_log (
    timestamp TEXT PRIMARY KEY,
    symbol TEXT NOT NULL,
    regime TEXT NOT NULL,
    hurst REAL NOT NULL,
    adx REAL NOT NULL,
    volatility_ratio REAL NOT NULL,
    CONSTRAINT regime_check CHECK(regime IN ('QUIET_TREND', 'VOLATILE_TREND', 'QUIET_RANGE', 'NOISE'))
);
```

---

## Validation Summary

| Entity | Key Validation | Constitution Principle |
|--------|----------------|------------------------|
| `MarketData` | No gaps > 10% | Data-Driven Truth |
| `Regime` | Hysteresis enforced | Regime Logic Integrity |
| `Position` | Size matches formula | Validation-First |
| `Portfolio` | Correlation < 0.7 | Risk Management |
| `TradeSignal` | Strategy matches regime | Observable and Testable |

---

## Next Steps

Proceed to generating API contracts (`contracts/`) and quickstart guide (`quickstart.md`).
