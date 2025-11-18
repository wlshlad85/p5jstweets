# Feature Specification: Market Data Pipeline v0

**Feature Branch**: `001-market-data-pipeline`
**Created**: 2025-11-17
**Status**: Draft
**Input**: Build data pipeline v0 with Parquet storage for Alpaca market data

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Historical Data Download (Priority: P1)

As a strategy researcher, I need to download historical market data from Alpaca so that I can backtest trading strategies against real market conditions.

**Why this priority**: Core infrastructure requirement - no data means no backtests. This is the foundation for the entire research factory.

**Independent Test**: Run the ingestion command for a single symbol (e.g., SPY) and verify Parquet file is created with correct schema and data spanning the requested time period.

**Acceptance Scenarios**:

1. **Given** I specify a symbol (SPY), date range (2020-01-01 to 2025-11-17), and timeframe (1Min), **When** I run the ingestion command, **Then** a Parquet file is created at `data/SPY_1Min.parquet` with OHLCV data for that period
2. **Given** I run ingestion for multiple symbols (SPY, AAPL, MSFT), **When** the process completes, **Then** each symbol has its own Parquet file with consistent schema
3. **Given** I run ingestion with invalid API credentials, **When** the command executes, **Then** I receive a clear error message indicating authentication failure

---

### User Story 2 - Data Quality Verification (Priority: P1)

As a data scientist, I need to verify data quality automatically so that I can trust my backtest results and identify data issues early.

**Why this priority**: Bad data leads to false confidence in strategies. Quality checks must be automated to catch issues before they corrupt research.

**Independent Test**: Run the QC script on downloaded data and verify it generates a report showing missing data percentage, outlier counts, and basic statistics.

**Acceptance Scenarios**:

1. **Given** I have downloaded data for SPY, **When** I run the QC script, **Then** I receive a report showing: total bars expected, total bars received, missing data percentage, and basic statistics (min/max/mean for OHLCV)
2. **Given** data has gaps (e.g., market holidays), **When** QC runs, **Then** the report identifies specific date ranges with missing data
3. **Given** data contains outliers (price spikes >20%), **When** QC runs, **Then** the report flags these bars for review

---

### User Story 3 - Simple Configuration & Automation (Priority: P2)

As a system user, I want to configure data downloads through a simple file so that I can automate daily updates without changing code.

**Why this priority**: Configuration-driven systems enable reproducibility and automation. Once P1 stories work, this enables production use.

**Independent Test**: Modify the configuration file to add a new symbol, run ingestion, and verify the new symbol's data is downloaded.

**Acceptance Scenarios**:

1. **Given** I edit `config.yaml` to add/remove symbols, **When** I run ingestion, **Then** only the configured symbols are downloaded
2. **Given** I specify a custom date range in config, **When** ingestion runs, **Then** data is downloaded only for that range
3. **Given** I set timeframe to 5Min in config, **When** ingestion runs, **Then** 5-minute bars are stored instead of 1-minute bars

---

### Edge Cases

See FR-011 through FR-015 for acceptance criteria covering:
- API rate limiting behavior (FR-011)
- Partial download recovery (FR-012)
- Delisted symbol handling (FR-013)
- Corporate actions approach (FR-014)
- Parquet file overwrite policy (FR-015)

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST download minute-bar OHLCV data from Alpaca API for configured symbols
- **FR-002**: System MUST store data in Parquet format with schema: timestamp, open, high, low, close, volume
- **FR-003**: System MUST support configuration via YAML file specifying: symbols, date range, timeframe, API credentials path
- **FR-004**: System MUST generate a quality check report showing: total bars, missing data percentage, outlier flags, basic statistics
- **FR-005**: System MUST complete single-symbol ingestion in under 5 minutes for 5 years of 1-minute data (baseline: 4-core CPU, 16GB RAM, 100Mbps connection)
- **FR-006**: System MUST log progress to console during download (e.g., "SPY: 2500/5000 days downloaded")
- **FR-007**: System MUST handle API errors gracefully with retry logic (3 attempts with exponential backoff)
- **FR-008**: System MUST validate API credentials before attempting download
- **FR-009**: System MUST create output directory structure if it doesn't exist
- **FR-010**: Missing data MUST be forward-filled or marked explicitly (no silent gaps)
- **FR-011**: System MUST implement exponential backoff retry when Alpaca API rate limits are hit (429 status code), with 3 attempts maximum
- **FR-012**: System MUST resume partial downloads on connection failure without data loss (append to existing Parquet, validate timestamp continuity)
- **FR-013**: System MUST handle delisted symbols gracefully by downloading available historical data and logging discontinuation date
- **FR-014**: System MUST document corporate actions handling approach in quickstart.md (v0 accepts raw Alpaca data as-is)
- **FR-015**: System MUST provide --overwrite flag for CLI; without flag, existing Parquet files are skipped with warning message

### Key Entities *(include if feature involves data)*

- **MarketBar**: Represents a single OHLCV bar with attributes: timestamp (datetime), symbol (str), open (float), high (float), low (float), close (float), volume (int), timeframe (str)
- **DataConfig**: Configuration object with attributes: symbols (list), start_date (datetime), end_date (datetime), timeframe (str), api_credentials_path (str), output_dir (str)
- **QualityReport**: Quality check results with attributes: symbol (str), total_bars_expected (int), total_bars_received (int), missing_pct (float), outlier_count (int), statistics (dict)

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Data ingestion for 50 symbols (5 years, 1-minute bars) completes in under 1 hour using parallel downloads (4 workers, same baseline as FR-005)
- **SC-002**: Missing data across all symbols is less than 5% of expected bars
- **SC-003**: Quality check report generates automatically after ingestion without manual intervention
- **SC-004**: First-time user can download data by running a single command after API setup
- **SC-005**: Data schema is consistent across all symbols (all Parquet files have identical column structure)
- **SC-006**: System recovers from network errors and resumes download without data loss
- **SC-007**: Configuration changes (adding symbols) take effect immediately on next run without code changes

## Assumptions

- Alpaca free tier API limits are sufficient for initial data downloads (can upgrade if needed)
- 1-minute bars are adequate resolution for initial strategy research (can add tick data later)
- Forward-fill is acceptable for missing data handling in v0 (more sophisticated handling deferred)
- Parquet storage at symbol level (one file per symbol) is sufficient for dataset size (defer database until 50GB+)
- API credentials stored in environment variables or separate file (not hardcoded)
- Target storage: 50 symbols � 5 years � 1-minute bars H 10-20GB total

## Out of Scope

- Real-time data streaming (deferred to future iterations)
- Database storage (using Parquet files per simplicity mandate)
- Data normalization for corporate actions (accepting raw Alpaca data as-is for v0)
- Multi-asset classes (starting with equities only; futures/crypto deferred)
- Advanced outlier detection algorithms (basic threshold checking only)
- Data versioning/lineage tracking (deferred to future improvements)
- Web UI for configuration (command-line only for v0)
