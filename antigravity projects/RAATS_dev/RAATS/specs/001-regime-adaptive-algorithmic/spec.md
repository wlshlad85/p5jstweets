# Feature Specification: Regime-Adaptive Algorithmic Trading System (RAATS)

**Feature Branch**: `001-regime-adaptive-algorithmic`
**Created**: 2025-11-21
**Status**: Draft
**Input**: User PRD

## Clarifications

### Session 2025-11-21

- Q: What is the primary deployment mode for Phase 1? → A: Backtesting-first with live trading hooks (Option A - De-risks by validating regime logic on historical data before capital is at risk)
- Q: What should the system's initial regime state be before sufficient data is available? → A: Start in NOISE regime until calculations are valid (Option C - Prevents trading during warm-up period with unreliable signals)
- Q: How should the system handle data gaps during backtesting? → A: Forward-fill with gap threshold limit (Option B - Fill ≤3 bars with last value; reject if >10 bars missing in 100-bar window)
- Q: What is the minimum amount of historical data required to run a valid WFA? → A: 24 months (2 years) of hourly data (~17,520 bars for 4-5 walk-forward iterations)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Regime Detection (Priority: P1)

As a trader, I want the system to automatically classify the current market state into one of four regimes (Quiet Trend, Volatile Trend, Quiet Range, Noise) so that the appropriate trading strategy can be selected.

**Why this priority**: This is the core "Brain" of the system. Without accurate regime detection, the rest of the system cannot function correctly.

**Independent Test**: Can be tested by feeding historical OHLCV data and verifying that the output state matches the expected classification based on the logic table.

**Regime Logic Table**:

| Regime State | Criteria (Logic) | Environment Description |
| :--- | :--- | :--- |
| **1. QUIET TREND** | $H > 0.6$ AND $ADX > 25$ AND $Vol < 1.2$ | Strong persistence, low volatility. The "Grind." Best for trading. |
| **2. VOLATILE TREND** | $H > 0.6$ AND $ADX > 25$ AND $Vol > 1.2$ | Strong persistence, high volatility. The "Breakout." Risky but profitable. |
| **3. QUIET RANGE** | $H < 0.4$ AND $ADX < 20$ AND $Vol < 1.0$ | Anti-persistence. The "Accumulation." Mean Reversion effective. |
| **4. NOISE / CHOP** | ($Vol > 1.5$ AND $ADX < 20$) OR ($0.4 < H < 0.6$) | Random Walk. No statistical edge. |

*Constraint:* Logic must implement **Hysteresis** to prevent state flickering (e.g., Enter Trend at ADX 25, Exit at ADX 20).

**Acceptance Scenarios**:

1. **Given** OHLCV data where H > 0.6, ADX > 25, and Vol < 1.2, **When** the regime detector runs, **Then** it should output "QUIET TREND".
2. **Given** OHLCV data where H > 0.6, ADX > 25, and Vol > 1.2, **When** the regime detector runs, **Then** it should output "VOLATILE TREND".
3. **Given** OHLCV data where H < 0.4, ADX < 20, and Vol < 1.0, **When** the regime detector runs, **Then** it should output "QUIET RANGE".
4. **Given** OHLCV data that does not match the above, **When** the regime detector runs, **Then** it should output "NOISE".
5. **Given** the system is in "Trend" state (ADX > 25), **When** ADX drops to 22 (but > 20), **Then** the system should remain in "Trend" state (Hysteresis).

---

### User Story 2 - Strategy Execution (Priority: P2)

As a trader, I want the system to execute specific strategies based on the detected regime so that I can profit from the current market conditions.

**Why this priority**: This is the "Body" of the system that actually generates trades.

**Independent Test**: Can be tested by simulating regime changes and verifying that the correct strategy signals are generated.

**Strategy Mapping**:

- **Strategy A: Trend Following**
  - *Active Regimes:* Quiet Trend, Volatile Trend.
  - *Signal:* EMA Crossover or Donchian Channel Breakout.
  - *Exit:* Trailing Stop (ATR Chandelier Exit).
- **Strategy B: Mean Reversion**
  - *Active Regimes:* Quiet Range.
  - *Signal:* RSI (2-period) extremes or Bollinger Band reversal.
  - *Exit:* Fixed Target (Mean) or Time-based.
- **Strategy C: Preservation**
  - *Active Regimes:* Noise / Volatile Range.
  - *Action:* Close all positions. Reject new entries.

**Acceptance Scenarios**:

1. **Given** the regime is "Quiet Trend", **When** an EMA crossover occurs, **Then** a "Trend Following" entry signal is generated.
2. **Given** the regime is "Quiet Range", **When** RSI hits an extreme, **Then** a "Mean Reversion" entry signal is generated.
3. **Given** the regime is "Noise", **When** any signal occurs, **Then** no trade is executed (Cash position).

---

### User Story 3 - Dynamic Position Sizing (Priority: P3)

As a risk manager, I want the system to adjust position sizes based on volatility and regime so that risk is normalized.

**Why this priority**: This is the "Accelerator" that manages risk and enhances returns.

**Independent Test**: Can be tested by calculating position sizes for different volatility levels and regimes.

**Core Formula**:
$$\text{Position Size} = \frac{\text{Account Equity} \times \text{Risk \%}}{\text{Stop Loss Distance}} \times \text{Regime Multiplier}$$

**Regime Multipliers**:

- **Quiet Trend:** 1.50x (Aggressive)
- **Quiet Range:** 1.00x (Neutral)
- **Volatile Trend:** 0.60x (Defensive)
- **Noise:** 0.00x (Flat)

**Acceptance Scenarios**:

1. **Given** a "Quiet Trend" regime, **When** calculating position size, **Then** a 1.5x multiplier is applied.
2. **Given** a "Volatile Trend" regime, **When** calculating position size, **Then** a 0.6x multiplier is applied.
3. **Given** a "Noise" regime, **When** calculating position size, **Then** the size is 0.

---

### User Story 4 - Validation & Safety (Priority: P4)

As a system architect, I want the system to validate strategies using Walk-Forward Analysis and prevent excessive risk via correlation checks.

**Why this priority**: Ensures long-term robustness and safety.

**Independent Test**: Can be tested by running the WFA harness and correlation filter with dummy data.

**Acceptance Scenarios**:

1. **Given** a new trade signal, **When** it has > 0.7 correlation with existing positions, **Then** the trade is rejected.
2. **Given** a strategy optimization, **When** WFE ratio is < 0.6, **Then** the strategy is flagged as failed.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST calculate Hurst Exponent (100-300 bars), ADX (14), and Volatility Ratio (ATR14/ATR100).
- **FR-002**: System MUST classify market state into Quiet Trend, Volatile Trend, Quiet Range, or Noise using the defined Logic Table.
- **FR-003**: System MUST implement hysteresis to prevent state flickering.
- **FR-004**: System MUST execute Trend Following strategy in Trend regimes.
- **FR-005**: System MUST execute Mean Reversion strategy in Quiet Range regime.
- **FR-006**: System MUST stay in Cash during Noise regimes.
- **FR-007**: System MUST calculate position size using Inverse Volatility Scaling and Regime Multipliers.
- **FR-008**: System MUST reject trades with > 0.7 correlation to active positions.
- **FR-009**: System MUST limit total portfolio risk using VaR formula: Total Max Risk = $\sqrt{\text{Number of Strategies}} \times \text{Base Risk per Strategy}$.
- **FR-010**: System MUST support Walk-Forward Analysis for strategy validation (WFE > 0.6).
- **FR-011**: Phase 1 deployment MUST prioritize backtesting on historical data; live exchange connectivity is deferred to future phases.
- **FR-012**: System MUST default to NOISE regime during warm-up period (before 300 bars available for Hurst calculation) to prevent unreliable trade signals.
- **FR-013**: System MUST forward-fill data gaps up to 3 bars; if >10 bars are missing in any 100-bar window, indicators are invalidated and regime defaults to NOISE.
- **FR-014**: System MUST require minimum 24 months of historical hourly data (~17,520 bars) to perform statistically valid Walk-Forward Analysis.

### Key Entities

- **MarketData**: OHLCV data stream.
- **Regime**: The classified state of the market.
- **Strategy**: The logic for generating buy/sell signals.
- **Position**: An active trade with defined size and risk.
- **Portfolio**: The collection of all active positions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Regime detection accurately classifies > 80% of historical market phases (visual verification).
- **SC-002**: Walk-Forward Efficiency (WFE) ratio > 0.6 for approved strategies.
- **SC-003**: Monte Carlo 95th percentile drawdown < 35%.
