# CLI Interface Contract: Market Data Pipeline

**Date**: 2025-11-17
**Purpose**: Define command-line interface for data ingestion and quality checking

## Command Overview

The pipeline exposes two primary commands:
1. `ingest` - Download and store market data
2. `qc` - Run quality checks on stored data

## Global Flags

Available for all commands:

```bash
--config PATH        Path to config.yaml (default: ./config.yaml)
--verbose, -v        Enable verbose logging
--quiet, -q          Suppress non-error output
--help, -h           Show help message
```

---

## Command: `ingest`

Downloads historical market data from Alpaca API and stores in Parquet format.

### Syntax

```bash
python -m src.cli ingest [OPTIONS]
```

### Options

| Flag | Type | Default | Description |
|------|------|---------|-------------|
| `--symbols SYMBOL [SYMBOL ...]` | List[str] | From config | Override symbols from config |
| `--start DATE` | str | From config | Start date (YYYY-MM-DD format) |
| `--end DATE` | str | From config | End date (YYYY-MM-DD or 'today') |
| `--timeframe FRAME` | str | From config | Bar interval (1Min, 5Min, 1Hour, 1Day) |
| `--output-dir PATH` | str | From config | Output directory for Parquet files |
| `--overwrite` | bool | False | Overwrite existing Parquet files |
| `--dry-run` | bool | False | Validate config without downloading |
| `--parallel N` | int | 1 | Number of parallel downloads (max 5) |

### Examples

**Basic ingestion using config.yaml**:
```bash
python -m src.cli ingest
```

**Override symbols from command line**:
```bash
python -m src.cli ingest --symbols SPY QQQ AAPL --start 2023-01-01 --end today
```

**Dry run to validate configuration**:
```bash
python -m src.cli ingest --dry-run --verbose
```

**Parallel downloads for faster ingestion**:
```bash
python -m src.cli ingest --parallel 4
```

### Output

**Success**:
```
[2025-11-17 18:30:00] INFO: Loaded config from config.yaml
[2025-11-17 18:30:01] INFO: Authenticated with Alpaca API
[2025-11-17 18:30:02] INFO: Starting ingestion for 3 symbols...
[2025-11-17 18:30:05] INFO: SPY: Downloading 780,000 bars...
[2025-11-17 18:33:12] INFO: SPY: Downloaded 750,000 bars (3.85% missing)
[2025-11-17 18:33:13] INFO: SPY: Written to data/SPY_1Min.parquet (245 MB)
[2025-11-17 18:33:15] INFO: QQQ: Downloading 780,000 bars...
...
[2025-11-17 18:45:00] INFO: Ingestion complete. 3/3 symbols successful.
[2025-11-17 18:45:00] INFO: Run 'python -m src.cli qc' to verify data quality.
```

**Failure** (authentication error):
```
[2025-11-17 18:30:00] ERROR: Authentication failed
[2025-11-17 18:30:00] ERROR: Invalid API credentials. Check ALPACA_API_KEY and ALPACA_SECRET_KEY environment variables.
[2025-11-17 18:30:00] ERROR: Ingestion aborted.
```

### Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Success (all symbols ingested) |
| 1 | Configuration error (invalid config.yaml or missing credentials) |
| 2 | API error (authentication or rate limit failures) |
| 3 | I/O error (cannot write to output directory) |
| 4 | Partial failure (some symbols failed, others succeeded) |

---

## Command: `qc`

Runs quality checks on stored Parquet files and generates reports.

### Syntax

```bash
python -m src.cli qc [OPTIONS]
```

### Options

| Flag | Type | Default | Description |
|------|------|---------|-------------|
| `--symbols SYMBOL [SYMBOL ...]` | List[str] | All in data/ | Symbols to check |
| `--data-dir PATH` | str | From config | Directory containing Parquet files |
| `--report-dir PATH` | str | ./reports | Output directory for QC reports |
| `--format FORMAT` | str | markdown | Report format (markdown, json, csv) |
| `--fail-threshold PCT` | float | From config | Fail if missing data > threshold (e.g., 0.10 = 10%) |
| `--show-outliers` | bool | True | Include outlier details in report |

### Examples

**Basic QC on all downloaded data**:
```bash
python -m src.cli qc
```

**QC specific symbols with strict threshold**:
```bash
python -m src.cli qc --symbols SPY QQQ --fail-threshold 0.05
```

**Generate JSON report for programmatic parsing**:
```bash
python -m src.cli qc --format json --report-dir ./qc-results
```

### Output

**Success** (data quality acceptable):
```
[2025-11-17 18:50:00] INFO: Running quality checks on 3 symbols...
[2025-11-17 18:50:05] INFO: SPY (1Min): 750,000 bars, 3.85% missing (PASS)
[2025-11-17 18:50:10] INFO: QQQ (1Min): 748,500 bars, 4.04% missing (PASS)
[2025-11-17 18:50:15] INFO: AAPL (1Min): 722,000 bars, 7.44% missing (WARN: >5% threshold)
[2025-11-17 18:50:15] INFO: Reports generated in ./reports/
[2025-11-17 18:50:15] INFO: Quality check complete. 2/3 passed, 1 warning.
```

**Failure** (data quality below threshold):
```
[2025-11-17 18:50:00] ERROR: SPY (1Min): 680,000 bars, 12.82% missing (FAIL: >10% threshold)
[2025-11-17 18:50:00] ERROR: Quality check failed. Review reports in ./reports/
```

### Exit Codes

| Code | Meaning |
|------|---------|
| 0 | All symbols passed quality checks |
| 1 | Configuration error (missing data directory) |
| 2 | No Parquet files found |
| 3 | Quality check failed (missing data > threshold) |

---

## Configuration File Schema

**File**: `config.yaml`

```yaml
alpaca:
  credentials_env:
    api_key: ALPACA_API_KEY      # Environment variable name
    secret_key: ALPACA_SECRET_KEY
  data_url: https://data.alpaca.markets

ingestion:
  symbols:
    - SPY
    - QQQ
    - AAPL
    # ... (add more symbols)

  date_range:
    start: "2020-01-01"  # YYYY-MM-DD format
    end: "2025-11-17"    # or "today"

  timeframe: 1Min  # 1Min, 5Min, 15Min, 30Min, 1Hour, 1Day

  output:
    directory: ./data
    format: parquet
    compression: snappy  # snappy (fast), gzip (smaller), none

quality_check:
  missing_data_threshold: 0.05  # 5% max acceptable
  outlier_threshold: 0.20       # 20% intrabar price change
  auto_report: true             # Generate report after ingestion
```

### Validation Rules

- `alpaca.data_url`: Must be valid HTTP(S) URL
- `ingestion.symbols`: Non-empty list of uppercase ticker symbols
- `ingestion.date_range.start/end`: Valid date in YYYY-MM-DD format or "today"
- `ingestion.timeframe`: Must match `^\d+(Min|Hour|Day)$`
- `ingestion.output.directory`: Must be writable or creatable path
- `ingestion.output.compression`: One of ['snappy', 'gzip', 'none']
- `quality_check.missing_data_threshold`: Float between 0.0 and 1.0
- `quality_check.outlier_threshold`: Float between 0.0 and 1.0

---

## Environment Variables

Required for authentication:

```bash
# .env file (not version-controlled)
ALPACA_API_KEY=PK...
ALPACA_SECRET_KEY=...
```

**Loading**:
- Use `python-dotenv` to load `.env` automatically
- CLI validates presence before API calls
- Never log or display secret keys

---

## Error Handling

### API Errors

**Rate Limit (429)**:
```
[2025-11-17 18:35:00] WARN: Rate limited by Alpaca API (200 req/min exceeded)
[2025-11-17 18:35:00] INFO: Retrying in 5 seconds... (attempt 1/3)
```

**Authentication Error (401)**:
```
[2025-11-17 18:30:00] ERROR: Authentication failed (401 Unauthorized)
[2025-11-17 18:30:00] ERROR: Verify ALPACA_API_KEY and ALPACA_SECRET_KEY environment variables
```

**Server Error (500)**:
```
[2025-11-17 18:32:00] ERROR: Alpaca API server error (500 Internal Server Error)
[2025-11-17 18:32:00] INFO: Retrying in 10 seconds... (attempt 2/3)
```

### File System Errors

**Permission Denied**:
```
[2025-11-17 18:30:00] ERROR: Cannot write to ./data/ (Permission denied)
[2025-11-17 18:30:00] ERROR: Ensure output directory is writable
```

**Disk Space**:
```
[2025-11-17 18:35:00] ERROR: Insufficient disk space for SPY_1Min.parquet (requires 245 MB, available: 50 MB)
[2025-11-17 18:35:00] ERROR: Free up disk space and retry
```

### Data Validation Errors

**Invalid OHLC Values**:
```
[2025-11-17 18:33:00] WARN: SPY bar at 2020-03-09 09:31 has high < low (data corruption)
[2025-11-17 18:33:00] WARN: Skipping invalid bar
```

**Schema Mismatch**:
```
[2025-11-17 18:50:00] ERROR: SPY_1Min.parquet has invalid schema (missing 'volume' column)
[2025-11-17 18:50:00] ERROR: Re-download data or fix Parquet file manually
```

---

## Logging Configuration

**Log Levels** (controlled by flags):
- `--quiet`: ERROR only
- Default: INFO + WARN + ERROR
- `--verbose`: DEBUG + INFO + WARN + ERROR

**Log Format**:
```
[TIMESTAMP] LEVEL: MESSAGE
```

**Example**:
```
[2025-11-17 18:30:00] INFO: Starting ingestion...
[2025-11-17 18:30:05] DEBUG: Fetching 10,000 bars for SPY from 2020-01-01 to 2020-01-15
[2025-11-17 18:30:10] WARN: Missing 150 bars for SPY on 2020-01-20 (Martin Luther King Jr. Day)
```

---

## Integration Examples

### Shell Script (Bash)

```bash
#!/bin/bash
# daily_update.sh - Update market data daily

set -e  # Exit on error

# Load credentials
export ALPACA_API_KEY=$(cat ~/.alpaca/api_key)
export ALPACA_SECRET_KEY=$(cat ~/.alpaca/secret_key)

# Run ingestion
python -m src.cli ingest \
  --start $(date -d "yesterday" +%Y-%m-%d) \
  --end today \
  --overwrite

# Run quality checks
python -m src.cli qc --fail-threshold 0.10

echo "Daily update complete"
```

### Cron Job

```cron
# Run daily at 5 PM ET (after market close)
0 17 * * 1-5 /usr/bin/python /path/to/src/cli ingest --start yesterday --end today >> /var/log/data-pipeline.log 2>&1
```

### Python API Usage

```python
from src.cli import ingest, qc

# Programmatic ingestion
result = ingest.main([
    '--symbols', 'SPY', 'QQQ',
    '--start', '2023-01-01',
    '--end', 'today',
    '--verbose'
])

if result.exit_code == 0:
    # Run QC on ingested data
    qc.main(['--symbols', 'SPY', 'QQQ'])
```

---

**Status**: CLI interface contract complete, ready for quickstart documentation.
