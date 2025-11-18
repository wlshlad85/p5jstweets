# AI Wealth Creation Analysis - Development Guidelines

Auto-generated from feature plans. Last updated: 2025-11-17

## Active Technologies

### Python 3.11+
- **Primary language** for data processing and CLI tools
- **Type hints** required for all function signatures
- **Virtual environment** recommended (venv)

### Key Dependencies

**Data & API**:
- `alpaca-py` (>=0.25.0): Official Alpaca SDK for market data
- `pandas` (>=2.2.0): Data manipulation and analysis
- `pyarrow` (>=15.0.0): Parquet file I/O

**Configuration & Utilities**:
- `pyyaml` (>=6.0.1): YAML configuration parsing
- `python-dotenv` (>=1.0.0): Environment variable management
- `tenacity` (>=8.2.0): Retry logic with exponential backoff

**Testing**:
- `pytest` (>=8.0.0): Unit and integration testing

## Project Structure

```
ai_wealth_creation_analysis/
├── src/
│   ├── models/              # Data entities (MarketBar, DataConfig, QualityReport)
│   ├── services/            # Business logic (data_ingestion, quality_check)
│   ├── cli/                 # Command-line interface (ingest, qc commands)
│   └── lib/                 # Utilities (alpaca_client, parquet_io, config_loader)
│
├── tests/
│   ├── integration/         # End-to-end CLI tests with mocked Alpaca API
│   └── unit/               # Component tests (models, services, lib)
│
├── data/                    # Parquet output directory (created at runtime)
├── reports/                 # QC report output (created at runtime)
├── config.yaml              # User configuration (symbols, dates, credentials)
├── config.example.yaml      # Template for users
├── requirements.txt         # Python dependencies
└── .env                     # API credentials (not version-controlled)
```

## Commands

### Setup

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure credentials (create .env file)
echo "ALPACA_API_KEY=PK..." >> .env
echo "ALPACA_SECRET_KEY=..." >> .env
```

### Data Ingestion

```bash
# Download all symbols from config.yaml
python -m src.cli ingest

# Download specific symbols
python -m src.cli ingest --symbols SPY QQQ AAPL

# Parallel downloads (faster for multiple symbols)
python -m src.cli ingest --parallel 4

# Daily incremental update
python -m src.cli ingest --start yesterday --end today --overwrite
```

### Quality Checks

```bash
# Run QC on all downloaded data
python -m src.cli qc

# QC specific symbols
python -m src.cli qc --symbols SPY QQQ

# Generate JSON report
python -m src.cli qc --format json --report-dir ./qc-results
```

### Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src tests/

# Run integration tests only
pytest tests/integration/

# Run specific test file
pytest tests/unit/test_models.py
```

## Code Style

### Python Conventions
- **PEP 8** compliance (use `black` for formatting)
- **Type hints** for all functions:
  ```python
  def download_data(symbol: str, start: datetime, end: datetime) -> pd.DataFrame:
      ...
  ```
- **Docstrings** for public APIs (Google style):
  ```python
  def calculate_missing_pct(expected: int, received: int) -> float:
      """Calculate missing data percentage.

      Args:
          expected: Total bars expected based on date range
          received: Actual bars downloaded from API

      Returns:
          Missing data percentage (0.0 to 100.0)
      """
      return ((expected - received) / expected) * 100.0
  ```

### Error Handling
- Use `tenacity` for API retries:
  ```python
  from tenacity import retry, stop_after_attempt, wait_exponential

  @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
  def download_with_retry(symbol: str) -> pd.DataFrame:
      ...
  ```
- Log errors with context:
  ```python
  logger.error(f"Failed to download {symbol}: {e}")
  ```

### Parquet I/O
- Use PyArrow schema enforcement:
  ```python
  import pyarrow as pa
  import pyarrow.parquet as pq

  schema = pa.schema([
      ('timestamp', pa.timestamp('ns', tz='UTC')),
      ('symbol', pa.string()),
      ('open', pa.float64()),
      ('high', pa.float64()),
      ('low', pa.float64()),
      ('close', pa.float64()),
      ('volume', pa.int64())
  ])

  pq.write_table(table, 'data/SPY_1Min.parquet', schema=schema, compression='snappy')
  ```

## Recent Changes

### Feature 001: Market Data Pipeline (2025-11-17)
- **Added**: Python 3.11+ as primary language
- **Added**: alpaca-py SDK for Alpaca API integration
- **Added**: Parquet storage with PyArrow
- **Added**: YAML-based configuration system
- **Added**: CLI interface (ingest, qc commands)
- **Architecture**: Single project structure (no backend/frontend split)
- **Constitution Alignment**: Simplicity Mandate (Parquet not database), Execution First (7-day delivery target)

<!-- MANUAL ADDITIONS START -->
<!-- Add custom developer guidance below this line -->

<!-- MANUAL ADDITIONS END -->
