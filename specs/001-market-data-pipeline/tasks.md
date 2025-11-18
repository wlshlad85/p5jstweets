# Tasks: Market Data Pipeline v0

**Input**: Design documents from `/specs/001-market-data-pipeline/`
**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: No tests requested in specification - implementation only.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Single project**: `src/`, `tests/` at repository root
- Paths shown below assume single project structure from plan.md

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [ ] T001 Create project directory structure (src/, src/models/, src/services/, src/cli/, src/lib/, data/, reports/)
- [ ] T002 Create requirements.txt with dependencies: alpaca-py>=0.25.0, pandas>=2.2.0, pyarrow>=15.0.0, pyyaml>=6.0.1, python-dotenv>=1.0.0, tenacity>=8.2.0
- [ ] T003 [P] Create config.example.yaml template file with Alpaca credentials placeholders, symbols list, date range, timeframe, and output settings
- [ ] T004 [P] Create .env.example file with ALPACA_API_KEY and ALPACA_SECRET_KEY placeholders
- [ ] T005 [P] Create .gitignore file to exclude .env, data/*, reports/*, and *.pyc files
- [ ] T006 [P] Create README.md with project overview, setup instructions, and quick start guide

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T007 [P] Create src/models/__init__.py to expose MarketBar, DataConfig, and QualityReport classes
- [ ] T008 [P] Create src/services/__init__.py to expose service classes
- [ ] T009 [P] Create src/cli/__init__.py to expose CLI commands
- [ ] T010 [P] Create src/lib/__init__.py to expose utility functions
- [ ] T011 [P] Implement src/lib/config_loader.py with load_config() function to parse config.yaml and load environment variables using python-dotenv
- [ ] T012 [P] Implement src/lib/alpaca_client.py with create_client() function to initialize StockHistoricalDataClient with API credentials
- [ ] T013 [P] Implement src/lib/parquet_io.py with write_parquet() and read_parquet() functions using PyArrow schema enforcement

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - Historical Data Download (Priority: P1) 🎯 MVP

**Goal**: Download historical OHLCV market data from Alpaca API and store in Parquet format

**Independent Test**: Run `python -m src.cli ingest --symbols SPY --start 2023-01-01 --end today` and verify SPY_1Min.parquet is created with correct OHLCV schema

### Implementation for User Story 1

- [ ] T014 [P] [US1] Create MarketBar dataclass in src/models/market_bar.py with fields: timestamp, symbol, open, high, low, close, volume, timeframe
- [ ] T015 [P] [US1] Create DataConfig dataclass in src/models/data_config.py with nested AlpacaConfig and IngestionConfig classes matching config.yaml structure
- [ ] T016 [US1] Implement IngestionService class in src/services/data_ingestion.py with download_symbol() method using alpaca-py StockHistoricalDataClient
- [ ] T017 [US1] Add pagination handling in IngestionService.download_symbol() to fetch all bars for large date ranges (>10k bars per request)
- [ ] T018 [US1] Add retry logic with tenacity decorator (@retry with exponential backoff) in IngestionService.download_symbol() for API errors
- [ ] T019 [US1] Add forward-fill logic in IngestionService to handle missing data gaps using pandas resample().ffill()
- [ ] T020 [US1] Implement ParquetWriter.write() in src/lib/parquet_io.py to save DataFrame to Parquet with schema validation and Snappy compression
- [ ] T021 [US1] Create CLI ingest command in src/cli/ingest.py with argument parsing for --symbols, --start, --end, --timeframe, --output-dir, --overwrite, --parallel flags
- [ ] T022 [US1] Implement parallel download support in src/cli/ingest.py using concurrent.futures.ThreadPoolExecutor with max 5 workers
- [ ] T023 [US1] Add progress logging to console in IngestionService showing "Symbol: X/Y bars downloaded" during ingestion
- [ ] T024 [US1] Add credential validation in src/cli/ingest.py to check ALPACA_API_KEY and ALPACA_SECRET_KEY exist before attempting download
- [ ] T025 [US1] Add error handling in src/cli/ingest.py to catch authentication errors (401), rate limits (429), and server errors (5xx) with clear user messages

**Checkpoint**: At this point, User Story 1 should be fully functional - users can download market data and save to Parquet files

---

## Phase 4: User Story 2 - Data Quality Verification (Priority: P1)

**Goal**: Automatically verify downloaded data quality and generate reports with missing data %, outliers, and statistics

**Independent Test**: Run `python -m src.cli qc --symbols SPY` after ingestion and verify Markdown report is generated in reports/ directory

### Implementation for User Story 2

- [ ] T026 [P] [US2] Create QualityReport dataclass in src/models/quality_report.py with fields: symbol, timeframe, total_bars_expected, total_bars_received, missing_pct, outlier_count, outliers list, missing_ranges list, statistics dict
- [ ] T027 [P] [US2] Create OutlierBar and MissingDataRange dataclasses in src/models/quality_report.py
- [ ] T028 [US2] Implement QualityCheckService class in src/services/quality_check.py with run_checks() method that reads Parquet file and calculates QC metrics
- [ ] T029 [US2] Add calculate_missing_pct() method in QualityCheckService to compute (expected - received) / expected * 100
- [ ] T030 [US2] Add detect_outliers() method in QualityCheckService to flag bars with >20% intrabar price change using abs((close - open) / open) > 0.20 formula
- [ ] T031 [US2] Add calculate_statistics() method in QualityCheckService to compute min/max/mean for OHLCV columns using pandas describe()
- [ ] T032 [US2] Add identify_missing_ranges() method in QualityCheckService to find gaps in timestamp sequence and classify as market holidays vs unknown gaps
- [ ] T033 [US2] Implement ReportGenerator.generate_markdown() in src/services/quality_check.py to create Markdown report with tables for statistics, missing ranges, and outliers
- [ ] T034 [US2] Create CLI qc command in src/cli/qc.py with argument parsing for --symbols, --data-dir, --report-dir, --format, --fail-threshold, --show-outliers flags
- [ ] T035 [US2] Add threshold checking in src/cli/qc.py to exit with code 3 if missing_pct > fail_threshold (default 10%)
- [ ] T036 [US2] Add JSON report format support in ReportGenerator.generate_json() for programmatic parsing
- [ ] T037 [US2] Auto-generate reports after ingestion if quality_check.auto_report=true in config.yaml

**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently - users can download data and verify its quality

---

## Phase 5: User Story 3 - Simple Configuration & Automation (Priority: P2)

**Goal**: Enable configuration-driven data downloads through YAML file for automation

**Independent Test**: Edit config.yaml to change symbols list, run `python -m src.cli ingest` without flags, and verify only configured symbols are downloaded

### Implementation for User Story 3

- [ ] T038 [US3] Enhance ConfigLoader.load_config() in src/lib/config_loader.py to support environment variable expansion in config.yaml (${VAR_NAME} syntax)
- [ ] T039 [US3] Add config validation in src/lib/config_loader.py to check symbols list is non-empty, dates are valid format, timeframe matches regex ^\d+(Min|Hour|Day)$
- [ ] T040 [US3] Add config validation for compression type (must be snappy, gzip, or none) and missing_data_threshold (must be 0.0-1.0)
- [ ] T041 [US3] Update src/cli/ingest.py to use config values as defaults when command-line flags are not provided
- [ ] T042 [US3] Update src/cli/qc.py to use config values for missing_data_threshold and outlier_threshold when not overridden by flags
- [ ] T043 [US3] Add --dry-run flag support in src/cli/ingest.py to validate configuration and credentials without downloading data
- [ ] T044 [US3] Create example automation script docs/daily_update.sh showing cron job for incremental updates (--start yesterday --end today)

**Checkpoint**: All user stories should now be independently functional - complete configuration-driven automation achieved

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories, plus performance validation and edge case testing

- [ ] T045 [P] Add comprehensive docstrings (Google style) to all public classes and methods in src/models/, src/services/, src/lib/
- [ ] T046 [P] Add type hints to all function signatures across src/ directory
- [ ] T047 [P] Create comprehensive README.md with installation, configuration, usage examples, and troubleshooting section
- [ ] T048 [P] Add logging configuration in src/cli/__init__.py to support --verbose and --quiet flags with appropriate log levels
- [ ] T049 [P] Add example config.yaml in repository root demonstrating S&P 500 top 50 symbols, 2-year date range, 1Min timeframe
- [ ] T050 Validate quickstart.md instructions by following setup steps from scratch in clean environment
- [ ] T051 Run sample ingestion (`python -m src.cli ingest --symbols SPY --start 2024-01-01 --end 2024-12-31`) to verify end-to-end functionality
- [ ] T052 Run sample QC check (`python -m src.cli qc --symbols SPY`) to verify report generation
- [ ] T053 Test error scenarios: invalid credentials, rate limiting, missing config file, invalid symbols
- [ ] T054 [P] Benchmark single-symbol ingestion time on baseline hardware (4-core CPU, 16GB RAM) and verify FR-005 compliance (<5 min for 5yr SPY data)
- [ ] T055 [P] Benchmark 50-symbol parallel ingestion (4 workers) and verify SC-001 compliance (<1hr total)
- [ ] T056 Test network interruption recovery by simulating connection drop mid-download and verifying resume without data loss (SC-006 validation)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3-5)**: All depend on Foundational phase completion
  - User stories can then proceed in parallel (if staffed)
  - Or sequentially in priority order (P1 → P1 → P2)
- **Polish (Phase 6)**: Depends on all desired user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories
- **User Story 2 (P1)**: Can start after Foundational (Phase 2) - Reads Parquet files created by US1 but doesn't depend on US1 implementation (can mock data)
- **User Story 3 (P2)**: Can start after Foundational (Phase 2) - Enhances US1 but US1 must exist for config to be useful

### Within Each User Story

- Models before services (dataclasses define structure used by services)
- Services before CLI (CLI calls services)
- Core implementation before integration (base functions before orchestration)
- Story complete before moving to next priority

### Parallel Opportunities

- All Setup tasks marked [P] can run in parallel (Phase 1)
- All Foundational tasks marked [P] can run in parallel (Phase 2)
- Once Foundational phase completes, User Stories 1 and 2 can start in parallel (both P1, independent)
- Models within a story marked [P] can run in parallel
- Polish tasks marked [P] can run in parallel (Phase 6)

---

## Parallel Example: User Story 1

```bash
# Launch models in parallel (different files, no dependencies):
Task T014 [P] [US1]: Create MarketBar dataclass
Task T015 [P] [US1]: Create DataConfig dataclass

# Then service layer sequentially (depends on models):
Task T016 [US1]: Implement IngestionService (uses MarketBar, DataConfig)
Task T017 [US1]: Add pagination to IngestionService
Task T018 [US1]: Add retry logic to IngestionService
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (6 tasks)
2. Complete Phase 2: Foundational (7 tasks - CRITICAL)
3. Complete Phase 3: User Story 1 (12 tasks)
4. **STOP and VALIDATE**: Test User Story 1 independently
5. Run sample: `python -m src.cli ingest --symbols SPY --start 2023-01-01 --end today`
6. Verify: data/SPY_1Min.parquet exists with correct schema
7. Deploy/demo if ready (functional data pipeline)

**MVP Task Count**: 6 + 7 + 12 = 25 tasks to working data pipeline

### Incremental Delivery

1. Complete Setup + Foundational (13 tasks) → Foundation ready
2. Add User Story 1 (12 tasks) → Test independently → Demo (MVP: data ingestion!)
3. Add User Story 2 (12 tasks) → Test independently → Demo (QC reports!)
4. Add User Story 3 (7 tasks) → Test independently → Demo (automation!)
5. Add Polish + Validation (12 tasks) → Production-ready system
6. Each story adds value without breaking previous stories

**Total Task Count**: 56 tasks for complete feature

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together (13 tasks)
2. Once Foundational is done:
   - Developer A: User Story 1 (12 tasks)
   - Developer B: User Story 2 (12 tasks)
   - Developer C: User Story 3 (7 tasks)
3. Stories complete and integrate independently
4. Team reunites for Polish (12 tasks)

**Timeline Estimate** (7-day deadline):
- Day 1: Setup + Foundational (T001-T013)
- Day 2-3: User Story 1 (T014-T025)
- Day 4-5: User Story 2 (T026-T037)
- Day 6: User Story 3 (T038-T044)
- Day 7: Polish + Validation + Performance Testing (T045-T056)

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- No tests requested in specification - pure implementation tasks
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence

---

**Ready to implement**: Start with Phase 1 (Setup) → Phase 2 (Foundational) → Phase 3 (US1 MVP)
