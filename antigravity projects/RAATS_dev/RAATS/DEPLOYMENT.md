# RAATS Staging Deployment Guide

## Overview

This guide covers deploying RAATS Trading Engine to a staging (paper trading) environment with ML-based regime detection enabled.

## Prerequisites

### System Requirements

- **OS**: Windows or Linux
- **Python**: 3.8+
- **GPU**: NVIDIA GPU with CUDA support (recommended for optimal ML performance)
- **Memory**: 8GB+ RAM recommended

### Dependencies

Install all required packages:

```bash
pip install -r requirements.txt
pip install -r requirements_ml.txt
```

### Model Files

Ensure the following model files exist in the `models/` directory:

- `current_version.txt` - Points to the active model version (e.g., "v1.0.0")
- `v1.0.0/` (or current version) containing:
  - `metadata.json` - Model configuration
  - `baseline_lgbm.txt` - LightGBM model
  - `regime_lstm_tuned.pt` - LSTM model weights
  - `best_lstm_params.json` - LSTM hyperparameters
  - `feature_scaler.pkl` - Feature normalization scaler

## Pre-Deployment Verification

### 1. Health Check

Verify all components are operational:

```bash
python health_check.py
```

Expected output:

- ✅ Model files loaded successfully
- ✅ GPU available (if applicable)
- ✅ All dependencies installed

### 2. Edge Case Tests

Verify fallback mechanisms work correctly:

```bash
python test_edge_cases.py
```

All 3 tests should pass:

- ✅ NaN handling
- ✅ Insufficient history fallback
- ✅ Extreme values handling

## Deployment Steps

### 1. Run Staging Engine

Start the trading engine in paper trading mode with ML enabled:

```bash
python -m src.execution.run_staging
```

The engine will:

- Initialize ML ensemble (LightGBM + LSTM)
- Load model version from `models/current_version.txt`
- Enter main loop waiting for market data

### 2. Monitor System Health

#### Log Files

- **Main Log**: `raats_debug.log` - Engine operations, regime detections, errors
- **Predictions Log**: `logs/predictions.csv` - ML predictions with confidence and latency

#### Key Metrics to Monitor

```bash
# View recent predictions
tail -f logs/predictions.csv

# Monitor main log
tail -f raats_debug.log
```

Watch for:

- **Prediction Latency**: Should be <100ms (p99)
- **Error Rate**: Should be <5%
- **Fallback Rate**: Track ML vs rule-based predictions

### 3. Verify ML Performance

Check that ML detector is being used (not just fallback):

```bash
grep "ML detector stats" raats_debug.log
```

Expected: >80% ML predictions (fallback only for edge cases)

## Monitoring Guidelines

### Week 1 Monitoring Checklist

- [ ] **Daily**: Review `logs/predictions.csv` for anomalies
- [ ] **Daily**: Check error rates in logs
- [ ] **Daily**: Verify prediction latency stays <100ms
- [ ] **Weekly**: Analyze regime distribution (should not be 100% NOISE)
- [ ] **Weekly**: Compare ML vs rule-based performance

### Key Performance Indicators (KPIs)

1. **Prediction Accuracy**: Target >90% (based on test set: 92.63%)
2. **Latency**: p99 <100ms
3. **Availability**: >99% (ML should rarely be auto-disabled)
4. **Error Rate**: <5% over rolling 60-minute window

## Troubleshooting

### ML Detector Auto-Disabled

**Symptom**: Logs show "ML detector DISABLED after error rate >5%"

**Cause**: High error rate triggered automatic fallback

**Solution**:

1. Check `logs/predictions.csv` for error patterns
2. Verify model files are not corrupted
3. Check for NaN/Inf in input data
4. Consider rolling back to previous model version:

   ```bash
   python rollback_model.py --version v1.0.0
   ```

### High Latency (>100ms)

**Symptom**: Predictions taking too long

**Possible Causes**:

- CPU inference (GPU not available)
- Large batch size
- System resource contention

**Solution**:

1. Verify GPU is being used: Check logs for "device: cuda"
2. Monitor system resources (CPU, GPU, memory)
3. Reduce sequence_length if necessary

### 100% NOISE Predictions

**Symptom**: All regimes classified as NOISE

**Cause**: Model not calibrated for current market conditions

**Solution**:

1. Verify input data quality
2. Check feature computation (run `test_features.py`)
3. May need to retrain with recent data

## Rollback Procedure

If critical issues arise, revert to rule-based detection:

### Option 1: Restart with ML Disabled

```bash
# Edit run_staging.py or use environment variable
USE_ML=false python -m src.execution.run_staging
```

### Option 2: Rollback Model Version

```bash
python rollback_model.py --version v0.9.0
```

## Next Steps

After 1 week of successful staging:

1. Review monitoring data and KPIs
2. Analyze any incidents or anomalies
3. If stable, proceed to production deployment
4. Continue monitoring for 2 more weeks before full rollout

## Support

For issues or questions:

- Check logs in `raats_debug.log` and `logs/predictions.csv`
- Review test results: `python test_edge_cases.py`
- Run health check: `python health_check.py`
