# Cross-Reference Index: ML Regime Detection

---
version: 1.0.0
last_updated: 2025-11-23T22:00:06Z
document_type: crossref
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

## Glossary

### Core Terms

| Term | Definition | Primary Document | Section |
|------|------------|------------------|---------|
| **Regime** | Market state classification (QUIET_TREND, VOLATILE_TREND, QUIET_RANGE, NOISE) | prd.md | Problem Analysis |
| **Bootstrap Labels** | Labels generated from rule-based detector for initial ML training | spec.md | Data Strategy → Labeling Approach |
| **Confidence Score** | Softmax probability of predicted class (0.0-1.0) | spec.md | Overview |
| **Fallback** | Automatic reversion to rule-based detector when ML fails | constitution.md | Failure Modes |
| **Drift** | Statistical distribution shift in features or predictions over time | implementation.md | Monitoring → Drift Detection |
| **Sequence Window** | 50-bar sliding window used as model input | spec.md | Model Architecture |
| **Regime Transition** | Change from one regime to another | prd.md | KPIs → Regime Change Detection Recall |
| **Shadow Mode** | Running ML and rule-based in parallel for validation | plan.md | Phase 4 |
| **Canary Deployment** | Gradual rollout starting with 10% traffic | plan.md | Phase 5 |
| **TorchScript** | PyTorch JIT compilation for optimized inference | implementation.md | APIs → Inference Optimization |

### Technical Terms

| Term | Definition | Primary Document | Section |
|------|------------|------------------|---------|
| **LSTM** | Long Short-Term Memory neural network architecture | spec.md | Model Architecture |
| **Attention Mechanism** | Learns to focus on important timesteps in sequence | spec.md | Model Architecture |
| **Hyperparameter Tuning** | Bayesian optimization of model config (Optuna) | implementation.md | Hyperparameter Search |
| **Feature Engineering** | Computing 20 technical indicators from OHLCV data | spec.md | Data Strategy → Feature Set |
| **RobustScaler** | Feature normalization robust to outliers | spec.md | Data Strategy → Feature Set |
| **Class Weights** | Loss function weights to handle imbalanced classes | spec.md | Training Strategy → Class Imbalance |
| **Purged K-Fold** | Time-series cross-validation preventing data leakage | spec.md | Training Strategy → Cross-Validation |
| **Kolmogorov-Smirnov Test** | Statistical test for distribution drift detection | implementation.md | Drift Detection |

### Business Terms

| Term | Definition | Primary Document | Section |
|------|------------|------------------|---------|
| **Acceptance Criteria (AC-XXX)** | Testable requirements for model deployment | prd.md | Acceptance Criteria |
| **Milestone (M0-M5)** | Major checkpoints in 21-day timeline | plan.md | Phases & Milestones |
| **Sharpe Ratio** | Risk-adjusted return metric for backtest comparison | prd.md | KPIs |
| **F1 Score** | Harmonic mean of precision and recall | prd.md | KPIs |
| **Latency (p99)** | 99th percentile response time | prd.md | Non-Functional Requirements |

---

## KPI Reference Table

| KPI | Target | Baseline | Measurement Method | Document | Section |
|-----|--------|----------|-------------------|----------|---------|
| Classification Accuracy | ≥80% | ~50% | Test set evaluation | prd.md | KPIs & Success Criteria |
| Per-Class F1 Score | ≥0.70 | N/A | Macro-averaged on test set | prd.md | KPIs & Success Criteria |
| Regime Change Recall | ≥75% | N/A | Transitions detected within ±3 bars | prd.md | KPIs & Success Criteria |
| False Positive Rate | ≤10% | ~20% | Spurious transitions per 1k bars | prd.md | KPIs & Success Criteria |
| Prediction Confidence (Mean) | ≥0.75 | N/A | Average softmax probability | prd.md | KPIs & Success Criteria |
| Inference Latency (p99) | <100ms | N/A | Production telemetry | prd.md | Non-Functional Requirements |
| Throughput | >100 pred/sec | N/A | Load testing | prd.md | Non-Functional Requirements |
| Model Drift Alert Threshold | 5% accuracy drop | N/A | Rolling 7-day window | constitution.md | Decision Rules |

---

## Threshold Reference Table

| Threshold | Value | Adjustable | Owner | Change Requires Approval | Document | Section |
|-----------|-------|-----------|-------|-------------------------|----------|---------|
| Minimum Confidence | 0.25 | Yes | ML Tech Lead | Yes (Product Manager) | constitution.md | Decision Rules |
| Fallback Trigger (Error Rate) | 5% over 1hr | Yes | DevOps Lead | Yes (Eng Manager) | constitution.md | Decision Rules |
| Drift Alert Threshold | 5% accuracy drop / 7 days | Yes | ML Tech Lead | No (auto-alert) | constitution.md | Decision Rules |
| Max Inference Latency (p99) | 100ms | Yes | Eng Manager | Yes (Product Manager) | constitution.md | Decision Rules |
| Model Staleness Limit | 90 days | Yes | ML Tech Lead | Yes (Product Manager) | constitution.md | Decision Rules |
| Anti-Flicker Duration | 3 bars | Yes | ML Tech Lead | Yes | constitution.md | Regime Transition Smoothing |
| Max GPU Hours Per Run | 12 hours | Yes | DevOps Lead | Yes | constitution.md | Agent Operating Block |

---

## Component Dependencies

### Feature Components

```mermaid
graph TD
    A[MarketDataStream] -->|OHLCV| B[FeatureEngine]
    B -->|20 features| C[MLRegimeDetector]
    C -->|Regime Label| D[TradingEngine]
    C -->|Regime Event| E[MessageBus]
    D -->|Strategy Selection| F[StrategyModule]
    F -->|Trade Signals| G[RiskManagement]
    
    H[ModelRegistry] -->|Model Weights| C
    I[FeatureScaler] -->|Normalization| C
    
    J[MonitoringAgent] -->|Metrics| C
    J -->|Drift Detection| K[AlertManager]
    K -->|Fallback Trigger| L[RuleBasedDetector]
    L -->|Backup Regime| D
```

### Dependent System Components

| Upstream Component | Interface | Downstream Component | Data Flow |
|-------------------|-----------|---------------------|-----------|
| `MarketDataStream` | OHLCV bars (JSON) | `FeatureEngine` | Real-time feed |
| `FeatureEngine` | 20-feature vector | `MLRegimeDetector` | NumPy array |
| `MLRegimeDetector` | Regime label + confidence | `TradingEngine` | Python object |
| `MLRegimeDetector` | Regime change event | `MessageBus` (topic: `regime.events`) | JSON message |
| `TradingEngine` | Regime label | `StrategyModule` | Enum value |
| `ModelRegistry` (MLflow) | Model weights (.pt) | `MLRegimeDetector` | Binary artifact |
| `FeatureScaler` (.pkl) | Scaler object | `MLRegimeDetector` | Joblib pickle |
| `MonitoringAgent` | Metrics (Prometheus) | `AlertManager` | Time-series data |
| `RuleBasedDetector` | Fallback regime | `TradingEngine` | Enum value (backup) |

---

## File Link Index

### Documentation Files

- **Product Requirements**: [prd.md](./prd.md)
  - [Feature Purpose](./prd.md#feature-purpose)
  - [Problem Analysis](./prd.md#problem-analysis--rationale)
  - [Users & Roles](./prd.md#users--roles)
  - [Acceptance Criteria](./prd.md#acceptance-criteria)
  - [Key Questions](./prd.md#key-questions)

- **Technical Specification**: [spec.md](./spec.md)
  - [Overview](./spec.md#overview)
  - [Data Strategy](./spec.md#data-strategy)
  - [Model Architecture](./spec.md#model-architecture)
  - [APIs & Interfaces](./spec.md#apis--interfaces)
  - [Failure Modes](./spec.md#failure-modes--fallback-behavior)

- **Governance Rules**: [constitution.md](./constitution.md)
  - [Core Principles](./constitution.md#core-principles)
  - [Decision Rules](./constitution.md#decision-rules--thresholds)
  - [Agent Constraints](./constitution.md#agent-operating-constraints)
  - [Change Control](./constitution.md#change-control-for-models)
  - [Forbidden Behaviors](./constitution.md#forbidden-behaviors)

- **Execution Plan**: [plan.md](./plan.md)
  - [Roadmap Summary](./plan.md#roadmap-summary)
  - [Phase 0: Infrastructure](./plan.md#phase-0-kickoff--infrastructure-validation)
  - [Phase 1: Data](./plan.md#phase-1-data-engineering--label-bootstrap)
  - [Phase 2: Training](./plan.md#phase-2-model-prototyping--training)
  - [Phase 3: Evaluation](./plan.md#phase-3-evaluation-calibration--qa)
  - [Phase 4: Integration](./plan.md#phase-4-integration--staging-deployment)
  - [Phase 5: Production](./plan.md#phase-5-production-validation--handover)
  - [Timeline Options](./plan.md#timeline-alternative-options)

- **Implementation Guide**: [implementation.md](./implementation.md)
  - [Environment Setup](./implementation.md#environment-setup)
  - [Data Ingestion](./implementation.md#data-ingestion--preprocessing)
  - [Model Code](./implementation.md#model-code-structure)
  - [Hyperparameter Search](./implementation.md#hyperparameter-search-plan)
  - [Evaluation](./implementation.md#evaluation--testing)
  - [CI/CD](./implementation.md#cicd--deployment)
  - [Monitoring](./implementation.md#monitoring--telemetry)

- **Cross-Reference**: [crossref.md](./crossref.md) (this document)

### Code Files (Future)

- `src/ml/regime_dataset.py` - PyTorch Dataset
- `src/ml/regime_model.py` - LSTM architecture
- `src/ml/regime_classifier.py` - Inference wrapper
- `src/ml/training/train.py` - Training script
- `src/ml/training/evaluate.py` - Evaluation script
- `src/ml/feature_engine.py` - Feature computation
- `configs/regime.yml` - Model configuration
- `scripts/validate_gpu.py` - GPU validation
- `deploy.sh` - Deployment script

### Config Files

- `configs/regime.yml` - Model hyperparameters
- `prometheus/alerts.yml` - Alert rules
- `terraform/staging/main.tf` - Infrastructure
- `.github/workflows/ml-model-ci.yml` - CI/CD pipeline
- `Dockerfile.regime-ml` - Container image

---

## Acceptance Criteria Cross-Reference

### Phase 3: Model Evaluation

| AC ID | Description | Target | Document | Verification Method |
|-------|-------------|--------|----------|---------------------|
| AC-001 | Test set accuracy | ≥80% | prd.md | Run evaluate.py on test set |
| AC-002 | Per-class F1 score | ≥0.70 for all 4 classes | prd.md | Classification report |
| AC-003 | Regime change recall | ≥75% | prd.md | Transition detection analysis |
| AC-004 | False positive rate | ≤10% | prd.md | Count spurious transitions |
| AC-005 | p99 inference latency | <100ms | prd.md | Latency benchmark script |
| AC-006 | Valid confidence scores | Softmax prob ∈ [0.25, 1.0] | prd.md | Check prediction outputs |

### Phase 4: Integration

| AC ID | Description | Target | Document | Verification Method |
|-------|-------------|--------|----------|---------------------|
| AC-007 | Smoke test | 10k predictions no errors | prd.md | Run smoke_test.py |
| AC-008 | Backtest P&L | Neutral or positive vs baseline | prd.md | Compare Sharpe ratios |
| AC-009 | Fallback mechanism | Triggers when model unreachable | prd.md | Kill model service, verify fallback |
| AC-010 | API schema valid | Matches spec.md | prd.md | JSON schema validation |
| AC-011 | Model version in predictions | Every output has version | prd.md | Check prediction metadata |
| AC-012 | Monitoring dashboard | All 12 panels functional | prd.md | Open Grafana, verify panels |

### Phase 5: Production

| AC ID | Description | Target | Document | Verification Method |
|-------|-------------|--------|----------|---------------------|
| AC-013 | Shadow mode validation | No strategy degradation | prd.md | Compare 7-day metrics |
| AC-014 | No P0 incidents | 0 critical issues in 14 days | prd.md | Incident log review |
| AC-015 | Retraining reproducible | Different team member succeeds | prd.md | Handover test |

---

## Milestone Dependencies

```mermaid
gantt
    title ML Regime Detection Milestones
    dateFormat YYYY-MM-DD
    section Phase 0
    M0: Infrastructure Ready            :m0, 2024-01-01, 2d
    section Phase 1
    M1: Data Pipeline Complete          :m1, after m0, 4d
    section Phase 2
    M2: Baseline Model Trained           :m2, after m1, 5d
    section Phase 3
    M3: Model Validated                  :m3, after m2, 4d
    section Phase 4
    M4: Staging Deployment Complete      :m4, after m3, 4d
    section Phase 5
    M5: Production Launch                :m5, after m4, 3d
```

| Milestone | Depends On | Blocking | Deliverables | Est. Duration |
|-----------|-----------|----------|--------------|---------------|
| M0: Infrastructure Ready | - | M1 | GPU validation, env setup | 2 days |
| M1: Data Pipeline Complete | M0 | M2 | Train/val/test splits, scaler | 4 days |
| M2: Baseline Model Trained | M1 | M3 | Trained model, eval report | 5 days |
| M3: Model Validated | M2 | M4 | Acceptance criteria passed | 4 days |
| M4: Staging Deployment | M3 | M5 | Staging endpoint, monitoring | 4 days |
| M5: Production Launch | M4 | - | Prod deployment, handover | 3 days |

---

## Decision Tree

### Should we proceed with ML implementation?

```
START: Need better regime detection?
  │
  ├─NO──> Keep rule-based
  │
  └─YES──> GPU available?
           │
           ├─NO──> Use cloud GPU? ($50 budget)
           │       │
           │       ├─NO──> Option C: Calibrate Rules (2 days)
           │       │
           │       └─YES──> Continue
           │
           └─YES──> Timeline constraint?
                    │
                    ├─<1 week──> Option B: MVP ML (7 days, 70% accuracy target)
                    │
                    ├─2-3 weeks──> Option A: Full ML (21 days, 80% accuracy) ✅ RECOMMENDED
                    │
                    └─None──> Option A: Full ML
```

### Model Deployment Decision

```
Model trained & evaluated
  │
  ├─AC-001 to AC-006 ALL PASS?
  │  │
  │  ├─NO──> Iterate: Retune hyperparameters OR Relax criteria (with PM approval)
  │  │
  │  └─YES──> Deploy to Staging
  │           │
  │           └─Shadow mode 7 days
  │             │
  │             ├─Degradation detected?
  │             │  │
  │             │  ├─YES──> Investigate failure modes, consider hybrid approach
  │             │  │
  │             │  └─NO──> AC-007 to AC-012 ALL PASS?
  │             │         │
  │             │         ├─NO──> Fix issues, re-test
  │             │         │
  │             │         └─YES──> Deploy to Production (with approvals)
  │             │                  │
  │             │                  └─Canary 10% → Monitor → 100%
  │
  └─END: Production model deployed ✅
```

---

## Change Log Template

**Format for updating any of the 6 documents:**

```markdown
## Change Log Entry Template

### [Version] - YYYY-MM-DD

**Changed By:** name@example.com

**Documents Modified:**
- [ ] prd.md
- [ ] spec.md
- [ ] constitution.md
- [ ] plan.md
- [ ] implementation.md
- [ ] crossref.md (always update this)

**Change Type:** [MAJOR|MINOR|PATCH]
- MAJOR: Breaking changes to interfaces, architecture
- MINOR: New features, non-breaking additions
- PATCH: Bug fixes, clarifications

**Summary:**
Brief description of changes

**Rationale:**
Why this change was needed

**Impact Analysis:**
- Affected components: [list]
- Requires re-training: [YES/NO]
- Requires re-deployment: [YES/NO]
- Breaking change: [YES/NO]

**Validation:**
How this change was tested

**Approvers:**
- [ ] ML Tech Lead
- [ ] Engineering Manager
- [ ] Product Manager (if user-facing change)

**Cross-Reference Updates:**
- Updated glossary terms: [list]
- Updated component dependencies: [YES/NO]
- Updated thresholds: [YES/NO]
```

---

## Quick Reference

### Key Commands

```bash
# Environment Setup
conda env create -f environment.yml
python scripts/validate_gpu.py

# Data Collection
python collect_market_data.py --output-dir data

# Training
python src/ml/training/train.py --config configs/regime.yml

# Evaluation
python src/ml/training/evaluate.py \
  --model models/regime_lstm_v1.0.0.pt \
  --test-data data/splits/test.h5

# Deployment
./deploy.sh 1.0.0 staging  # Deploy to staging
./deploy.sh 1.0.0 prod     # Deploy to production
```

### Key File Paths

```
Project Root/
├── specs/002-ml-regime-detection/  # This documentation suite
├── src/ml/                          # ML code
├── configs/regime.yml               # Model config
├── data/                            # Training data
├── models/                          # Model artifacts
├── reports/                         # Evaluation reports
└── monitoring/                      # Grafana/Prometheus configs
```

### Contact Points

| Role | Responsibility | Contact |
|------|---------------|---------|
| ML Tech Lead | Model architecture, training | <ml-lead@example.com> |
| Data Engineer | Data pipelines, feature eng | <data-eng@example.com> |
| DevOps Lead | Infrastructure, deployment | <devops@example.com> |
| Product Manager | Requirements, acceptance | <pm@example.com> |

---

## Agent Operating Block

```yaml
agent_usage: |
  - Agents MUST update crossref.md when any term, threshold, or component changes
  - Agents MUST maintain glossary consistency across all documents
  - Agents MUST update dependency graph if new components added
  - Agents MUST increment document version when changes made

tooling_interfaces:
  - link_validator: "python scripts/validate_docs_links.py"
  - glossary_check: "python scripts/check_glossary_consistency.py"
  - dependency_graph: "mermaid-cli -i crossref.md -o docs/dependency_graph.png"

operational_constraints:
  - all_links_must_be_valid: true
  - glossary_terms_must_be_canonical: true
  - no_orphaned_references: true

execution_rules:
  - Agents must validate all document links on update (run link_validator)
  - Agents must ensure glossary terms match across all 6 files
  - Agents must update "last_updated" timestamp in YAML frontmatter
  - Agents must maintain alphabetical ordering in glossary
  - Agents must add new acceptance criteria to AC cross-reference table
```
