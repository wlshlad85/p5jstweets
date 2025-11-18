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

## Available Hardware

**GPU Available**: NVIDIA RTX 5070 (12GB VRAM)
- CUDA Compute Capability: 8.9
- VRAM: 12GB GDDR6
- TensorCores: Available
- Current Status: **Not used in Action 2 (Data Pipeline)**

### GPU Integration Guidelines

**Action 2 (Data Pipeline v0)**: Do NOT use GPU
- Pipeline is network/API-bound (Alpaca rate limits bottleneck)
- CPU meets all performance requirements (FR-005: <5 min/symbol)
- GPU would violate Constitution Principle II (Simplicity Mandate) without justification
- Benchmarks T054-T056 validate CPU-only approach

**Action 3 (LLM Research Loop)**: Plan for GPU acceleration
- Primary use: Local LLM inference (llama.cpp, vLLM)
- Secondary use: GPU backtesting if CPU demonstrates bottleneck
- Document in COMPLEXITY_LOG.md before integration
- Justify with >5x performance improvement benchmarks

### Performance Validation

1. **Benchmark CPU first** (required):
   - T054: Single-symbol ingestion on 4-core CPU
   - T055: 50-symbol parallel ingestion (4 workers)
   - T056: Network interruption recovery

2. **Only add GPU if**:
   - CPU fails to meet spec (>5 min/symbol or >1 hr/50 symbols)
   - >5x speedup demonstrated in controlled benchmark
   - Entry added to COMPLEXITY_LOG.md with justification

3. **Justify all GPU usage**:
   - Measurable performance gain (not theoretical)
   - CPU fallback exists for reproducibility
   - Reassessment trigger defined

### Recommended Future Stack (Action 3)

**LLM Inference** (RTX 5070 12GB):
```python
# Local LLM for strategy generation
import llama_cpp  # CUDA backend

model = llama_cpp.Llama(
    model_path="llama-3.1-8b-instruct-q4.gguf",  # ~6GB VRAM
    n_gpu_layers=-1,  # Offload all layers to GPU
    n_ctx=8192,  # Context window
    verbose=False
)

# Expected: 6 strategies/minute vs 0.6/min CPU
# Benefit: Zero API costs vs $0.01/strategy cloud LLMs
```

**Optional: GPU-Accelerated Data Processing**:
```python
# Only if CPU backtesting becomes bottleneck
import cudf  # RAPIDS GPU dataframes
import cupy as cp  # GPU NumPy arrays

# 100x speedup for vectorized operations
# Batch test 1000+ strategy variants in minutes
```

### Constitution Compliance

**Principle II (Simplicity Mandate)**:
- GPU = added complexity
- Requires COMPLEXITY_LOG.md entry
- Must document simpler alternative rejected
- Reassessment trigger required

**Principle IV (Measurable Outcomes)**:
- Benchmark before and after GPU integration
- Document actual (not theoretical) speedup
- CPU baseline performance recorded

**Principle VII (Documentation as Code)**:
- All GPU decisions in version control
- Performance comparisons documented
- Future maintainers can reproduce results

**Example COMPLEXITY_LOG.md Entry** (when GPU used in Action 3):
```markdown
## LLM Inference - GPU Acceleration

**Choice**: RTX 5070 GPU for LLM strategy generation
**Simpler Alternative Rejected**: CPU-only inference (OpenAI API)
**Justification**:
  - Local inference: No API costs ($0.01/strategy → $0)
  - Speed: 10x faster generation (6 strategies/min vs 0.6/min)
  - Privacy: No external API calls with proprietary strategies

**Complexity Added**: CUDA toolkit, GPU memory management, llama.cpp
**Reassess When**: GPU VRAM insufficient or API costs drop below $0.001/strategy
```

<!-- MANUAL ADDITIONS END -->
