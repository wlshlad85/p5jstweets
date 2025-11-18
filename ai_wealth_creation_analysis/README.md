# Market Data Pipeline v0

Command-line data ingestion pipeline for downloading historical OHLCV market data from Alpaca API and storing in Parquet format with automated quality checking.

## Features

- Download minute-bar historical market data from Alpaca
- Store data in optimized Parquet format with schema validation
- Automated quality checking (missing data detection, outlier flagging)
- Configuration-driven ingestion (YAML)
- Parallel downloads for multiple symbols
- Retry logic with exponential backoff for API reliability

## Quick Start

### Prerequisites

- Python 3.11 or higher
- Alpaca account (free tier sufficient)
- 20GB+ free disk space

### Installation

```bash
# Clone repository
cd ~/ai_wealth_creation_analysis

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Configuration

1. **Get Alpaca API credentials**:
   - Sign up at [Alpaca Markets](https://app.alpaca.markets/signup)
   - Navigate to Paper Trading → API Keys
   - Generate new API key pair

2. **Configure credentials**:
   ```bash
   # Copy template
   cp .env.example .env

   # Edit .env and add your credentials
   ALPACA_API_KEY=PK...
   ALPACA_SECRET_KEY=...
   ```

3. **Configure data ingestion**:
   ```bash
   # Copy template
   cp config.example.yaml config.yaml

   # Edit config.yaml to customize:
   # - symbols list
   # - date range
   # - timeframe (1Min, 5Min, 1Hour, 1Day)
   ```

### Usage

**Download data for all configured symbols**:
```bash
python -m src.cli ingest
```

**Download specific symbols**:
```bash
python -m src.cli ingest --symbols SPY QQQ AAPL --start 2024-01-01 --end today
```

**Parallel downloads (faster)**:
```bash
python -m src.cli ingest --parallel 4
```

**Run quality checks**:
```bash
python -m src.cli qc --symbols SPY
```

**Daily incremental update**:
```bash
python -m src.cli ingest --start yesterday --end today --overwrite
```

## Project Structure

```
ai_wealth_creation_analysis/
├── src/
│   ├── models/              # Data entities (MarketBar, DataConfig, QualityReport)
│   ├── services/            # Business logic (data_ingestion, quality_check)
│   ├── cli/                 # Command-line interface (ingest, qc commands)
│   └── lib/                 # Utilities (alpaca_client, parquet_io, config_loader)
├── tests/
│   ├── integration/         # End-to-end CLI tests
│   └── unit/                # Component tests
├── data/                    # Parquet output (created at runtime)
├── reports/                 # QC reports (created at runtime)
├── config.yaml              # User configuration
├── requirements.txt         # Python dependencies
└── .env                     # API credentials (not committed)
```

## Configuration Reference

See `config.example.yaml` for full configuration options:

- **symbols**: List of ticker symbols to download
- **date_range**: Start and end dates (YYYY-MM-DD or "today")
- **timeframe**: Bar interval (1Min, 5Min, 15Min, 30Min, 1Hour, 1Day)
- **output**: Directory, format (parquet), compression (snappy/gzip/none)
- **quality_check**: Missing data threshold, outlier threshold, auto-report

## Performance

**Baseline Hardware**: 4-core CPU, 16GB RAM, 100Mbps connection

- Single symbol (5 years, 1-minute bars): <5 minutes
- 50 symbols (parallel downloads, 4 workers): <1 hour

## Troubleshooting

**Authentication failed**:
- Verify `.env` file exists and contains correct credentials
- Check Alpaca dashboard for API key status
- Ensure using paper trading keys (not live trading)

**Rate limit exceeded**:
- Reduce `--parallel` workers
- Automatic retry with exponential backoff will handle this

**Missing data >5%**:
- Check symbol trading history (newly listed stocks have gaps)
- Review QC report for specific missing date ranges
- Adjust `missing_data_threshold` in config if acceptable

## Development

```bash
# Run tests
pytest

# Run tests with coverage
pytest --cov=src tests/

# Run specific test file
pytest tests/unit/test_models.py
```

## License

This project is part of the AI Wealth Creation Analysis research initiative.

## Constitution Alignment

- **Execution First**: 7-day delivery target
- **Simplicity Mandate**: Parquet files (not database), single Python project
- **Measurable Outcomes**: <5% missing data, <1hr for 50 symbols
- **Documentation as Code**: All configuration in version control

---

For detailed documentation, see `specs/001-market-data-pipeline/` directory.
