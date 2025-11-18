# Data Model: Market Data Pipeline v0

**Date**: 2025-11-17
**Purpose**: Define entity schemas, relationships, and validation rules

## Entity Overview

```
┌─────────────┐
│ DataConfig  │──────────┐
└─────────────┘          │
                         │  (configures)
                         ▼
                  ┌──────────────┐
                  │  Ingestion   │
                  │   Service    │
                  └──────────────┘
                         │
                         │  (produces)
                         ▼
                  ┌─────────────┐
                  │  MarketBar  │ (stored in Parquet)
                  └─────────────┘
                         │
                         │  (analyzed by)
                         ▼
                  ┌──────────────┐
                  │ QualityCheck │
                  │   Service    │
                  └──────────────┘
                         │
                         │  (produces)
                         ▼
                  ┌──────────────┐
                  │QualityReport │
                  └──────────────┘
```

## Core Entities

### 1. MarketBar

Represents a single OHLCV (Open-High-Low-Close-Volume) bar for a symbol at a specific timestamp.

**Schema** (Python dataclass):
```python
from dataclasses import dataclass
from datetime import datetime

@dataclass
class MarketBar:
    timestamp: datetime      # UTC timestamp, nanosecond precision
    symbol: str              # Ticker symbol (e.g., 'SPY')
    open: float              # Opening price in USD
    high: float              # Highest price in USD
    low: float               # Lowest price in USD
    close: float             # Closing price in USD
    volume: int              # Trading volume (number of shares)
    timeframe: str           # Bar interval (e.g., '1Min', '5Min')
```

**Validation Rules**:
- `timestamp`: Must be valid datetime, not in the future
- `symbol`: Non-empty string, uppercase alphanumeric + hyphen allowed
- `open, high, low, close`: Must be > 0, `high >= max(open, close)`, `low <= min(open, close)`
- `volume`: Must be >= 0 (zero volume allowed for low-liquidity periods)
- `timeframe`: Must match regex `^\d+(Min|Hour|Day)$` (e.g., '1Min', '5Hour', '1Day')

**Invariants**:
- `high >= open`, `high >= close`, `high >= low`
- `low <= open`, `low <= close`, `low <= high`
- `timestamp` must be aligned to timeframe (e.g., 1Min bars on exact minute boundaries)

**Parquet Representation** (PyArrow schema):
```python
import pyarrow as pa

MARKET_BAR_SCHEMA = pa.schema([
    ('timestamp', pa.timestamp('ns', tz='UTC')),
    ('symbol', pa.string()),
    ('open', pa.float64()),
    ('high', pa.float64()),
    ('low', pa.float64()),
    ('close', pa.float64()),
    ('volume', pa.int64()),
    ('timeframe', pa.string())
])
```

**Storage Format**:
- File per symbol: `data/{symbol}_{timeframe}.parquet`
- Compression: Snappy (default)
- Sorted by: `timestamp` (ascending)
- Partitioning: None (simple flat files)

---

### 2. DataConfig

Configuration object that drives the ingestion process. Loaded from `config.yaml`.

**Schema** (Python dataclass):
```python
from dataclasses import dataclass
from typing import List
from datetime import datetime

@dataclass
class AlpacaConfig:
    api_key: str             # Alpaca API key (from env var)
    secret_key: str          # Alpaca secret key (from env var)
    data_url: str            # Alpaca data API base URL

@dataclass
class IngestionConfig:
    symbols: List[str]       # List of ticker symbols to download
    start_date: datetime     # Start of historical period
    end_date: datetime       # End of historical period
    timeframe: str           # Bar interval (e.g., '1Min')
    output_dir: str          # Directory for Parquet files
    compression: str         # Parquet compression ('snappy', 'gzip', 'none')

@dataclass
class QualityCheckConfig:
    missing_data_threshold: float  # Max acceptable missing data % (e.g., 0.05 = 5%)
    outlier_threshold: float       # Intrabar price change % for outlier detection
    auto_report: bool              # Auto-generate QC report after ingestion

@dataclass
class DataConfig:
    alpaca: AlpacaConfig
    ingestion: IngestionConfig
    quality_check: QualityCheckConfig
```

**Validation Rules**:
- `symbols`: List must not be empty, symbols must be valid ticker format
- `start_date` < `end_date`, both not in future
- `timeframe`: Must match `^\d+(Min|Hour|Day)$`
- `output_dir`: Must be writable directory or creatable path
- `compression`: Must be in `['snappy', 'gzip', 'none']`
- `missing_data_threshold`: Must be 0.0 to 1.0
- `outlier_threshold`: Must be 0.0 to 1.0
- `api_key`, `secret_key`: Non-empty strings

**YAML Representation**:
```yaml
alpaca:
  credentials_env:
    api_key: ALPACA_API_KEY
    secret_key: ALPACA_SECRET_KEY
  data_url: https://data.alpaca.markets

ingestion:
  symbols: [SPY, QQQ, AAPL]
  date_range:
    start: "2020-01-01"
    end: "2025-11-17"
  timeframe: 1Min
  output:
    directory: ./data
    format: parquet
    compression: snappy

quality_check:
  missing_data_threshold: 0.05
  outlier_threshold: 0.20
  auto_report: true
```

---

### 3. QualityReport

Quality check results for a single symbol's downloaded data.

**Schema** (Python dataclass):
```python
from dataclasses import dataclass
from typing import List, Dict
from datetime import datetime

@dataclass
class OutlierBar:
    timestamp: datetime
    price_change_pct: float  # Percentage change (open to close)
    open: float
    close: float

@dataclass
class MissingDataRange:
    start: datetime
    end: datetime
    reason: str  # e.g., "Market holiday", "Weekend", "Unknown gap"

@dataclass
class Statistics:
    open: Dict[str, float]   # {'min': x, 'max': y, 'mean': z}
    high: Dict[str, float]
    low: Dict[str, float]
    close: Dict[str, float]
    volume: Dict[str, int]

@dataclass
class QualityReport:
    symbol: str
    timeframe: str
    date_range_start: datetime
    date_range_end: datetime
    total_bars_expected: int
    total_bars_received: int
    missing_pct: float               # (expected - received) / expected * 100
    outlier_count: int
    outliers: List[OutlierBar]
    missing_ranges: List[MissingDataRange]
    statistics: Statistics
    generated_at: datetime
```

**Validation Rules**:
- `total_bars_received` <= `total_bars_expected`
- `missing_pct` = `(total_bars_expected - total_bars_received) / total_bars_expected * 100`
- `outlier_count` = `len(outliers)`
- All timestamps must be within `date_range_start` to `date_range_end`

**Markdown Report Output** (example):
```markdown
# Quality Check Report: SPY (1Min)

**Generated**: 2025-11-17 18:30:00 UTC
**Date Range**: 2020-01-01 to 2025-11-17

## Summary
- **Total bars expected**: 780,000
- **Total bars received**: 750,000
- **Missing data**: 3.85%
- **Outliers detected**: 12 bars

## Statistics
| Metric | Min     | Max     | Mean    |
|--------|---------|---------|---------|
| Open   | 220.50  | 450.20  | 385.70  |
| High   | 221.00  | 451.50  | 386.10  |
| Low    | 220.00  | 449.80  | 385.30  |
| Close  | 220.30  | 450.00  | 385.80  |
| Volume | 100     | 1200000 | 12500   |

## Missing Data Ranges
1. **2020-07-04 00:00 - 2020-07-05 09:30** (Market holiday: July 4th)
2. **2020-11-26 00:00 - 2020-11-27 09:30** (Market holiday: Thanksgiving)
3. ...

## Outliers (>20% intrabar change)
1. **2020-03-09 09:31**: -22.3% (Open: $280.50, Close: $217.90)
2. **2021-01-28 14:45**: +25.1% (Open: $320.10, Close: $400.50)
...
```

---

## Relationships

### DataConfig → IngestionService
- **Type**: One-to-One (per execution)
- **Cardinality**: 1 DataConfig drives 1 IngestionService run
- **Lifecycle**: DataConfig loaded at start, immutable during run

### IngestionService → MarketBar
- **Type**: One-to-Many
- **Cardinality**: 1 IngestionService produces N MarketBars (N = symbols × bars_per_symbol)
- **Persistence**: MarketBars written to Parquet files (not held in memory)

### MarketBar → QualityCheckService
- **Type**: Many-to-One
- **Cardinality**: N MarketBars (per symbol) analyzed by 1 QualityCheckService
- **Lifecycle**: MarketBars read from Parquet, analyzed, discarded (not modified)

### QualityCheckService → QualityReport
- **Type**: One-to-One (per symbol)
- **Cardinality**: 1 QualityCheckService run produces 1 QualityReport per symbol
- **Persistence**: QualityReports output as Markdown files in `reports/` directory

---

## State Transitions

### IngestionService States

```
[IDLE] ──load_config──> [CONFIGURED]
                               │
                               │ validate_credentials
                               ▼
                        [AUTHENTICATED]
                               │
                               │ for each symbol
                               ▼
                        [DOWNLOADING] ──success──> [WRITING_PARQUET]
                               │                            │
                               │ error                      │
                               ▼                            ▼
                        [RETRYING] ──max_retries──> [FAILED]
                               │
                               │ retry_success
                               └──────────────────> [WRITING_PARQUET]
                                                            │
                                                            ▼
                                                     [COMPLETED]
```

**States**:
- `IDLE`: Awaiting configuration
- `CONFIGURED`: Config loaded and validated
- `AUTHENTICATED`: API credentials verified
- `DOWNLOADING`: Fetching data from Alpaca API
- `RETRYING`: Handling API error with retry logic
- `WRITING_PARQUET`: Persisting data to disk
- `FAILED`: Unrecoverable error (logged, skip symbol)
- `COMPLETED`: All symbols processed successfully

### QualityCheckService States

```
[IDLE] ──load_parquet──> [LOADED]
                              │
                              │ run_checks
                              ▼
                       [ANALYZING]
                              │
                              ├──> [PASS] (missing_pct < threshold)
                              │
                              └──> [WARN] (missing_pct >= threshold)
```

**States**:
- `IDLE`: Awaiting input
- `LOADED`: Parquet file read into memory
- `ANALYZING`: Running QC metrics
- `PASS`: Data quality acceptable
- `WARN`: Data quality below threshold (flag for review)

---

## Data Integrity Constraints

### At Ingestion
1. **No Duplicates**: Timestamp uniqueness per symbol (de-duplication on write)
2. **Monotonic Time**: Timestamps must be strictly increasing
3. **OHLC Consistency**: High/Low bounds enforced
4. **Schema Enforcement**: PyArrow validates types on write

### At Storage
1. **File-Level**: One symbol per file (no mixed symbols in single Parquet)
2. **Compression**: Configured compression applied consistently
3. **Atomic Writes**: Temp file → rename (prevents partial writes)

### At Quality Check
1. **Read-Only**: QC never modifies Parquet files
2. **Symbol Isolation**: Each symbol QC'd independently
3. **Report Idempotence**: Re-running QC produces identical report (deterministic)

---

**Status**: Data model complete, ready for contracts and quickstart documentation.
