# Execution Plan: ML Regime Detection

---
version: 1.0.0
last_updated: 2025-11-23T21:56:00Z
document_type: plan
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

## Roadmap Summary

**Goal:** Deploy production-ready ML regime detection model replacing rule-based system, achieving >80% classification accuracy while maintaining <100ms inference latency.

**Duration:** 21 days (3 weeks)

**Team:** 2 FTE (1 ML Engineer, 1 Data Engineer, 0.5 DevOps)

**Success Criteria:** Model passes all acceptance criteria (AC-001 through AC-015 from prd.md) and achieves no regression in backtest Sharpe ratio.

## Phases & Milestones

### Phase 0: Kickoff & Infrastructure Validation

**Duration:** Days 0-1 (2 days)

**Goal:** Validate all prerequisites and setup development environment

**Tasks:**

- [x] Confirm GPU availability
  - Run `nvidia-smi` to check GPU model
  - Run `python -c "import torch; print(torch.cuda.is_available())"` to verify PyTorch CUDA
  - **Acceptance:** Must have CUDA-capable GPU with ≥8GB VRAM
  
- [x] Validate data access
  - Test yfinance API: download 1 week of BTC-USD data
  - Test existing data loader: `OHLCVLoader.load()`
  - **Acceptance:** Can fetch historical data for BTC, ETH, SPY

- [x] Setup ML environment
  - Install PyTorch: `pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118`
  - Install MLflow: `pip install mlflow`
  - Create `configs/regime.yml` template
  - **Acceptance:** All dependencies installed, no import errors

- [x] Create project structure

  ```
  src/ml/
    ├── __init__.py
    ├__ regime_dataset.py
    ├── regime_model.py
    ├── regime_classifier.py (inference wrapper)
    └── training/
        ├── train.py
        ├── evaluate.py
        └── utils.py
  models/
    └── (model artifacts stored here)
  configs/
    └── regime.yml
  ```

**Deliverables:**

- ✅ GPU validation report
- ✅ Environment setup checklist (completed)
- ✅ `configs/regime.yml` template

**Milestone:** M0 - Infrastructure Ready

**Risk Mitigation:**

- If no GPU: Pivot to cloud GPU (AWS g4dn.xlarge ~$0.50/hr)
- If data access issues: Use cached parquet files from previous runs

---

### Phase 1: Data Engineering & Label Bootstrap

**Duration:** Days 1-5 (4 days)

**Goal:** Collect historical data, generate bootstrap labels, create train/val/test splits

**Tasks:**

**Day 1: Data Collection**

- [ ] Run `collect_market_data.py` for BTC-USD, ETH-USD, SPY (2021-2024, hourly)
  - Expected: ~26k bars per asset, ~78k total
- [ ] Store in `data/{symbol}/ohlcv_{start}_{end}.parquet`
- [ ] Verify data quality (no missing bars, no NaN values)

**Day 2-3: Feature Engineering**

- [ ] Implement `FeatureEngine.compute_features()` (20 features from spec.md)
- [ ] Unit test each feature calculation
- [ ] Compute features for full dataset (may take 2-4 hours)
- [ ] Store features: `data/{symbol}/features_{start}_{end}.h5`

**Day 3-4: Label Generation**

- [ ] Run rule-based `RegimeDetector` on all historical data
- [ ] Generate labels: `data/labels_bootstrap_v1.csv`
- [ ] Analyze label distribution:

  ```
  Expected distribution (rough estimate):
  QUIET_TREND: 25% (~19.5k samples)
  VOLATILE_TREND: 15% (~11.7k samples)
  QUIET_RANGE: 25% (~19.5k samples)
  NOISE: 35% (~27.3k samples)
  ```

**Day 4: Label Quality Validation**

- [ ] Randomly sample 1,000 bars
- [ ] Manual review by domain expert (8 hours)
- [ ] Target: >85% agreement with rule-based labels
- [ ] If <85%: Adjust thresholds or expand manual labeling to 5k samples

**Day 5: Dataset Creation**

- [ ] Create train/val/test splits (70/15/15 chronological)
- [ ] Build `RegimeDataset` PyTorch class
- [ ] Create sequence windows (50 bars each)
- [ ] Normalize features (RobustScaler)
- [ ] Save artifacts:
  - `data/splits/train.h5`
  - `data/splits/val.h5`
  - `data/splits/test.h5`
  - `models/feature_scaler.pkl`

**Deliverables:**

- ✅ data/\*/ohlcv_\*.parquet (raw OHLCV)
- ✅ data/\*/features_\*.h5 (computed features)
- ✅ data/labels_bootstrap_v1.csv (bootstrapped labels)
- ✅ data/splits/\*.h5 (train/val/test datasets)
- ✅ data/label_validation_report.md (1k sample review results)

**Milestone:** M1 - Data Pipeline Complete

**Risk Mitigation:**

- If label quality <85%: Allocate 2 extra days for manual labeling (500 samples/day)
- If feature computation too slow: Parallelize across assets/features

---

### Phase 2: Model Prototyping & Training

**Duration:** Days 5-10 (5 days)

**Goal:** Implement LSTM architecture, train baseline model, tune hyperparameters

**Day 5-6: Model Implementation**

- [ ] Implement `RegimeLSTM` architecture (spec.md)
  - Bidirectional LSTM layers
  - Attention mechanism
  - Dense classification head
- [ ] Unit test forward pass (check output shapes)
- [ ] Implement baseline model: LightGBM on flattened features

**Day 7: Initial Training**

- [ ] Train LSTM with default hyperparams
  - Epochs: 50, Batch: 64, LR: 5e-4
  - Expected time: 30-60 min on GPU
- [ ] Train LightGBM baseline
  - Expected time: 5-10 min
- [ ] Compare val accuracy:
  - Target: LSTM >75%, LightGBM >70%

**Day 8-9: Hyperparameter Tuning**

- [ ] Define search space (spec.md hyperparameters table)
- [ ] Run Bayesian optimization (Optuna)

  ```python
  optuna create-study --study-name regime_lstm
  optuna optimize train.py --n-trials 20 --timeout 10h
  ```

- [ ] Budget: 20 trials × 30min = 10 GPU-hours
- [ ] Select best model based on val F1 score

**Day 10: Model Selection & Evaluation**

- [ ] Evaluate best modelo on test set
- [ ] Generate full evaluation report:
  - Classification metrics (accuracy, F1, precision, recall per class)
  - Confusion matrix
  - Regime transition metrics
  - Latency benchmarks
- [ ] Compare vs baseline:
  - Target: LSTM >5% better than LightGBM

**Deliverables:**

- ✅ `src/ml/regime_model.py` (LSTM implementation)
- ✅ `models/regime_lstm_v1.0.0.pt` (trained model)
- ✅ `models/baseline_lgbm_v1.0.0.pkl` (baseline model)
- ✅ `reports/phase2_evaluation.md` (metrics + confusion matrix)
- ✅ MLflow run logs (all training runs)

**Milestone:** M2 - Baseline Model Trained

**Risk Mitigation:**

- If LSTM accuracy <75%: Extend tuning budget to 40 trials (20 GPU-hours)
- If overfitting observed: Increase dropout, add L2 regularization
- If training too slow: Reduce sequence length from 50 to 30 bars

---

### Phase 3: Evaluation, Calibration & QA

**Duration:** Days 10-14 (4 days)

**Goal:** Rigorous testing, confidence calibration, acceptance criteria validation

**Day 10-11: Deep Evaluation**

- [ ] Run model on test set (15% of data)
- [ ] Verify all acceptance criteria (AC-001 through AC-006 from prd.md):
  - [ ] AC-001: Test accuracy ≥80%
  - [ ] AC-002: All classes F1 ≥0.70
  - [ ] AC-003: Regime change recall ≥75%
  - [ ] AC-004: False positive rate ≤10%
  - [ ] AC-005: p99 latency <100ms
  - [ ] AC-006: Valid confidence scores
- [ ] If any AC fails: Iterate (retrain or adjust thresholds)

**Day 11-12: Backtest Integration**

- [ ] Integrate model with backtesting framework (`src/validation/wfa.py`)
- [ ] Run 90-day backtest comparing ML vs rule-based
- [ ] Metrics to compare:
  - Sharpe ratio
  - Max drawdown
  - Win rate
  - Number of regime changes (flickering)
- [ ] Target: ML ≥ rule-based Sharpe (no regression)

**Day 12-13: Confidence Calibration**

- [ ] Plot reliability diagrams (predicted prob vs actual accuracy)
- [ ] Apply temperature scaling if needed (calibrate softmax outputs)
- [ ] Validate calibrated confidence correlates with accuracy
- [ ] Document confidence threshold selection (0.25 default)

**Day 13-14: Edge Case Testing**

- [ ] Test extreme market conditions:
  - Flash crashes (high volatility spike)
  - Low liquidity periods (weekends, holidays)
  - Regime transitions (ensure smooth detection)
- [ ] Test failure modes:
  - Missing features (NaN handling)
  - Stale data (>24 hours old)
  - Out-of-distribution inputs
- [ ] Document expected behavior for each edge case

**Deliverables:**

- ✅ `reports/phase3_acceptance_criteria.md` (AC-001 to AC-006 validation)
- ✅ `reports/backtest_ml_vs_rule.md` (comparative analysis)
- ✅ `models/regime_lstm_v1.0.0_calibrated.pt` (temperature-scaled model)
- ✅ `reports/edge_case_testing.md`

**Milestone:** M3 - Model Validated & Ready for Integration

**Risk Mitigation:**

- If backtest shows regression: Analyze failure modes, consider hybrid approach (ML + rule voting)
- If calibration poor: Collect more unlabeled data, retrain with focal loss
- If edge cases fail: Add input validation, improve feature robustness

---

### Phase 4: Integration & Staging Deployment

**Duration:** Days 14-18 (4 days)

**Goal:** Integrate model with production systems, deploy to staging, monitor

**Day 14-15: API Implementation**

- [ ] Implement `MLRegimeDetector` wrapper (drop-in replacement for `RegimeDetector`)

  ```python
  class MLRegimeDetector:
      def __init__(self, model_path: str):
          self.model = torch.jit.load(model_path)  # TorchScript
          self.scaler = joblib.load('models/feature_scaler.pkl')
      
      def update(self, features: MarketFeatures) -> RegimeState:
          # Compute full feature vector, normalize, predict
          ...
  ```

- [ ] Unit tests:
  - Test predictor loads model correctly
  - Test output schema matches spec
  - Test fallback when model fails
- [ ] Integration test with `TradingEngine`

**Day 15-16: Deployment to Staging**

- [ ] Build Docker image with model artifact
- [ ] Deploy to staging environment
- [ ] Configure monitoring (Prometheus metrics):
  - `regime_prediction_latency_ms`
  - `regime_prediction_confidence`
  - `regime_fallback_count`
  - `regime_error_rate`
- [ ] Setup Grafana dashboard (12 panels from implementation.md)

**Day 16-17: Shadow Mode Testing**

- [ ] Run ML and rule-based detectors in parallel for 48 hours
- [ ] Log both predictions for comparison
- [ ] Monitor for:
  - Prediction disagreements (expected ~20-30%)
  - Latency differences
  - Error rates
- [ ] Verify no degradation in downstream strategies

**Day 17-18: Acceptance Testing (AC-007 to AC-012)**

- [ ] AC-007: 10k predictions smoke test (no errors)
- [ ] AC-008: Backtest P&L neutral or positive
- [ ] AC-009: Fallback triggers correctly
- [ ] AC-010: API schema valid
- [ ] AC-011: Model version in all predictions
- [ ] AC-012: Monitoring dashboard complete

**Deliverables:**

- ✅ `src/ml/regime_classifier.py` (production wrapper)
- ✅ Docker image: `regime-ml:1.0.0` (pushed to registry)
- ✅ Staging deployment: `staging.regime-ml.example.com`
- ✅ `reports/shadow_mode_analysis.md` (48hr comparison)
- ✅ Integration test suite (passed)

**Milestone:** M4 - Staging Deployment Complete

**Risk Mitigation:**

- If shadow mode shows high disagreement: Investigate specific failure modes, adjust thresholds
- If latency spike: Optimize inference (TorchScript, batch processing)
- If errors in integration: Add more graceful error handling

---

### Phase 5: Production Validation & Handover

**Duration:** Days 18-21 (3 days)

**Goal:** Final validation, documentation, production deployment, knowledge transfer

**Day 18-19: Production Deployment**

- [ ] Obtain approvals:
  - ML Tech Lead sign-off on model performance
  - Engineering Manager sign-off on system stability
- [ ] Update `model_changelog.md` with v1.0.0 entry
- [ ] Deploy to production:

  ```bash
  deploy.sh --version 1.0.0 --env prod --canary 10%
  ```

- [ ] Canary phase (10% traffic for 1 hour):
  - Monitor error rate, latency, confidence distribution
  - If no alerts: Increase to 100%
- [ ] Full rollout: Switch feature flag `ML_REGIME_ENABLED=true`

**Day 19-20: Production Monitoring**

- [ ] 24-hour burn-in period
- [ ] Monitor dashboards continuously
- [ ] Validate AC-013: No degradation in strategy performance
- [ ] Validate AC-014: No P0 incidents
- [ ] Prepare rollback plan (revert to v0.0.0 rule-based)

**Day 20-21: Documentation & Handover**

- [ ] Finalize all documentation:
  - Update README with ML model usage
  - Document model retraining procedure
  - Create troubleshooting runbook
- [ ] Knowledge transfer session:
  - Walkthrough with operations team (1 hour)
  - Demo model monitoring dashboards
  - Review rollback procedure
- [ ] Test AC-015: Different team member executes retraining procedure successfully

**Deliverables:**

- ✅ Production deployment: `prod.regime-ml.example.com`
- ✅ `docs/model_retraining_guide.md`
- ✅ `docs/troubleshooting_runbook.md`
- ✅ Knowledge transfer session (recorded)
- ✅ All acceptance criteria (AC-001 to AC-015) validated

**Milestone:** M5 - Production Launch ✅

**Success Criteria Met:**

- Model accuracy >80% on test set
- No production incidents in first 14 days
- Downstream strategy performance maintained or improved

---

## Resource Plan

### Roles & Responsibilities

| Role | FTE | Responsibilities | Key Deliverables |
|------|-----|------------------|------------------|
| **ML Engineer** | 1.0 | Model development, training, evaluation | Trained model, evaluation reports |
| **Data Engineer** | 1.0 | Data collection, feature engineering, pipelines | Feature datasets, data quality reports |
| **DevOps Engineer** | 0.5 | Infrastructure, deployment, monitoring | Staging/prod deployments, dashboards |
| **Product Manager** | 0.25 | Requirements, acceptance criteria, approvals | Sign-offs, prioritization |
| **Domain Expert** | 0.1 | Label validation, model review | Label quality report |

**Total:** 2.85 FTE over 21 days

### Estimated Hours

| Phase | ML Eng | Data Eng | DevOps | Total Hours |
|-------|--------|----------|--------|-------------|
| Phase 0 | 8h | 4h | 4h | 16h |
| Phase 1 | 8h | 32h | 0h | 40h |
| Phase 2 | 40h | 0h | 0h | 40h |
| Phase 3 | 32h | 0h | 0h | 32h |
| Phase 4 | 16h | 0h | 16h | 32h |
| Phase 5 | 8h | 0h | 16h | 24h |
| **Total** | **112h** | **36h** | **36h** | **184h** |

**Budget:** ~$20k (assuming $100/hr blended rate)

### Compute Resources

| Resource | Usage | Cost Estimate |
|----------|-------|---------------|
| GPU (training) | 12 hours | $6 (cloud) or $0 (local) |
| CPU (data processing) | 40 hours | $20 (cloud) or $0 (local) |
| Storage (data + models) | 100 GB | $2/month |
| MLflow server | 21 days | $50 |

**Total Compute Cost:** ~$78 (if using cloud resources)

---

## Timeline Alternative Options

### Option A: Full ML (Recommended) - 21 Days

**As detailed above.**

**Pros:**

- Highest quality, production-ready
- Complete validation and monitoring
- Long-term maintainability

**Cons:**

- Longest timeline
- Highest resource cost

**Acceptance Criteria:**

- All AC-001 through AC-015 must pass
- No production incidents in first 14 days

**Rollback Plan:**

- Instant revert to rule-based via feature flag
- <5 minute recovery SLA

---

### Option B: MVP ML - 7 Days

**Abbreviated Timeline:**

- Day 0-1: Infrastructure setup + data collection (BTC only)
- Day 2-3: Feature engineering + label bootstrap (no validation)
- Day 4-5: Train LSTM with default hyperparams (no tuning)
- Day 6: Evaluate + stage deployment (no shadow mode)
- Day 7: Production (skip canary)

**Scope Reductions:**

- Single asset (BTC-USD only)
- No hyperparameter tuning (use defaults)
- No manual label validation
- Minimal monitoring (basic metrics only)
- No confidence calibration

**Pros:**

- Fast time-to-market
- Lower resource cost (~$8k)

**Cons:**

- Lower quality (target accuracy 70-75%)
- Higher risk (less validation)
- Limited monitoring

**Acceptance Criteria (Relaxed):**

- AC-001: Test accuracy ≥70% (was 80%)
- AC-002: Skip (no per-class F1 requirement)
- AC-005: p99 latency <200ms (was 100ms)
- AC-008: Skip backtest requirement

**Rollback Plan:**

- Same as Option A (instant fallback)

**Recommendation:** Only if critical urgency; prefer Option A for production deployment

---

### Option C: Calibrate Rules - 2 Days

**Alternative to ML - Tune Rule-Based System:**

- Day 1: Analyze real data regime distributions (run `analyze_regimes.py`)
- Day 2: Adjust thresholds in `RegimeDetector`, validate on test set

**New Thresholds (Example):**

- Hurst Trend: 0.6 → 0.55 (less strict)
- ADX Trend: 25 → 22 (less strict)
- Vol High: 1.2 → 1.3 (less strict)

**Pros:**

- Fastest (2 days)
- Minimal risk (no architecture change)
- No GPU required

**Cons:**

- Doesn't solve fundamental issue (still rigid)
- Limited improvement (expect 50% → 60-65% accuracy)
- No learning from data

**Acceptance Criteria:**

- Accuracy improvement >10% vs current baseline
- No regression in backtest Sharpe

**Recommendation:** Only if ML resources unavailable; Option A strongly preferred

---

## Risk Mitigation Per Milestone

### M0: Infrastructure Ready

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| No GPU available | High | Low | Fallback: Use AWS g4dn.xlarge ($0.50/hr), budget $50 |
| PyTorch/CUDA issues | Medium | Medium | Pre-validate with test script, fallback to CPU training (slower) |

### M1: Data Pipeline Complete

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| Poor label quality (<85% agreement) | High | Medium | Allocate 2 extra days for manual labeling (500 samples/day) |
| Data collection failure (API limits) | Medium | Low | Use cached data from previous runs, or delay by 1 day |
| Feature computation too slow | Low | Medium | Parallelize across assets, use Dask for large datasets |

### M2: Baseline Model Trained

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| LSTM accuracy <75% | High | Medium | Extend tuning to 40 trials (20 GPU-hours), consider Transformer |
| Overfitting (train/val gap >10%) | Medium | Medium | Increase dropout (0.5), add L2 reg, reduce model capacity |
| Training instability (NaN loss) | Low | Low | Gradient clipping (max_norm=1.0), reduce learning rate |

### M3: Model Validated

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| Backtest regression | High | Medium | Analyze failure modes, consider hybrid (ML + rule ensemble) |
| Failed acceptance criteria | High | Low | Iterate: retrain with adjusted config, or relax criteria with PM approval |
| Poor calibration | Low | Medium | Temperature scaling, or defer calibration to Phase 2 |

### M4: Staging Deployment

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| High latency in production | Medium | Low | Profile inference, optimize (TorchScript JIT), batch processing |
| Integration bugs | Medium | Medium | Extensive unit/integration tests, shadow mode for 48hr minimum |
| Shadow mode shows degradation | Medium | Low | Investigate specific cases, adjust thresholds, or delay prod |

### M5: Production Launch

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| Production incident  | High | Low | Canary deployment (10% traffic), instant rollback capability |
| Model drift post-launch | Medium | Medium | Continuous monitoring, alert if accuracy drops >5%, retrain monthly |
| Knowledge transfer gaps | Low | Medium | Record session, written documentation, pair with ops team |

---

## Agent Operating Block

```yaml
agent_usage: |
  - Agents may execute tasks in each phase autonomously (data collection, training, evaluation)
  - Agents MUST checkmark tasks in this plan as completed
  - Agents MUST escalate if any milestone deliverable fails acceptance criteria
  - No automatic production deployment - human approval required

tooling_interfaces:
  - data_collection: "python collect_market_data.py"
  - training: "python src/ml/training/train.py --config configs/regime.yml"
  - evaluation: "python src/ml/training/evaluate.py --model models/regime_lstm_v1.0.0.pt"
  - deployment: "deploy.sh --version <version> --env <staging|prod>"

operational_constraints:
  - max_gpu_hours_phase2: 12
  - max_manual_labeling_samples: 1000 (Phase 1)
  - staging_burn_in_hours: 48
  - canary_duration_minutes: 60

execution_rules:
  - Agents must validate all Phase 0 prerequisites before proceeding to Phase 1
  - Agents must achieve all acceptance criteria for milestone before advancing
  - Agents must update plan.md with actual completion dates (append "Completed: YYYY-MM-DD")
  - Agents must escalate to humans if any phase exceeds estimated duration by >2 days
```
