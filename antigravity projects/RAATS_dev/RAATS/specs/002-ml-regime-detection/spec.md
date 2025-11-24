# Technical Specification: ML Regime Detection

---
version: 1.0.0
last_updated: 2025-11-23T21:53:20Z
document_type: spec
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

## Overview

The ML Regime Detection feature replaces rule-based market regime classification with a supervised learning model. The system accepts OHLCV market data as input, computes technical features, and outputs regime classifications with confidence scores.

**High-Level Flow:**

```
Market Data Stream → Feature Engineering → ML Model (LSTM) → Regime Classification → Message Bus
                                              ↓
                                        Model Registry
                                              ↓
                                        Monitoring & Alerts
```

**Inputs:**

- OHLCV bars (symbol, timestamp, open, high, low, close, volume)
- Historical context: 50-bar sequence

**Outputs:**

- Regime label: {QUIET_TREND, VOLATILE_TREND, QUIET_RANGE, NOISE}
- Confidence score: float ∈ [0.0, 1.0]
- Model version: semantic version string

## Data Strategy

### Sources, Frequency, Retention

**Primary Data Sources:**

| Source | Symbols | Timeframe | History Required | Update Frequency |
|--------|---------|-----------|------------------|------------------|
| yfinance API | BTC-USD, ETH-USD, SPY | 1-hour bars | 3 years (2021-2024) | Daily batch |
| Live Market Feed | Same | 1-hour bars | Rolling 7 days | Real-time |

**Data Retention:**

- **Raw OHLCV**: 3 years rolling (Parquet format, ~500MB per asset)
- **Computed Features**: 1 year rolling (HDF5 format, ~200MB per asset)
- **Model Predictions**: 90 days rolling (TimescaleDB, ~50MB)
- **Model Artifacts**: All versions indefinitely (S3/MLflow, ~100MB per model)

### Labeling Approach

**Phase 1: Bootstrap Labels (Initial Training)**

Use existing rule-based `RegimeDetector` to generate labels for historical data:

```python
# Pseudo-code for label generation
for bar in historical_data:
    features = compute_features(bar)  # Hurst, ADX, Vol Ratio
    label = rule_based_detector.update(features)
    training_samples.append((bar, label))
```

**Label Quality Validation:**

1. Generate 50k labels from 3 assets × 3 years
2. Randomly sample 1,000 bars for

 human review
3. Target: >85% agreement between human and rule-based labels
4. If <85% agreement, refine rules or increase manual labeling

**Phase 2: Human-in-the-Loop (Post-MVP)**

- Active learning: model flags low-confidence predictions for human review
- Quarterly review cycles: domain expert labels 500 borderline cases
- Label versioning: track label provenance (rule-based v1, human-reviewed v2, etc.)

**Weak Supervision (Future Consideration)**

- Use external signals as weak labels:
  - Volatility Index (VIX) spikes → VOLATILE_TREND
  - Low ADX + sideways price action → QUIET_RANGE
- Snorkel framework for label aggregation

### Feature Set

**Technical Indicators (20 features total):**

| Category | Features | Calculation Window |
|----------|----------|-------------------|
| **Trend** | Hurst Exponent, ADX(14), EMA Slope (12/26), MACD Histogram | 300 bars, 14 bars, 26 bars, 26 bars |
| **Volatility** | ATR(14), ATR(100), Vol Ratio (ATR14/ATR100), Bollinger Band Width | 14 bars, 100 bars, rolling, 20 bars |
| **Momentum** | ROC (1h, 4h, 24h), RSI(14), Stochastic K/D | 1/4/24 bars, 14 bars, 14 bars |
| **Volume** | Volume MA Ratio (current/30-day avg), OBV slope | 30 bars, 14 bars |
| **Price Action** | High-Low Range %, Close position in range | Current bar | Current bar |

**Feature Engineering Code Structure:**

```python
class FeatureEngine:
    def compute_features(self, df: pd.DataFrame) -> np.ndarray:
        """
        Input: df with columns [open, high, low, close, volume]
        Output: (n_samples, 20) feature array
        """
        features = []
        features.append(self._hurst(df['close'], window=300))
        features.append(self._adx(df, period=14))
        # ... (18 more features)
        return np.column_stack(features)
```

**Feature Normalization:**

- **Method:** RobustScaler (median centering, IQR scaling) - robust to outliers
- **Fit:** On training set only
- **Persist:** Save scaler with model artifact (`feature_scaler.pkl`)

### Train/Validation/Test Splits

**Time-Aware Stratification (Critical for Time-Series):**

```
Total Data: 2021-01-01 to 2024-01-01 (3 years, ~26,280 hourly bars per asset)

Training Set:   2021-01-01 to 2022-09-30 (70% = ~18,400 bars)
Validation Set: 2022-10-01 to 2023-04-30 (15% = ~5,200 bars)
Test Set:       2023-05-01 to 2024-01-01 (15% = ~5,900 bars)
```

**Multi-Asset Handling:**

- Concatenate data from BTC, ETH, SPY after splitting each asset chronologically
- Result: ~55k training samples, ~15k validation, ~18k test

**Cross-Validation:**

- **NOT** using k-fold (violates temporal causality)
- **Instead:** Purged time-series cross-validation (5 folds, respecting time order)

## Model Architecture

### Chosen Architecture: LSTM with Attention

**Rationale:**

- Markets exhibit temporal dependencies (trends persist, regimes have duration)
- LSTMs capture long-term dependencies better than feedforward networks
- Attention mechanism identifies critical moments (regime transitions)

**Architecture Specification:**

```
Input Shape: [batch_size, sequence_length=50, n_features=20]

┌──────────────────────────────────────────────┐
│ Input Layer: (batch, 50, 20)                 │
└───────────────┬──────────────────────────────┘
                │
                ▼
┌──────────────────────────────────────────────┐
│ Bidirectional LSTM Layer 1                   │
│ - Hidden units: 128 (64 forward + 64 back)   │
│ - Return sequences: True                     │
│ - Dropout: 0.3                               │
└───────────────┬──────────────────────────────┘
                │
                ▼
┌──────────────────────────────────────────────┐
│ Bidirectional LSTM Layer 2                   │
│ - Hidden units: 64 (32 forward + 32 back)    │
│ - Return sequences: True                     │
│ - Dropout: 0.3                               │
└───────────────┬──────────────────────────────┘
                │
                ▼
┌──────────────────────────────────────────────┐
│ Attention Layer (Bahdanau-style)             │
│ - Learns weights over sequence dimension     │
│ - Output: (batch, 64) weighted context       │
└───────────────┬──────────────────────────────┘
                │
                ▼
┌──────────────────────────────────────────────┐
│ Dense Layer 1                                │
│ - Units: 128                                 │
│ - Activation: ReLU                           │
│ - Dropout: 0.4                               │
└───────────────┬──────────────────────────────┘
                │
                ▼
┌──────────────────────────────────────────────┐
│ Output Layer                                 │
│ - Units: 4 (num_classes)                     │
│ - Activation: Softmax                        │
└───────────────┬──────────────────────────────┘
                │
                ▼
       Output: (batch, 4) probabilities
```

**Total Parameters:** ~520,000 trainable

**Hyperparameters to Tune:**

| Parameter | Search Space | Default |
|-----------|--------------|---------|
| LSTM hidden units (layer 1) | [64, 128, 256] | 128 |
| LSTM hidden units (layer 2) | [32, 64, 128] | 64 |
| Dropout rate | [0.2, 0.3, 0.4, 0.5] | 0.3 |
| Learning rate | [1e-4, 5e-4, 1e-3] | 5e-4 |
| Sequence length | [30, 50, 100] | 50 |

### Alternative Architectures Considered

**1. Convolutional Neural Network (CNN-1D)**

- **Pros:** Fast inference, good at local pattern detection
- **Cons:** Less effective for long-term dependencies, no explicit attention
- **Verdict:** Use as baseline comparison

**2. Transformer**

- **Pros:** State-of-the-art for sequences, multi-head attention
- **Cons:** Requires more data (>100k samples), higher compute cost
- **Verdict:** Consider if LSTM insufficient

**3. Gradient Boosted Trees (XGBoost/LightGBM)**

- **Pros:** Strong tabular performance, interpretable, fast training
- **Cons:** No temporal modeling (requires manual feature engineering of lags)
- **Verdict:** Use as baseline (train on flattened sequence features)

**Baseline Model for Comparison:**

- LightGBM on engineered features (all 20 features + 5-bar lags = 120 features)
- Target accuracy to beat: >75% on test set

## Training Strategy & Evaluation

### Loss Function

**Primary:** Weighted CrossEntropyLoss

```python
# Class weights computed from training set label distribution
# Example weights (adjust based on actual distribution):
class_weights = {
    'QUIET_TREND': 1.2,      # Slightly underrepresented
    'VOLATILE_TREND': 1.5,   # Most underrepresented
    'QUIET_RANGE': 1.1,
    'NOISE': 0.8             # Overrepresented (default state)
}

loss_fn = nn.CrossEntropyLoss(weight=torch.tensor([1.2, 1.5, 1.1, 0.8]))
```

**Rationale:** Regimes are imbalanced (NOISE is default/fallback state)

### Class Imbalance Handling

1. **Weighted Loss** (as above)
2. **Oversampling Minority Classes:** SMOTE for time-series (with temporal constraints)
3. **Focal Loss** (if initial training shows severe imbalance issues)

### Optimizer & Schedule

```python
optimizer = torch.optim.AdamW(
    model.parameters(),
    lr=5e-4,
    weight_decay=1e-4,
    betas=(0.9, 0.999)
)

scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
    optimizer,
    mode='min',
    factor=0.5,
    patience=5,
    verbose=True
)
```

### Training Procedure

**Hyperparameters:**

- Batch size: 64
- Max epochs: 50
- Early stopping: patience=10 (validation loss)
- Gradient clipping: max_norm=1.0

**Pseudocode:**

```python
for epoch in range(max_epochs):
    model.train()
    for batch in train_loader:
        optimizer.zero_grad()
        outputs = model(batch['features'])
        loss = loss_fn(outputs, batch['labels'])
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        optimizer.step()
    
    # Validation
    model.eval()
    val_loss, val_acc = evaluate(model, val_loader)
    scheduler.step(val_loss)
    
    if early_stopping.should_stop(val_loss):
        break
```

### Metrics

**Classification Metrics:**

- **Accuracy:** Overall correct predictions / total
- **Macro F1:** Average F1 across 4 classes (equal weight per class)
- **Per-Class Precision/Recall/F1**
- **Confusion Matrix**

**Time-Series Specific Metrics:**

- **Regime Change Detection Recall:** % of actual transitions detected within ±3 bars
- **False Positive Rate (Transitions):** Spurious regime changes per 1000 bars
- **Mean Detection Lag:** Average bars between actual and detected transition

**Business Metrics:**

- **Backtest Sharpe Ratio:** Using ML regimes vs rule-based
- **Drawdown Reduction:** % improvement in max drawdown

**Example Evaluation Report:**

``` python
Classification Report (Test Set):
              precision    recall  f1-score   support

 QUIET_TREND       0.82      0.78      0.80      1245
VOLATILE_TREND     0.76      0.81      0.78       876
 QUIET_RANGE       0.73      0.69      0.71      1102
       NOISE       0.88      0.91      0.89      1157

    accuracy                           0.81      4380
   macro avg       0.80      0.80      0.80      4380

Regime Transition Metrics:
- Detection Recall: 77.7% (223/287 transitions)
- False Positive Rate: 10.8%
- Mean Lag: 1.4 bars
```

### Cross-Validation (Time-Series Aware)

**Purged K-Fold (5 folds):**

```
Fold 1: Train on months 1-12,  Validate on month 13-15 (purge month 13)
Fold 2: Train on months 1-18, Validate on month 19-21 (purge month 19)
...
```

**Purge Period:** 1 month (prevents leakage from overlapping sequences)

## Performance Targets

### Latency

| Operation | Target (p99) | Measurement |
|-----------|--------------|-------------|
| Single prediction (GPU) | <50ms | Production telemetry |
| Single prediction (CPU) | <500ms | Fallback mode |
| Batch 100 samples (GPU) | <500ms | Backtesting |

**Inference Optimization:**

- TorchScript JIT compilation (`torch.jit.script`)
- ONNX conversion for CPU deployment
- Batch inference where possible

### Throughput

- **Minimum:** 100 predictions/second on GPU
- **Target:** 500 predictions/second (supports 50 assets)

### Resource Requirements

**Training:**

- GPU: NVIDIA RTX 3070 or better (8GB VRAM minimum)
- RAM: 16GB
- Storage: 50GB (data + artifacts)
- Time: 30-60 minutes for full training run

**Inference:**

- GPU: 100MB VRAM, <1% utilization
- CPU (fallback): 2 cores, 1GB RAM
- Storage: 100MB (model artifact)

## APIs & Interfaces

### Input Schema

**Real-Time Prediction Request:**

```json
{
  "request_id": "req_20231115_183045_001",
  "symbol": "BTC-USD",
  "timestamp": "2023-11-15T18:30:00Z",
  "bars": [
    {
      "timestamp": "2023-11-15T17:30:00Z",
      "open": 36500.00,
      "high": 36750.00,
      "low": 36450.00,
      "close": 36700.00,
      "volume": 1250.75
    },
    // ... 49 more bars (50 total for sequence)
  ]
}
```

**Batch Prediction Request:**

```json
{
  "request_id": "batch_20231115_001",
  "symbols": ["BTC-USD", "ETH-USD", "SPY"],
  "start_time": "2023-01-01T00:00:00Z",
  "end_time": "2023-12-31T23:59:59Z",
  "output_format": "parquet"  // or "json"
}
```

### Output Schema

**Prediction Response:**

```json
{
  "request_id": "req_20231115_183045_001",
  "symbol": "BTC-USD",
  "timestamp": "2023-11-15T18:30:00Z",
  "prediction": {
    "regime": "VOLATILE_TREND",
    "confidence": 0.87,
    "probabilities": {
      "QUIET_TREND": 0.05,
      "VOLATILE_TREND": 0.87,
      "QUIET_RANGE": 0.03,
      "NOISE": 0.05
    }
  },
  "metadata": {
    "model_version": "1.2.0",
    "inference_time_ms": 42,
    "features_hash": "sha256:abc123..."
  }
}
```

### Message Bus Integration

**Topic:** `regime.events`

**Event Schema:**

```json
{
  "event_type": "regime_change",
  "event_id": "evt_20231115_183045_001",
  "symbol": "BTC-USD",
  "timestamp": "2023-11-15T18:30:00Z",
  "old_regime": "QUIET_TREND",
  "new_regime": "VOLATILE_TREND",
  "confidence": 0.87,
  "model_version": "1.2.0"
}
```

### REST API Endpoints (if applicable)

```
POST /v1/predict
  - Realtime single prediction
  - Auth: API key
  - Rate limit: 1000 req/min

POST /v1/batch_predict
  - Offline batch processing
  - Auth: API key + signed request
  - Async job (returns job_id)

GET /v1/models
  - List available models
  - Returns: [{version, deployment_status, metrics}]

POST /v1/models/{version}/deploy
  - Deploy specific model version
  - Auth: Admin only
```

## Security & Privacy Considerations

### Data Security

- **Market Data:** Public data, no PII concerns
- **Model IP:** Proprietary - store in encrypted S3, access control via IAM
- **API Keys:** Rotate quarterly, store in secrets manager

### Model Security

- **Adversarial Robustness:** Not critical (market data not adversarially manipulated)
- **Model Extraction:** Low risk (internal use only)
- **Input Validation:** Sanitize all inputs (check for NaN, Inf, range violations)

### Privacy

- **No PII:** Feature does not process user data
- **Regulatory:** N/A (internal trading tool)

## Failure Modes & Fallback Behavior

### Failure Scenarios

| Failure Mode | Detection | Response | Fallback |
|--------------|-----------|----------|----------|
| **Model service crash** | Health check timeout (5s) | Alert + restart | Rule-based detector |
| **High error rate** | >5% errors in 1-hour window | Alert + fallback | Rule-based detector |
| **Prediction latency spike** | p99 >500ms for 5 min | Alert + scale | Continue (degraded) |
| **Model drift detected** | Accuracy drop >5% over 7 days | Alert + retrain | Continue (flag low confidence) |
| **Invalid predictions** | Confidence <0.25 on all classes | Log + return NOISE | NOISE (safe default) |
| **Feature computation failure** | NaN/Inf in features | Skip sample, log | Return previous regime |

### Fallback to Rule-Based Detector

**Trigger Conditions:**

- ML service unavailable for >1 minute
- Error rate >5% over 1-hour window
- Manual override by operator

**Fallback Mechanism:**

```python
try:
    regime = ml_detector.predict(features)
except Exception as e:
    logger.error(f"ML detector failed: {e}")
    regime = rule_based_detector.update(features)  # Fallback
    metrics.increment('ml_fallback_count')
```

**Recovery:**

- Automatically retry ML service every 60 seconds
- Resume ML predictions when health check passes
- Log all fallback events for post-mortem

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
