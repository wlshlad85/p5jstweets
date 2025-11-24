# Feature Governance: ML Regime Detection

---
version: 1.0.0
last_updated: 2025-11-23T21:56:00Z
document_type: constitution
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

## Core Principles

### Safety

1. **No Silent Failures**: Model must log all prediction errors; never return stale or cached predictions without explicit flag
2. **Graceful Degradation**: System must continue operating via rule-based fallback when ML service fails
3. **Human Override**: Operators can disable ML predictions and force fallback at any time via feature flag
4. **Rollback Capability**: Any model deployment must support instant rollback to previous version (<5 minutes)

### Stability

1. **Confidence Thresholds**: Predictions with confidence <0.25 are rejected (return NOISE regime as safe default)
2. **Rate Limiting**: Model inference capped at 1000 predictions/minute to prevent resource exhaustion
3. **Circuit Breaker**: After 10 consecutive inference errors, automatically trip to fallback mode for 5 minutes
4. **Version Pinning**: Production always uses explicit model version (no "latest" tag)

### Transparency

1. **Prediction Logging**: Every prediction logged with model_version, confidence, features_hash for auditability
2. **Drift Monitoring**: Model performance continuously tracked; alerts trigger at >5% accuracy drop
3. **Explainability**: Attention weights logged for manual review of regime transitions
4. **Change Documentation**: All model updates require entry in model_changelog.md with rationale

## Decision Rules & Thresholds

### ML Output to Regime Label Conversion

**Primary Rule: Argmax with Confidence Gate**

```python
def convert_output_to_regime(probabilities: np.ndarray) -> Tuple[RegimeState, float]:
    """
    probabilities: [4] array for [QUIET_TREND, VOLATILE_TREND, QUIET_RANGE, NOISE]
    Returns: (regime, confidence)
    """
    confidence = probabilities.max()
    regime_idx = probabilities.argmax()
    
    # Confidence gate
    if confidence < CONFIDENCE_THRESHOLD:
        return (RegimeState.NOISE, confidence)  # Safe default
    
    return (REGIME_MAP[regime_idx], confidence)

CONFIDENCE_THRESHOLD = 0.25  # Adjustable via config
```

### Thresholds (Governance-Controlled)

| Threshold | Value | Owner | Change Approval Required |
|-----------|-------|-------|--------------------------|
| **Minimum Confidence** | 0.25 | ML Tech Lead | Yes (Product Manager) |
| **Fallback Trigger (Error Rate)** | 5% over 1-hour | DevOps Lead | Yes (Engineering Manager) |
| **Drift Alert Threshold** | 5% accuracy drop over 7 days | ML Tech Lead | No (auto-alert) |
| **Max Inference Latency (p99)** | 100ms | Engineering Manager | Yes (Product Manager) |
| **Model Staleness Limit** | 90 days since last training | ML Tech Lead | Yes (Product Manager) |

**Threshold Adjustment Process:**

1. Propose change in PR with justification + A/B test results
2. Review by threshold owner + Product Manager
3. Deploy to staging for 7 days
4. Validate no regression in downstream KPIs
5. Promote to production with rollback plan

### Regime Transition Smoothing

**Anti-Flicker Rule:**

```python
class RegimeTransitionSmoother:
    def __init__(self, min_duration_bars: int = 3):
        self.min_duration_bars = min_duration_bars
        self.current_regime = RegimeState.NOISE
        self.bars_in_regime = 0
    
    def smooth(self, predicted_regime: RegimeState) -> RegimeState:
        """Prevent rapid regime flickering"""
        if predicted_regime == self.current_regime:
            self.bars_in_regime += 1
            return self.current_regime
        else:
            # Only transition if held for min_duration_bars
            if self.bars_in_regime >= self.min_duration_bars:
                self.current_regime = predicted_regime
                self.bars_in_regime = 1
                return predicted_regime
            else:
                # Suppress transition, maintain current
                return self.current_regime
```

**Rationale:** Reduces false positives (spurious regime changes) at cost of slight detection lag

## Agent Operating Constraints

### Permitted Agent Behaviors

Agents (automated systems, scripts, CI/CD) **MAY**:

1. ✅ Retrain models on schedule (weekly/monthly) using approved configs
2. ✅ Generate and log predictions in staging environment
3. ✅ Update monitoring dashboards with latest metrics
4. ✅ Create pull requests for model updates (but not merge to main)
5. ✅ Run hyperparameter sweeps within compute budget (12 GPU-hours)
6. ✅ Archive old model artifacts (>180 days) to cold storage

### Forbidden Agent Behaviors

Agents **MUST NOT**:

1. ❌ Deploy models to production without human approval (staging OK)
2. ❌ Modify confidence thresholds or decision rules autonomously
3. ❌ Delete model artifacts (archive only)
4. ❌ Disable fallback mechanisms
5. ❌ Bypass monitoring/logging (all predictions must be logged)
6. ❌ Train models exceeding 12 GPU-hour budget without explicit approval
7. ❌ Make predictions on data >24 hours old (staleness check)

### Human-in-the-Loop Requirements

**Mandatory Human Approval For:**

- Model deployment to production (requires: ML Tech Lead + Engineering Manager)
- Threshold adjustments (requires: threshold owner + Product Manager)
- Architecture changes (requires: ML Tech Lead + Principal Engineer)
- Data schema changes (requires: Data Engineer + ML Tech Lead)

**Approval Process:**

1. Agent creates PR with evaluation report attached
2. Automated checks run (unit tests, integration tests, performance benchmarks)
3. Human reviewers examine:
   - Test set metrics (must meet acceptance criteria)
   - Confusion matrix (check for class-specific regressions)
   - Backtest results (no negative P&L impact)
   - Resource usage (within budget)
4. Approval via PR merge + manual deployment trigger

## Change Control for Models

### Model Versioning (Semantic Versioning)

**Format:** `MAJOR.MINOR.PATCH`

- **MAJOR:** Architecture change (e.g., LSTM → Transformer)
- **MINOR:** Retraining with new data or hyperparameters
- **PATCH:** Bug fixes, optimization (no retraining)

**Examples:**

- `1.0.0` → Initial production model
- `1.1.0` → Retrained on additional 3 months data
- `1.1.1` → Fixed inference bug (TorchScript compilation issue)
- `2.0.0` → New architecture (added attention mechanism)

### Deployment Workflow

```
┌─────────────────────────────────────────────────────────┐
│ 1. Train Model (Agent or Human)                         │
│    - Output: model_v1.2.0.pt, eval_report.json          │
└──────────────────┬──────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────┐
│ 2. Register in MLflow                                   │
│    - Tag: staging, version: 1.2.0                       │
│    - Attach: eval_report, training config, data hash    │
└──────────────────┬──────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────┐
│ 3. Deploy to Staging (Automated)                        │
│    - Shadow mode: Run ML + rule-based in parallel       │
│    - Duration: 7 days minimum                           │
└──────────────────┬──────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────┐
│ 4. Validation (Automated + Human)                       │
│    - Automated: Check metrics vs acceptance criteria   │
│    - Human: Review attention weights, edge cases        │
│    - Decision: APPROVE / REJECT / REQUEST_CHANGES       │
└──────────────────┬──────────────────────────────────────┘
                   │
                   ▼ (if APPROVED)
┌─────────────────────────────────────────────────────────┐
│ 5. Production Deployment (Manual Trigger)               │
│    - Human runs: `deploy.sh --version 1.2.0 --env prod` │
│    - Canary: 10% traffic for 1 hour                     │
│    - Full rollout: 100% traffic if no alerts            │
└──────────────────┬──────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────┐
│ 6. Monitoring (Automated)                               │
│    - Alert if: latency spike, error rate >1%, drift     │
│    - Auto-rollback if: error rate >5% in 10 minutes     │
└─────────────────────────────────────────────────────────┘
```

### Rollback Procedure

**Trigger Conditions (Automatic):**

- Error rate >5% over 10-minute window
- p99 latency >500ms for 5 minutes
- Manual trigger by on-call engineer

**Rollback Steps:**

1. Switch feature flag: `ML_REGIME_ENABLED=false` (instant fallback to rule-based)
2. Revert model version in config: `MODEL_VERSION=1.1.0` (previous stable)
3. Restart inference service
4. Validate metrics recovered
5. Post-mortem: Why did new model fail?

**Rollback SLA:** <5 minutes from trigger to full recovery

## Audit & Logging Requirements

### Required Logs

**Per-Prediction Log (INFO level):**

```json
{
  "timestamp": "2023-11-15T18:30:00Z",
  "event": "regime_prediction",
  "symbol": "BTC-USD",
  "model_version": "1.2.0",
  "regime": "VOLATILE_TREND",
  "confidence": 0.87,
  "probabilities": [0.05, 0.87, 0.03, 0.05],
  "inference_time_ms": 42,
  "features_hash": "sha256:abc123...",
  "source": "ml_model"
}
```

**Per-Error Log (ERROR level):**

```json
{
  "timestamp": "2023-11-15T18:30:05Z",
  "event": "prediction_error",
  "symbol": "BTC-USD",
  "model_version": "1.2.0",
  "error_type": "InferenceTimeout",
  "error_message": "Model inference exceeded 200ms timeout",
  "fallback_used": true,
  "fallback_regime": "NOISE"
}
```

**Regime Transition Log (INFO level):**

```json
{
  "timestamp": "2023-11-15T18:30:00Z",
  "event": "regime_change",
  "symbol": "BTC-USD",
  "old_regime": "QUIET_TREND",
  "new_regime": "VOLATILE_TREND",
  "confidence": 0.87,
  "bars_in_previous": 24,
  "model_version": "1.2.0"
}
```

### Log Retention

- **INFO logs:** 90 days (supports backtests)
- **ERROR logs:** 1 year (incident analysis)
- **Aggregated metrics:** 3 years (trend analysis)

### Audit Trail

All model deployments recorded in `model_changelog.md`:

```markdown
## v1.2.0 - 2023-11-15
**Type:** Minor (retraining)
**Deployed By:** alice@example.com
**Approval:** bob@example.com (ML Tech Lead), carol@example.com (Eng Manager)
**Changes:**
- Retrained on additional 3 months data (Q3 2023)
- Hyperparameter: dropout 0.3 → 0.4
**Metrics:**
- Test Accuracy: 81.2% (was 79.5%)
- F1 (macro): 0.795 (was 0.772)
- Latency (p99): 48ms (was 52ms)
**Backtest:** +2.3% Sharpe ratio improvement
**Rollback Plan:** Revert to v1.1.0 via `deploy.sh --version 1.1.0`
```

## Forbidden Behaviors

The following actions are **PROHIBITED** without explicit executive approval:

1. **Auto-Trading Based on ML Predictions Alone**
   - ML regime must be confirmed by risk checks before trade execution
   - Rationale: Model drift could lead to erroneous trades

2. **Ignoring Confidence Scores**
   - Low-confidence predictions (<0.25) must be flagged or rejected
   - Rationale: Overconfidence in uncertain predictions increases risk

3. **Production Deployment Without Staging Validation**
   - All models must spend ≥7 days in staging
   - Rationale: Catch issues before production impact

4. **Deleting Training Data**
   - Historical data required for retraining and debugging
   - Retention: 3 years minimum (per data policy)

5. **Bypassing Fallback Mechanisms**
   - Rule-based detector must always be available as backup
   - Rationale: System stability > ML accuracy

6. **Modifying Logged Predictions**
   - Logs are immutable audit trail
   - Rationale: Compliance and debugging require accurate history

7. **Training on Unlabeled Data Without Review**
   - Bootstrapped labels must be validated (1k sample minimum)
   - Rationale: Garbage in, garbage out

## Escalation Path

**Issue Severity Levels:**

| Level | Description | Response Time | Escalation |
|-------|-------------|---------------|------------|
| **P0** | Production outage (>5% error rate) | <15 min | On-call Eng → Eng Manager |
| **P1** | Degraded performance (latency >200ms) | <1 hour | On-call Eng |
| **P2** | Model drift detected (accuracy -5%) | <1 day | ML Tech Lead |
| **P3** | Minor issues (low-confidence spike) | <1 week | ML Team |

**Escalation Procedure:**

1. Automated alert fires (PagerDuty/Opsgenie)
2. On-call engineer investigates
3. If not resolved in response time → escalate to manager
4. Post-incident: Write post-mortem, update runbook

---

## Agent Operating Block

```yaml
agent_usage: |
  - Agents MUST respect forbidden behaviors list
  - Agents MUST NOT deploy to production without human approval
  - Agents MUST log all actions (training, inference, errors)
  - Agents MUST validate confidence thresholds before making decisions

tooling_interfaces:
  - deployment: "deploy.sh --version <version> --env <staging|prod>"
  - rollback: "deploy.sh --version <prev_version> --env prod --force"
  - monitoring: "grafana dashboards + prometheus alerts"
  - audit_log: "model_changelog.md (append only)"

operational_constraints:
  - max_gpu_hours_per_run: 12
  - max_concurrent_train_jobs: 2
  - staging_duration_days: 7
  - production_approval_required: true

execution_rules:
  - Agents must check MODEL_STALENESS_DAYS before inference (reject if >90 days)
  - Agents must increment version on retrain (format: MAJOR.MINOR.PATCH)
  - Agents must attach evaluation report (metrics + confusion matrix) to all model artifacts
  - Agents must update crossref.md when adding new thresholds or decision rules
```
