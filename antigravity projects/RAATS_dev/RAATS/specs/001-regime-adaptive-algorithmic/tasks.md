# Tasks: Regime-Adaptive Algorithmic Trading System (RAATS)

**Input**: Design documents from `/specs/001-regime-adaptive-algorithmic/`  
**Prerequisites**: plan.md ✅, spec.md ✅, research.md ✅, data-model.md ✅, contracts/ ✅

**Tests**: Following the Constitution's **Validation-First (NON-NEGOTIABLE)** principle, unit tests are REQUIRED for all calculation functions (Hurst, ADX, Regime Detection, Position Sizing). Tests will be written FIRST per TDD methodology.

**Organization**: Tasks are grouped by user story (P1-P4) to enable independent implementation and testing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1-US4)
- Include exact file paths in descriptions

## Path Conventions

- **Single Python project**: `src/`, `tests/` at repository root
- All modules follow the linear pipeline architecture: `data/ → features/ → strategies/ → risk/ → execution/ → validation/ → reporting/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization, environment setup, and dependency installation

- [ ] T001 Create project directory structure per implementation plan (`src/`, `tests/`, `data/`, `specs/`)
- [ ] T002 Initialize Python project with `requirements.txt` (pandas, numpy, scipy, talib, pyarrow, pyyaml, pytest, ccxt)
- [ ] T003 [P] Create configuration file at `src/config/parameters.yaml` with regime thresholds and risk parameters
- [ ] T004 [P] Create sample OHLCV data generator script at `tests/fixtures/generate_sample_data.py`
- [ ] T005 [P] Setup pytest configuration in `pytest.ini` with coverage reporting
- [ ] T006 [P] Create README.md from quickstart template with installation instructions

**Checkpoint**: Project structure is ready for module development

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core data loading and preprocessing infrastructure that ALL user stories depend on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T007 Implement OHLCV data loader in `src/data/loader.py` with Parquet support
- [ ] T008 [P] Implement data preprocessor in `src/data/preprocessor.py` with forward-fill (≤3 bars) and gap validation (FR-013)
- [ ] T009 [P] Implement SQLite storage layer in `src/data/storage.py` for portfolio state and trade logs
- [ ] T010 [P] Create database schema SQL file at `src/data/schema.sql` (trades, portfolio_snapshots, regime_log tables)
- [ ] T011 [P] Setup Python logging configuration in `src/config/__init__.py` with JSON formatter
- [ ] T012 Write unit tests for data loader in `tests/unit/test_loader.py` (test Parquet read, date range filtering)
- [ ] T013 [P] Write unit tests for preprocessor in `tests/unit/test_preprocessor.py` (test forward-fill, gap rejection)

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - Regime Detection (Priority: P1) 🎯 MVP

**Goal**: Automatically classify market state into 4 regimes (Quiet Trend, Volatile Trend, Quiet Range, Noise) using Hurst, ADX, and Volatility Ratio

**Independent Test**: Feed historical OHLCV data and verify output matches expected regime per Logic Table (SC-001: >80% accuracy)

### Tests for User Story 1 (TDD - Write FIRST, Ensure FAIL)

- [ ] T014 [P] [US1] Write unit tests for Hurst Exponent in `tests/unit/test_hurst.py` (test random walk H=0.5, trending H>0.6, mean-reverting H<0.4)
- [ ] T015 [P] [US1] Write unit tests for indicators in `tests/unit/test_indicators.py` (test ADX calculation, ATR calculation, volatility ratio)
- [ ] T016 [P] [US1] Write unit tests for regime detector in `tests/unit/test_regime.py` (test entry conditions, exit conditions with hysteresis, NOISE default, state counting)
- [ ] T017 [P] [US1] Write integration test for regime pipeline in `tests/integration/test_regime_pipeline.py` (test full data → features → regime classification flow)

### Implementation for User Story 1

- [ ] T018 [P] [US1] Implement Hurst Exponent calculation in `src/features/hurst.py` using Rescaled Range (R/S) method (SciPy)
- [ ] T019 [P] [US1] Implement ADX and ATR calculations in `src/features/indicators.py` using TA-Lib
- [ ] T020 [US1] Implement volatility ratio calculation in `src/features/indicators.py` (ATR14/ATR100)
- [ ] T021 [US1] Create `RegimeState` enum and `MarketFeatures` dataclass in `src/features/regime.py`
- [ ] T022 [US1] Implement `RegimeDetector` class in `src/features/regime.py` with hysteresis state machine per contract
- [ ] T023 [US1] Add NOISE regime default during warm-up period (<300 bars) per FR-012
- [ ] T024 [US1] Add structured logging for regime changes in `src/features/regime.py` (log old/new state, Hurst, ADX, Vol Ratio)

**Checkpoint**: Regime Detection is fully functional - can run tests and visualize regime classification on historical data

---

## Phase 4: User Story 2 - Strategy Execution (Priority: P2)

**Goal**: Execute regime-specific strategies (Trend Following, Mean Reversion, Preservation) based on detected regime

**Independent Test**: Simulate regime changes and verify correct strategy signals are generated

### Tests for User Story 2 (TDD - Write FIRST, Ensure FAIL)

- [ ] T025 [P] [US2] Write unit tests for base strategy in `tests/unit/test_strategies.py` (test abstract Strategy class)
- [ ] T026 [P] [US2] Write unit tests for Trend Following strategy in `tests/unit/test_trend.py` (test EMA crossover signal, Donchian breakout signal, Chandelier exit)
- [ ] T027 [P] [US2] Write unit tests for Mean Reversion strategy in `tests/unit/test_mean_reversion.py` (test RSI(2) extremes, Bollinger Band reversal)
- [ ] T028 [P] [US2] Write integration test for strategy execution in `tests/integration/test_strategy_execution.py` (test regime → strategy mapping)

### Implementation for User Story 2

- [ ] T029 [P] [US2] Create abstract `Strategy` base class in `src/strategies/base.py` with `generate_signal()` method
- [ ] T030 [P] [US2] Implement `TrendFollowingStrategy` in `src/strategies/trend.py` with EMA crossover and Donchian channel logic
- [ ] T031 [P] [US2] Implement `MeanReversionStrategy` in `src/strategies/mean_reversion.py` with RSI(2) and Bollinger Band logic
- [ ] T032 [P] [US2] Implement `PreservationStrategy` in `src/strategies/preservation.py` (close positions, reject new entries)
- [ ] T033 [US2] Create `TradeSignal` dataclass in `src/strategies/ base.py` (timestamp, symbol, side, regime, strategy, price, stop_loss)
- [ ] T034 [US2] Implement strategy selector logic in `src/execution/engine.py` (map regime to active strategy)

**Checkpoint**: Strategy Execution works - can generate trade signals based on regime

---

## Phase 5: User Story 3 - Dynamic Position Sizing (Priority: P3)

**Goal**: Calculate position sizes using Inverse Volatility Scaling with Regime Multipliers to normalize risk

**Independent Test**: Calculate position sizes for different volatility levels and regimes, verify multipliers applied correctly

### Tests for User Story 3 (TDD - Write FIRST, Ensure FAIL)

- [ ] T035 [P] [US3] Write unit tests for position sizing in `tests/unit/test_sizing.py` (test formula, regime multipliers, NOISE=0x)
- [ ] T036 [P] [US3] Write unit tests for correlation filter in `tests/unit/test_correlation.py` (test Pearson correlation calculation, 0.7 threshold rejection)
- [ ] T037 [P] [US3] Write unit tests for portfolio risk in `tests/unit/test_portfolio.py` (test VaR formula, portfolio heat cap)

### Implementation for User Story 3

- [ ] T038 [P] [US3] Implement `PositionSizingParams` dataclass in `src/risk/sizing.py` (account_equity, base_risk_pct, regime_multipliers)
- [ ] T039 [US3] Implement `calculate_position_size()` function in `src/risk/sizing.py` using Inverse Volatility formula with regime multipliers
- [ ] T040 [P] [US3] Implement correlation filter in `src/risk/correlation.py` (calculate Pearson correlation between new signal and existing positions)
- [ ] T041 [P] [US3] Implement portfolio risk manager in `src/risk/portfolio.py` (calculate total exposure, portfolio heat cap per VaR formula)
- [ ] T042 [US3] Create `Position` and `Portfolio` dataclasses in `src/risk/portfolio.py` per data model
- [ ] T043 [US3] Integrate position sizing into execution engine in `src/execution/engine.py` (calculate size before creating position)
- [ ] T044 [US3] Add correlation filter check in `src/execution/engine.py` (reject trade if correlation >0.7)

**Checkpoint**: Position Sizing works - risk is normalized across different regimes and volatility conditions

---

## Phase 6: User Story 4 - Validation & Safety (Priority: P4)

**Goal**: Validate strategies using Walk-Forward Analysis (WFE >0.6) and prevent excessive risk via correlation checks and Monte Carlo stress testing

**Independent Test**: Run WFA harness and correlation filter with dummy data, verify WFE calculation and trade rejection logic

### Tests for User Story 4 (TDD - Write FIRST, Ensure FAIL)

- [ ] T045 [P] [US4] Write unit tests for WFA in `tests/unit/test_wfa.py` (test rolling window split, WFE ratio calculation)
- [ ] T046 [P] [US4] Write unit tests for Monte Carlo in `tests/unit/test_monte_carlo.py` (test trade shuffling, drawdown calculation, 95th percentile)
- [ ] T047 [P] [US4] Write integration test for full validation pipeline in `tests/integration/test_validation.py` (test WFA → MC → acceptance criteria)

### Implementation for User Story 4

- [ ] T048 [US4] Implement Walk-Forward Analysis harness in `src/validation/wfa.py` (12-month train, 3-month test, rolling windows)
- [ ] T049 [US4] Implement WFE ratio calculation in `src/validation/wfa.py` (out-of-sample returns / in-sample returns)
- [ ] T050 [US4] Add minimum data requirement check in `src/validation/wfa.py` (require 24 months per FR-014)
- [ ] T051 [P] [US4] Implement Monte Carlo simulation in `src/validation/monte_carlo.py` (shuffle trades, calculate equity curve, track max drawdown)
- [ ] T052 [US4] Implement 95th percentile drawdown calculation in `src/validation/monte_carlo.py` (must be <35% per Constitution)
- [ ] T053 [US4] Create validation acceptance gates in `src/validation/wfa.py` (WFE >0.6, MC DD <35%)
- [ ] T054 [US4] Add GPU acceleration option in `src/validation/monte_carlo.py` with CuPy fallback to NumPy

**Checkpoint**: Validation framework complete - can run WFA and Monte Carlo on strategies before production

---

## Phase 7: Reporting & Visualization (Enhancement)

**Goal**: Generate automated reports showing WFE scores, drawdown analysis, and regime breakdown for operational visibility

**Independent Test**: Run backtest and verify HTML report generation with all key metrics

- [ ] T055 [P] [R1] Implement metrics calculator in `src/reporting/metrics.py` (WFE score, max drawdown, regime time distribution)
- [ ] T056 [P] [R1] Implement visualization generator in `src/reporting/visualizations.py` (regime heatmap, equity curve charts using matplotlib)
- [ ] T057 [R1] Implement HTML report generator in `src/reporting/reports.py` (monthly WFE, drawdown report, regime breakdown)
- [ ] T058 [P] [R1] Add PDF export option in `src/reporting/reports.py` (optional enhancement)

**Checkpoint**: Reporting module provides automated visibility into system health

---

## Phase 8: Execution Engine (Integration Phase)

**Goal**: Integrate all components into a unified backtesting engine following the linear pipeline architecture

**Independent Test**: Run end-to-end backtest with sample data and verify all components work together

- [ ] T059 Implement main `BacktestEngine` class in `src/execution/engine.py` (orchestrate data → features → regime → strategy → sizing → trade execution)
- [ ] T060 Add state management in `src/execution/engine.py` (track portfolio, positions, regime history)
- [ ] T061 Implement trade execution logic in `src/execution/engine.py` (create positions, apply sizing, check correlation)
- [ ] T062 Add persistence layer integration in `src/execution/engine.py` (save trades to SQLite, log regime changes)
- [ ] T063 Implement performance reporting in `src/execution/engine.py` (calculate returns, Sharpe ratio, max drawdown)
- [ ] T064 Write end-to-end integration test in `tests/integration/test_engine.py` (full backtest with 24 months of data)

**Checkpoint**: Backtesting engine is complete and can run full historical simulations

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Final improvements, documentation, and production readiness

- [ ] T065 [P] Create comprehensive documentation in `docs/API.md` (document all public functions, classes, parameters)
- [ ] T066 [P] Update `quickstart.md` with actual file paths and working examples from implementation
- [ ] T067 [P] Add Docker configuration in `Dockerfile` (Python 3.10-slim, TA-Lib installation, CUDA support for GPU)
- [ ] T068 [P] Create `requirements.txt` with pinned versions (NumPy, Pandas, SciPy, TA-Lib, CCXT, CuPy optional)
- [ ] T069 Code cleanup and refactoring (remove dead code, improve naming, add type hints)
- [ ] T070 Run full test suite with coverage report (ensure >90% coverage per Constitution)
- [ ] T071 [P] Performance profiling and optimization (identify bottlenecks in Hurst/ADX calculations)
- [ ] T072 Security audit (check for hardcoded API keys, validate input sanitization)
- [ ] T073 Create deployment guide in `docs/DEPLOYMENT.md` (VPS setup, environment variables, monitoring)
- [ ] T074 Run quickstart validation (follow `quickstart.md` from scratch to verify instructions work)

**Checkpoint**: System is production-ready for backtesting deployment

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - start immediately
- **Foundational (Phase 2)**: Depends on Setup - BLOCKS all user stories
- **User Story 1 (Phase 3)**: Depends on Foundational - MVP core functionality
- **User Story 2 (Phase 4)**: Depends on Foundational + US1 (needs regime classification)
- **User Story 3 (Phase 5)**: Depends on Foundational + US1 + US2 (needs regime + signals)
- **User Story 4 (Phase 6)**: Depends on Foundational + US1 + US2 + US3 (needs full execution pipeline)
- **Reporting (Phase 7)**: Depends on US4 (needs validation metrics)
- **Execution Engine (Phase 8)**: Depends on US1-US4 (integrates all components)
- **Polish (Phase 9)**: Depends on Execution Engine completion

### User Story Dependencies

```
Foundational (T007-T013)
    ↓
US1: Regime Detection (T014-T024)
    ↓
US2: Strategy Execution (T025-T034)
    ↓
US3: Position Sizing (T035-T044)
    ↓
US4: Validation (T045-T054)
    ↓
Reporting (T055-T058)
    ↓
Execution Engine (T059-T064)
    ↓
Polish (T065-T074)
```

### Within Each User Story

1. **Write tests FIRST** (TDD - ensure they FAIL)
2. Implement calculation/core logic (make tests PASS)
3. Add integration with other components
4. Add logging and error handling
5. Verify independent functionality

### Parallel Opportunities

- **Setup Phase**: T003, T004, T005, T006 (different files)
- **Foundational Phase**: T008, T009, T010, T011 (after T007 completes)
- **US1 Tests**: T014, T015, T016, T017 (all test files)
- **US1 Implementation**: T018, T019 (different modules)
- **US2 Tests**: T025, T026, T027, T028 (all test files)
- **US2 Strategies**: T029, T030, T031, T032 (different strategy files)
- **US3 Tests**: T035, T036, T037 (all test files)
- **US4 Tests**: T045, T046, T047 (all test files)
- **Reporting**: T055, T056 (different modules)
- **Polish**: T065, T066, T067, T068, T071 (documentation and optimization)

---

## Parallel Example: User Story 1 (Regime Detection)

```bash
# Launch all tests for US1 together (write first, ensure FAIL):
pytest tests/unit/test_hurst.py &          # T014
pytest tests/unit/test_indicators.py &     # T015
pytest tests/unit/test_regime.py &         # T016
pytest tests/integration/test_regime_pipeline.py &  # T017

# Launch parallel implementations (after tests fail):
# T018: Implement Hurst in src/features/hurst.py
# T019: Implement ADX/ATR in src/features/indicators.py
# (These can be done simultaneously - different files)
```

---

## Implementation Strategy

### MVP First (User Story 1 Only - Regime Detection)

1. Complete Phase 1: Setup (T001-T006)
2. Complete Phase 2: Foundational (T007-T013) - **CRITICAL BLOCKER**
3. Complete Phase 3: User Story 1 (T014-T024)
4. **STOP and VALIDATE**:
   - Run `pytest tests/unit/test_regime.py`
   - Test regime classification on 24 months of BTC-USD hourly data
   - Verify >80% accuracy per SC-001
5. Deploy MVP for regime visualization and analysis

### Incremental Delivery

1. **Foundation** (Setup + Foundational) → Data loading ready
2. **MVP** (+ US1) → Regime Detection works → Demo regime classification
3. **Increment 2** (+ US2) → Strategy signals work → Demo signal generation
4. **Increment 3** (+ US3) → Position sizing works → Demo risk-adjusted sizing
5. **Increment 4** (+ US4) → Validation works → Demo WFA and Monte Carlo
6. **Production** (+ Reporting + Engine + Polish) → Full backtesting system

### Parallel Team Strategy

With 2-3 developers after Foundational phase completes:

1. **Developer A**: User Story 1 (Regime Detection) - **Priority 1**
2. **Developer B**: User Story 2 (Strategy Execution) - **Starts after US1**
3. **Developer C**: User Story 3 (Position Sizing) - **Starts after US2**

---

## Constitution Compliance Checklist

- [x] **Data-Driven Truth**: All calculations use quantifiable metrics (Hurst, ADX, Volatility Ratio)
- [x] **Validation-First**: TDD enforced - tests written before implementation
- [x] **Regime Logic Integrity**: Hysteresis implemented in T022
- [x] **Simplicity Over Sophistication**: Linear pipeline, no microservices, modular Python packages
- [x] **Observable and Testable**: Logging added in T024, T044; all functions independently testable

---

## Success Criteria Validation

- **SC-001**: Regime detection accuracy >80% → Validated in T017 integration test
- **SC-002**: WFE ratio >0.6 → Validated in T048-T053 (WFA implementation)
- **SC-003**: Monte Carlo 95th percentile DD <35% → Validated in T051-T052

---

## Notes

- **[P] tasks** = Different files, no dependencies, can run in parallel
- **[Story] label** = Maps task to specific user story for traceability
- **TDD mandatory**: Constitution requires tests FIRST, then implementation
- **Commit after each task** or logical group
- **Stop at any checkpoint** to validate story independently
- **GPU acceleration** (T054) is OPTIONAL - system must work on CPU
- **CCXT integration** is deferred to future phases (live trading not in Phase 1 per FR-011)
