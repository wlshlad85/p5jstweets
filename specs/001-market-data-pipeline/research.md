# Research: Market Data Pipeline v0

**Date**: 2025-11-17
**Purpose**: Document technology decisions, API patterns, and implementation best practices

## Technology Decisions

### 1. Python SDK Selection

**Decision**: Use `alpaca-py` (official Alpaca Python SDK)

**Rationale**:
- Official SDK with active maintenance and support
- Built-in pagination for large historical data requests
- Handles authentication and rate limiting transparently
- Type hints and modern Python 3.11+ support
- Separate clients for trading vs. data (matches our endpoint architecture)

**Alternatives Considered**:
- `alpaca-trade-api` (deprecated, redirects to alpaca-py)
- Raw REST API calls (reinventing wheel, no retry logic)
- `yfinance` (free but unreliable data quality, no Alpaca integration)

**Implementation Example**:
```python
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame
from datetime import datetime

client = StockHistoricalDataClient(api_key=key, secret_key=secret)
request = StockBarsRequest(
    symbol_or_symbols='SPY',
    start=datetime(2020, 1, 1),
    timeframe=TimeFrame.Minute
)
bars = client.get_stock_bars(request)
df = bars.df  # Returns multi-index pandas DataFrame
```

### 2. Parquet Storage Schema

**Decision**: One Parquet file per symbol with columnar schema: timestamp, open, high, low, close, volume

**Rationale**:
- Symbol-level files enable parallel processing and partial updates
- Columnar format optimizes for analytical queries (time-series slicing)
- PyArrow engine provides fast I/O (10x faster than CSV for large datasets)
- Schema enforcement prevents data type corruption
- Compression (snappy/gzip) reduces storage by ~5-10x vs. CSV

**Alternatives Considered**:
- Single Parquet file for all symbols: Large file size, slow partial updates
- CSV storage: 10x slower read performance, no schema validation
- SQLite: More complex, overkill for read-heavy workload
- Database (Postgres/TimescaleDB): Violates simplicity mandate, deferred

**Schema Design**:
```python
schema = pa.schema([
    ('timestamp', pa.timestamp('ns', tz='UTC')),
    ('symbol', pa.string()),
    ('open', pa.float64()),
    ('high', pa.float64()),
    ('low', pa.float64()),
    ('close', pa.float64()),
    ('volume', pa.int64()),
    ('timeframe', pa.string())  # e.g., '1Min', '5Min'
])
```

**File Naming Convention**: `data/{SYMBOL}_{TIMEFRAME}.parquet`
- Examples: `SPY_1Min.parquet`, `AAPL_5Min.parquet`
- Enables easy glob matching: `data/*_1Min.parquet`

### 3. Error Handling & Retry Strategy

**Decision**: Exponential backoff with 3 retry attempts, circuit breaker on repeated failures

**Rationale**:
- Alpaca API rate limits: 200 req/min (free tier)
- Network errors common in long-running downloads
- Exponential backoff prevents thundering herd on recovery
- Circuit breaker prevents infinite retry loops

**Implementation Pattern**:
```python
import time
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10)
)
def download_with_retry(symbol, start_date, end_date):
    try:
        return client.get_stock_bars(request)
    except APIError as e:
        if e.status_code == 429:  # Rate limit
            logger.warning(f"Rate limited for {symbol}, retrying...")
            raise  # Trigger retry
        elif e.status_code >= 500:  # Server error
            logger.error(f"Server error for {symbol}: {e}")
            raise
        else:  # Client error (400, 401, etc.)
            logger.error(f"Client error for {symbol}: {e}")
            return None  # Don't retry auth/validation errors
```

**Rate Limiting Strategy**:
- Track requests per minute with sliding window
- Sleep when approaching 200 req/min limit
- Batch multiple symbols to minimize requests

### 4. Missing Data Handling

**Decision**: Forward-fill gaps, document missing ranges in QC report

**Rationale**:
- Market holidays and gaps are expected (weekends, Thanksgiving, etc.)
- Forward-fill preserves last known price (standard practice in finance)
- Alternative (linear interpolation) adds artificial price movement
- QC report transparency: Users know exactly what was filled

**Implementation**:
```python
df = df.resample('1min').ffill()  # Forward-fill missing timestamps
missing_pct = (expected_bars - actual_bars) / expected_bars * 100
```

**Known Missing Data Periods** (document in QC):
- Weekends (Saturday 00:00 - Monday 09:30 ET)
- Market holidays (New Year's, MLK Day, Presidents Day, etc.)
- Early market closures (1:00 PM ET on early close days)
- Pre-market gaps (if not requesting extended hours)

### 5. Quality Check Metrics

**Decision**: Statistical outlier detection + missing data percentage + schema validation

**Rationale**:
- Catches data corruption early before contaminating backtests
- Outlier detection flags potential errors (flash crashes, API glitches)
- Schema validation ensures type consistency across symbols

**QC Metrics**:
1. **Missing Data %**: `(expected_bars - received_bars) / expected_bars * 100`
   - Threshold: <5% acceptable (per constitution)
   - Flag if >10%

2. **Outlier Detection**: Price changes >20% in single bar
   - Formula: `abs((close - open) / open) > 0.20`
   - Flag bars for manual review (don't auto-remove)

3. **Schema Validation**:
   - All columns present and correct types
   - No null values in OHLCV columns
   - Timestamp monotonically increasing

4. **Basic Statistics**:
   - Min/max/mean for OHLCV
   - Total volume
   - Date range coverage

**QC Report Format** (Markdown):
```markdown
# Quality Check Report: SPY

**Date**: 2025-11-17
**Timeframe**: 1Min
**Date Range**: 2020-01-01 to 2025-11-17

## Summary
- Total bars expected: 780,000 (estimated)
- Total bars received: 750,000
- Missing data: 3.85%
- Outliers detected: 12 bars

## Statistics
| Metric | Open | High | Low | Close | Volume |
|--------|------|------|-----|-------|--------|
| Min    | 220.5| 221.0| 220.0| 220.3 | 100    |
| Max    | 450.2| 451.5| 449.8| 450.0 | 1.2M   |
| Mean   | 385.7| 386.1| 385.3| 385.8 | 12.5K  |

## Missing Data Ranges
- 2020-07-04: July 4th (market holiday)
- 2020-11-26: Thanksgiving
- ...

## Outliers (>20% intrabar change)
- 2020-03-09 09:31: -22.3% (potential flash crash)
- 2021-01-28 14:45: +25.1% (check data validity)
```

### 6. Configuration Management

**Decision**: YAML config file with environment variable support for secrets

**Rationale**:
- YAML human-readable and supports comments
- Environment variables prevent credential leakage
- Single config file per principle of simplicity
- Version-controllable (without secrets)

**Config Schema** (`config.yaml`):
```yaml
# Data ingestion configuration
alpaca:
  credentials_env:  # Read from environment variables
    api_key: ALPACA_API_KEY
    secret_key: ALPACA_SECRET_KEY
  data_url: https://data.alpaca.markets

ingestion:
  symbols:
    - SPY
    - QQQ
    - AAPL
    - MSFT
    - NVDA
    # ... (up to 50)

  date_range:
    start: "2020-01-01"
    end: "2025-11-17"  # Or "today" for latest

  timeframe: 1Min  # 1Min, 5Min, 15Min, 1Hour, 1Day

  output:
    directory: ./data
    format: parquet
    compression: snappy  # snappy, gzip, none

quality_check:
  missing_data_threshold: 0.05  # 5% max
  outlier_threshold: 0.20       # 20% intrabar change
  auto_report: true             # Generate report after ingestion
```

**Environment Variables** (`.env` file, not version-controlled):
```bash
ALPACA_API_KEY=PK...
ALPACA_SECRET_KEY=...
```

## Best Practices

### API Usage Patterns

1. **Pagination**: Alpaca API returns max 10,000 bars per request
   - For 5 years of 1-minute data (~780k bars), need ~78 paginated requests
   - Use `next_page_token` in subsequent requests
   - Batch requests to minimize API calls

2. **Batch Symbol Requests**: Request multiple symbols per call when possible
   - Alpaca supports multi-symbol requests: `symbol_or_symbols=['SPY', 'AAPL']`
   - Trade-off: Larger response size vs. fewer API calls

3. **Extended Hours**: Default is regular trading hours (9:30-16:00 ET)
   - Add `start` and `end` times to include pre/post market
   - Increases data volume by ~30-40%

### Data Validation

1. **Pre-ingestion**: Validate credentials before download loop
2. **Mid-ingestion**: Log progress every N symbols
3. **Post-ingestion**: Run QC automatically, block on failures >10% missing

### Performance Optimization

1. **Parallel Downloads**: Use `concurrent.futures` for multi-symbol ingestion
   - Max 4-5 workers to respect rate limits
   - Monitor total requests per minute across workers

2. **Incremental Updates**: Check if Parquet exists, download only new data
   - Read last timestamp from existing file
   - Request data from `last_timestamp + 1min` to `today`

3. **Compression**: Snappy compression (fast) vs. Gzip (smaller)
   - Snappy: 2-3x faster, 70-80% compression
   - Gzip: Slower, 80-90% compression
   - **Recommendation**: Snappy for local development, Gzip for archival

## Reassessment Triggers

**When to reconsider Parquet storage**:
- Dataset exceeds 50GB (currently projecting 10-20GB)
- Query times exceed 30 seconds for common operations
- Need for concurrent multi-user access
- Real-time data streaming requirements

**When to add database layer**:
- After 100+ symbols requiring complex joins
- Need for transactional consistency
- Multi-tenant access patterns
- Regulatory audit trail requirements

**When to optimize further**:
- Single symbol ingestion exceeds 10 minutes
- 50-symbol batch exceeds 2 hours
- Missing data consistently >8%

---

**Status**: Research complete, ready for Phase 1 (data-model.md, contracts/, quickstart.md)
