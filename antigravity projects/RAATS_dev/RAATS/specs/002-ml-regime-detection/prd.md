# Product Requirements Document: ML Regime Detection

---
version: 1.0.0
last_updated: 2025-11-23T21:53:20Z
document_type: prd
owner: "ML Feature Team"
status: draft
dependencies:

- prd.md
- spec.md
- constitution.md
- plan.md
- implementation.md
- crossref.md

---

## Feature Purpose

Replace the existing rule-based market regime detection system with a GPU-accelerated machine learning classifier that learns optimal regime classification boundaries from historical market data, improving classification accuracy from ~50% (current baseline) to >80% while maintaining real-time inference latency (<100ms per prediction).

## Problem Analysis & Rationale

### Current State Issues

The existing rule-based regime detector (`src/features/regime.py`) uses hard-coded thresholds:

- Hurst Exponent > 0.6 for trending markets
- ADX > 25 for directional strength
- Volatility Ratio thresholds for quiet vs volatile classification

**Observed Problems:**

1. **Poor Accuracy**: Regime exam on synthetic data showed 50% accuracy (5/10 test cases passed)
2. **Threshold Brittleness**: Synthetic data meeting Hurst > 0.6 is difficult to generate, suggesting thresholds may not reflect real market behavior
3. **No Adaptation**: Cannot learn from market evolution or new asset classes
4. **Limited Feature Set**: Only 3 features; ignores momentum, volume, and cross-temporal patterns

### Approach Comparison

| Approach | Pros | Cons | Timeline | Recommendation |
|----------|------|------|----------|----------------|
| **A: Calibrate Rules** | Simple, explainable, fast inference | Still rigid, manual tuning, limited features | 2 days | ❌ Not recommended - doesn't solve core issue |
| **B: ML Classifier (LSTM)** | Learns from data, adaptable, multi-feature, provides confidence scores | Requires labeled data, GPU dependency, model complexity | 2-3 weeks | ✅ **Recommended** - addresses root cause |
| **C: Hybrid (ML + Rule Fallback)** | Best of both worlds, robust | Increased complexity, maintenance burden | 3-4 weeks | 🟡 Consider for Phase 2 |

**Selected Approach:** Option B (ML Classifier) with rule-based detector retained as emergency fallback.

### Business Impact

**Without this feature:**

- Trading strategies receive incorrect regime signals →15-25% of trades executed in wrong market conditions
- Manual threshold tuning required quarterly as markets evolve
- Unable to expand to new asset classes without domain expert review

**With this feature:**

- Automated regime adaptation to market evolution
- Confidence scoring enables risk management (skip low-confidence regimes)
- Extensible to new assets with minimal retraining

## Users & Roles

### Primary Users

1. **Trading Engine (`src/execution/engine.py`)**
   - **Consumes:** Regime classifications in real-time
   - **SLA Requirement:** <100ms latency per classification
   - **Error Handling:** Must receive regime + confidence score; falls back to NOISE if service unavailable

2. **Strategy Modules** (`src/strategies/`)
   - **Consumes:** Regime labels to select appropriate strategy (trend/mean-reversion/preservation)
   - **Dependency:** Requires regime classification for every bar processed

3. **Risk Management** (`src/risk/`)
   - **Consumes:** Regime confidence scores for position sizing adjustments
   - **Use Case:** Reduce position size when confidence <70%

### Secondary Users

4. **Backtest Framework** (`src/validation/wfa.py`)
   - **Consumes:** Historical regime predictions for walk-forward validation
   - **Requirement:** Must support offline batch prediction mode

5. **Human Operators**
   - **Consume:** Model performance reports, regime distribution charts
   - **Actions:** Approve model deployments, trigger retraining, adjust confidence thresholds

6. **Monitoring Agents**
   - **Consume:** Model health metrics (prediction latency, confidence distribution, drift scores)
   - **Actions:** Alert on anomalies, trigger fallback to rule-based detector

## Feature Requirements

### Functional Requirements

**FR-001: Regime Classification**

- **MUST** classify each market state into one of 4 regimes: `QUIET_TREND`, `VOLATILE_TREND`, `QUIET_RANGE`, `NOISE`
- **MUST** provide classification confidence score (0.0-1.0)
- **MUST** support batch and single-sample inference modes

**FR-002: Real-Time Inference**

- **MUST** process single bar within 100ms (p99 latency)
- **MUST** support batch inference for backtesting (10k bars in <30 seconds)

**FR-003: Model Update Pipeline**

- **MUST** support model retraining on new data
- **MUST** version all model artifacts (weights, scalers, configs)
- **MUST** enable rollback to previous model version within 5 minutes

**FR-004: Fallback Mechanism**

- **MUST** automatically revert to rule-based detector if ML model errors exceed 5% over 1-hour window
- **MUST** log fallback events for human review

**FR-005: API Compatibility**

- **MUST** provide drop-in replacement for current `RegimeDetector.update(features)` interface
- **MUST** publish regime change events to `regime.events` message bus topic

### Non-Functional Requirements

**NFR-001: Latency**

- p50: <50ms
- p99: <100ms
- p99.9: <200ms

**NFR-002: Throughput**

- Minimum: 100 predictions/second (supports 10 assets at 10 updates/sec each)

**NFR-003: Availability**

- Target: 99.5% uptime (excludes planned maintenance)
- Fallback to rule-based ensures system never fully blocked

**NFR-004: GPU Dependency**

- **MUST** function on CPU-only systems (with degraded performance: <1s latency acceptable)
- **SHOULD** utilize GPU when available for training and inference

**NFR-005: Resource Constraints**

- Training: Max 12 GPU hours per training run
- Inference: Max 1GB RAM per model instance
- Storage: Max 100MB per model artifact

**NFR-006: Reproducibility**

- All training runs must be reproducible via config + random seed
- Model artifacts must include training data hash for provenance

## KPIs & Success Criteria

### Primary KPIs

| Metric | Baseline (Rule-Based) | Target (ML) | Measurement Method |
|--------|----------------------|-------------|-------------------|
| **Classification Accuracy** | ~50% (synthetic exam) | **≥80%** | Hold-out test set (15% of data, chronologically last) |
| **Per-Class F1 Score** | Not measured | **≥0.70** for each of 4 classes | Macro-averaged F1 on test set |
| **Regime Change Detection Recall** | Not measured | **≥75%** | Percentage of actual regime transitions detected within 3 bars |
| **False Positive Rate (Regime Changes)** | ~20% (estimated flickering) | **≤10%** | Spurious regime changes per 1000 bars |

### Secondary KPIs

| Metric | Target | Measurement |
|--------|--------|-------------|
| **Prediction Confidence (Mean)** | ≥0.75 | Average softmax probability of predicted class |
| **Inference Latency (p99)** | <100ms | Production telemetry |
| **Model Drift Detection** | Alert if accuracy drops >5% over 7-day rolling window | Continuous monitoring |

### Example Backtest Metric Table

```
Asset: BTC-USD
Test Period: 2023-07-01 to 2023-12-31 (6 months, ~4,380 hourly bars)

Regime             Precision  Recall  F1     Support  Mean Duration (bars)
----------------  ---------  ------  ----  --------  ---------------------
QUIET_TREND          0.82     0.78   0.80    1,245               18.3
VOLATILE_TREND       0.76     0.81   0.78      876               12.1
QUIET_RANGE          0.73     0.69   0.71    1,102               22.7
NOISE                0.88     0.91   0.89    1,157                8.5

Overall Accuracy: 81.2%
Macro F1: 0.795

Regime Change Metrics:
- Total Transitions: 287
- Correctly Detected (±3 bars): 223 (77.7%)
- False Positives: 31 (10.8%)
- Mean Detection Lag: 1.4 bars
```

## Assumptions & Constraints

### Assumptions

| ID | Assumption | Owner | Validation Plan | Status |
|----|------------|-------|-----------------|--------|
| A-001 | CUDA-capable GPU available for training | DevOps | Run `torch.cuda.is_available()` in Phase 0 | ⚠️ **Unvalidated** |
| A-002 | 2+ years hourly market data accessible | Data Eng | Query data warehouse in Phase 0 | ⚠️ **Unvalidated** |
| A-003 | Rule-based labels sufficient for bootstrap | ML Team | Manual review 1,000 samples in Phase 1 | ⚠️ **Unvalidated** |
| A-004 | 4-class regime taxonomy is appropriate | Product | User feedback after Phase 3 | ⚠️ **Unvalidated** |
| A-005 | BTC, ETH, SPY representative of target assets | Product | stakeholder confirmation | ⚠️ **Unvalidated** |

### Constraints

| ID | Constraint | Rationale | Mitigation |
|----|----------|-----------|------------|
| C-001 | Training limited to 12 GPU-hours per run | Cost control | Hyperparameter search must be efficient (Bayesian optimization) |
| C-002 | No manual labeling budget for >1,000 samples | Resource limitation | Use bootstrapped labels from rule-based system |
| C-003 | Must not degrade existing system stability | Production safety | Parallel deployment, gradual rollout, instant rollback capability |
| C-004 | Model artifacts <100MB | Deployment constraints | Use model compression if needed (pruning, quantization) |

## Acceptance Criteria

### Phase 3: Model Evaluation (Must Pass Before Integration)

- [ ] **AC-001:** Test set accuracy ≥80% (strict requirement)
- [ ] **AC-002:** All 4 regime classes achieve F1 ≥0.70
- [ ] **AC-003:** Regime change recall ≥75% on validation transitions
- [ ] **AC-004:** False positive rate ≤10% on test set
- [ ] **AC-005:** p99 inference latency <100ms (measured on production-like hardware)
- [ ] **AC-006:** Model produces valid confidence scores (all predictions have max softmax prob ∈ [0.25, 1.0])

### Phase 4: Integration (Must Pass Before Staging Deployment)

- [ ] **AC-007:** Smoke test: 10,000 consecutive predictions without errors
- [ ] **AC-008:** Backtest P&L neutral or positive vs rule-based baseline over 90-day window
- [ ] **AC-009:** Fallback mechanism triggers correctly when model endpoint unreachable
- [ ] **AC-010:** API response schema matches specification (see spec.md)
- [ ] **AC-011:** Model version embedded in all predictions
- [ ] **AC-012:** Monitoring dashboard shows all required panels (see implementation.md)

### Phase 5: Production Validation

- [ ] **AC-013:** 7-day shadow mode: no degradation in downstream strategy performance
- [ ] **AC-014:** No P0 incidents related to ML model in first 14 days
- [ ] **AC-015:** Model retraining procedure successfully executed by different team member

## Key Questions

### Critical (Phase 0 Validation Required)

| Question | Recommended Answer | Validation Method | Decision Owner |
|----------|-------------------|-------------------|----------------|
| **Q-001:** GPU confirmed available? | Assume YES (RTX 3070+ or equivalent) | Run `nvidia-smi` + `torch.cuda.is_available()` | DevOps Lead |
| **Q-002:** Timeline 2-3 weeks acceptable? | **Recommend Full ML (3 weeks)** for quality | Stakeholder sign-off | Product Manager |
| **Q-003:** Bootstrap labels from rules OK? | **YES** - validate with 1k manual samples | Human review in Phase 1 | ML Tech Lead |
| **Q-004:** Start with BTC/ETH/SPY or broaden? | **Start narrow (BTC/ETH/SPY)**, expand post-MVP | Asset coverage analysis | Product Manager |

### Secondary (Can Be Resolved In Later Phases)

| Question | Recommended Answer | Resolution Phase |
|----------|-------------------|------------------|
| Q-005: Retrain frequency? | Quarterly (every 90 days) | Phase 5 (monitoring) |
| Q-006: Multi-model ensemble? | Defer to Phase 2 (if single model insufficient) | Phase 3 (evaluation) |
| Q-007: Explainability required? | Nice-to-have (attention weights visualization) | Post-MVP |
| Q-008: CPU-only fallback performance acceptable? | Must test in Phase 3, <1s latency acceptable | Phase 3 |

### Unresolved Items Requiring User Input

**DECISION REQUIRED:**

- [ ] **Confirm GPU availability** (blocks Phase 1 training)
- [ ] **Approve 3-week timeline** vs 1-week MVP vs 2-day rule calibration
- [ ] **Accept bootstrap labeling strategy** or allocate budget for manual labeling
- [ ] **Confirm BTC/ETH/SPY as initial asset scope**

**ACTION:** Product Manager to confirm decisions by **EOD Day 0** to unblock Phase 1.

---

## Agent Operating Block

```yaml
agent_usage: |
  - Primary intent: Agents may read and act on this document to create artifacts listed in implementation.md.
  - Agents must validate data availability and GPU presence before training.
  - No automatic promotion to production allowed without manual sign-off.

tooling_interfaces:
  - model_training: "train.py --config configs/regime.yml"
  - model_registry: "mlflow/model-registry"
  - infra_provision: "terraform apply -var=environment=staging"
  - monitoring: "prometheus + grafana"

operational_constraints:
  - max_gpu_hours_per_run: 12
  - max_concurrent_train_jobs: 2
  - data_retention_days: 365

execution_rules:
  - Agents must increment semantic version on each material change.
  - Agents must update crossref.md references on rename/move.
  - Agents must attach evaluation report with each model artifact (metrics + backtest summary).
```
