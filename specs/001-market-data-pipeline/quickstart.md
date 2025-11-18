# Quickstart Guide: Market Data Pipeline

**Feature**: Market Data Pipeline v0
**Branch**: `001-market-data-pipeline`
**Purpose**: Get up and running with data ingestion in under 10 minutes

## Prerequisites

- Python 3.11 or higher
- Alpaca account (free tier sufficient)
- 20GB+ free disk space
- Internet connection

## Setup (5 minutes)

### 1. Get Alpaca API Credentials

1. Sign up at [Alpaca Markets](https://app.alpaca.markets/signup)
2. Navigate to **Paper Trading** → **API Keys**
3. Generate new API key pair
4. Save your `API Key ID` and `Secret Key`

### 2. Clone Repository & Install Dependencies

```bash
# Clone repository
cd ~/ai_wealth_creation_analysis

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

**Dependencies** (`requirements.txt`):
```txt
alpaca-py>=0.25.0
pandas>=2.2.0
pyarrow>=15.0.0
pyyaml>=6.0.1
python-dotenv>=1.0.0
tenacity>=8.2.0  # Retry logic
pytest>=8.0.0    # Testing
```

### 3. Configure Credentials

Create `.env` file in repository root (never commit this file):

```bash
# .env (add to .gitignore)
ALPACA_API_KEY=PK...your-key-here...
ALPACA_SECRET_KEY=...your-secret-here...
```

### 4. Create Configuration File

Copy example config and customize:

```bash
cp config.example.yaml config.yaml
```

Edit `config.yaml`:

```yaml
alpaca:
  credentials_env:
    api_key: ALPACA_API_KEY
    secret_key: ALPACA_SECRET_KEY
  data_url: https://data.alpaca.markets

ingestion:
  symbols:
    - SPY    # S&P 500 ETF
    - QQQ    # Nasdaq 100 ETF
    - AAPL   # Apple Inc.
    # Add more symbols as needed

  date_range:
    start: "2023-01-01"  # Start with 2 years for quick test
    end: "today"         # or specific date like "2025-11-17"

  timeframe: 1Min  # Start with 1-minute bars

  output:
    directory: ./data
    format: parquet
    compression: snappy

quality_check:
  missing_data_threshold: 0.05  # 5% max acceptable missing data
  outlier_threshold: 0.20       # 20% price change flag
  auto_report: true
```

---

## Quick Start (3 minutes)

### Download Your First Symbol

Test with a single symbol to verify setup:

```bash
# Download SPY data (should complete in ~2 minutes for 2 years)
python -m src.cli ingest --symbols SPY --verbose
```

**Expected Output**:
```
[2025-11-17 18:30:00] INFO: Loaded config from config.yaml
[2025-11-17 18:30:01] INFO: Authenticated with Alpaca API
[2025-11-17 18:30:02] INFO: Starting ingestion for SPY...
[2025-11-17 18:30:05] INFO: SPY: Downloading data from 2023-01-01 to 2025-11-17...
[2025-11-17 18:32:15] INFO: SPY: Downloaded 312,000 bars (2.1% missing)
[2025-11-17 18:32:20] INFO: SPY: Written to data/SPY_1Min.parquet (98 MB)
[2025-11-17 18:32:20] INFO: Ingestion complete. 1/1 symbols successful.
```

### Verify Data Quality

```bash
# Run quality checks
python -m src.cli qc --symbols SPY
```

**Expected Output**:
```
[2025-11-17 18:35:00] INFO: Running quality checks on SPY...
[2025-11-17 18:35:05] INFO: SPY (1Min): 312,000 bars, 2.1% missing (PASS)
[2025-11-17 18:35:05] INFO: Report generated: reports/SPY_1Min_qc_report.md
[2025-11-17 18:35:05] INFO: Quality check complete. 1/1 passed.
```

### Inspect the Data

```bash
# View QC report
cat reports/SPY_1Min_qc_report.md

# Or open in Python
python
>>> import pandas as pd
>>> df = pd.read_parquet('data/SPY_1Min.parquet')
>>> df.head()
```

---

## Full Ingestion (1 hour for 50 symbols)

Once verified, download all configured symbols:

```bash
# Download all symbols from config.yaml
python -m src.cli ingest

# Or specify symbols on command line
python -m src.cli ingest --symbols SPY QQQ AAPL MSFT NVDA

# Use parallel downloads for speed (max 4 workers recommended)
python -m src.cli ingest --parallel 4
```

---

## Common Workflows

### Daily Update (Incremental)

```bash
# Download only yesterday's data
python -m src.cli ingest --start yesterday --end today --overwrite
```

### Re-download Specific Symbol

```bash
# Overwrite existing SPY data
python -m src.cli ingest --symbols SPY --overwrite
```

### Generate QC Reports Only

```bash
# Re-run QC without downloading
python -m src.cli qc --format markdown --report-dir ./qc-reports
```

### Custom Date Range

```bash
# Download specific period
python -m src.cli ingest \
  --start 2020-01-01 \
  --end 2020-12-31 \
  --symbols SPY
```

---

## Troubleshooting

### Authentication Failed

**Error**:
```
ERROR: Authentication failed (401 Unauthorized)
```

**Solution**:
1. Verify `.env` file exists and contains correct credentials
2. Check Alpaca dashboard for API key status (not revoked)
3. Ensure using **paper trading** keys (not live trading)

```bash
# Test credentials manually
echo $ALPACA_API_KEY  # Should print PK...
python -c "from dotenv import load_dotenv; load_dotenv(); import os; print(os.getenv('ALPACA_API_KEY'))"
```

### Rate Limit Exceeded

**Error**:
```
WARN: Rate limited by Alpaca API (200 req/min exceeded)
```

**Solution**:
- Reduce `--parallel` workers (default is 1, max 4)
- Retry will happen automatically (exponential backoff)
- Upgrade to Alpaca paid tier for higher limits

### Missing Data >5%

**Warning**:
```
WARN: AAPL (1Min): 285,000 bars, 8.5% missing (WARN: >5% threshold)
```

**Causes**:
- Symbol has limited trading history (newly listed)
- Extended market gaps (halt, delisting)
- API data quality issues

**Actions**:
1. Review QC report for specific missing date ranges
2. Check if gaps align with known events (holidays, halts)
3. Adjust `missing_data_threshold` in config if acceptable
4. Contact Alpaca support if data quality concern

### Insufficient Disk Space

**Error**:
```
ERROR: Insufficient disk space (requires 245 MB, available: 50 MB)
```

**Solution**:
```bash
# Check disk space
df -h .

# Free up space or change output directory
python -m src.cli ingest --output-dir /path/to/larger/disk
```

### Schema Validation Error

**Error**:
```
ERROR: SPY_1Min.parquet has invalid schema (missing 'volume' column)
```

**Solution**:
```bash
# Delete corrupted file
rm data/SPY_1Min.parquet

# Re-download
python -m src.cli ingest --symbols SPY
```

---

## Directory Structure After Setup

```
ai_wealth_creation_analysis/
├── .env                    # API credentials (not committed)
├── config.yaml             # User configuration
├── config.example.yaml     # Template for new users
├── requirements.txt        # Python dependencies
├── data/                   # Parquet files (created automatically)
│   ├── SPY_1Min.parquet
│   ├── QQQ_1Min.parquet
│   └── AAPL_1Min.parquet
├── reports/                # QC reports (created automatically)
│   ├── SPY_1Min_qc_report.md
│   └── QQQ_1Min_qc_report.md
├── src/
│   ├── models/             # Data entities
│   ├── services/           # Business logic
│   ├── cli/                # Command-line interface
│   └── lib/                # Utilities
└── tests/
    ├── integration/
    └── unit/
```

---

## Next Steps

### 1. Automate Daily Updates

Create a cron job or scheduled task:

```bash
# Linux/Mac cron (run daily at 5 PM ET after market close)
0 17 * * 1-5 cd ~/ai_wealth_creation_analysis && ./venv/bin/python -m src.cli ingest --start yesterday --end today
```

**Windows Task Scheduler**:
```powershell
# Create scheduled task
schtasks /create /tn "Market Data Update" /tr "python -m src.cli ingest --start yesterday --end today" /sc daily /st 17:00
```

### 2. Expand Symbol Universe

Edit `config.yaml` and add more symbols:

```yaml
ingestion:
  symbols:
    # Mega-cap tech
    - AAPL
    - MSFT
    - GOOGL
    - AMZN
    - NVDA
    - META
    - TSLA

    # Major indices
    - SPY
    - QQQ
    - IWM
    - DIA

    # Sectors
    - XLF   # Financials
    - XLE   # Energy
    - XLK   # Technology
    # ... (up to 50 total)
```

### 3. Build Your First Strategy

Now that you have data, proceed to **Action 3**: LLM Research Loop

```bash
# Next feature specification
/speckit.specify Implement LLM strategy research loop (spec → code → backtest → report)
```

---

## Performance Benchmarks

**Single Symbol** (SPY, 2 years, 1-minute bars):
- Download time: ~2 minutes
- File size: ~98 MB (Parquet with Snappy)
- Memory usage: ~250 MB peak

**50 Symbols** (5 years, 1-minute bars, parallel=4):
- Download time: ~45 minutes
- Total size: ~12 GB (Parquet with Snappy)
- Memory usage: ~500 MB peak

---

## Support

**Issues**:
- Review QC reports in `reports/` directory
- Check logs with `--verbose` flag
- Consult [Alpaca API docs](https://docs.alpaca.markets/)

**Constitution Alignment**:
- ✅ Execution First: 10-minute setup to working pipeline
- ✅ Simplicity: Single command to download data
- ✅ Measurable Outcomes: QC reports provide concrete metrics
- ✅ Documentation: This guide is your testable setup script

---

**Ready to code?** Proceed to `/speckit.tasks` to generate implementation tasks.
