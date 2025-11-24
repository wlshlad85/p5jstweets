# Implementation Guide: ML Regime Detection

---
version: 1.0.0
last_updated: 2025-11-23T22:00:06Z
document_type: implementation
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

## Environment Setup

### Docker Images

**Base Image: PyTorch GPU**

```dockerfile
# Dockerfile.regime-ml
FROM pytorch/pytorch:2.1.0-cuda11.8-cudnn8-runtime

# System dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    git \
    && rm -rf /var/lib/apt/lists/*

# Python dependencies
COPY requirements.txt /tmp/
RUN pip install --no-cache-dir -r /tmp/requirements.txt

# Application code
COPY src/ /app/src/
COPY models/ /app/models/
COPY configs/ /app/configs/

WORKDIR /app

# Health check
HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
  CMD python -c "import torch; assert torch.cuda.is_available()"

ENTRYPOINT ["python", "-m", "src.ml.regime_classifier"]
```

**Build & Push:**

```bash
docker build -t regime-ml:1.0.0 -f Dockerfile.regime-ml .
docker tag regime-ml:1.0.0 your-registry.io/regime-ml:1.0.0
docker push your-registry.io/regime-ml:1.0.0
```

### Conda Environment

```yaml
# environment.yml
name: raats-ml
channels:
  - pytorch
  - conda-forge
  - defaults
dependencies:
  - python=3.10
  - pytorch=2.1.0
  - torchvision=0.16.0
  - torchaudio=2.1.0
  - pytorch-cuda=11.8
  - numpy=1.24
  - pandas=2.0
  - scikit-learn=1.3
  - matplotlib=3.7
  - seaborn=0.12
  - pip:
    - ta-lib==0.4.28
    - mlflow==2.8.0
    - optuna==3.4.0
    - yfinance==0.2.31
    - joblib==1.3.2
```

**Setup:**

```bash
conda env create -f environment.yml
conda activate raats-ml
```

### CUDA/GPU Driver Validation

**Validation Script: `scripts/validate_gpu.py`**

```python
#!/usr/bin/env python
"""Validate GPU setup for ML training"""
import sys
import torch

def check_cuda():
    print("="*60)
    print("GPU Environment Validation")
    print("="*60)
    
    # Check CUDA availability
    cuda_available = torch.cuda.is_available()
    print(f"CUDA Available: {cuda_available}")
    
    if not cuda_available:
        print("❌ CUDA not available. Install CUDA 11.8+")
        return False
    
    # GPU details
    gpu_count = torch.cuda.device_count()
    print(f"GPU Count: {gpu_count}")
    
    for i in range(gpu_count):
        props = torch.cuda.get_device_properties(i)
        print(f"\nGPU {i}: {props.name}")
        print(f"  Memory: {props.total_memory / 1e9:.2f} GB")
        print(f"  Compute Capability: {props.major}.{props.minor}")
        
        if props.total_memory < 6e9:  # 6GB minimum
            print(f"  ⚠️  Warning: <6GB VRAM may be insufficient")
    
    # Test tensor operation
    try:
        x = torch.rand(1000, 1000).cuda()
        y = torch.rand(1000, 1000).cuda()
        z = x @ y
        print(f"\n✅ GPU computation test passed")
        return True
    except Exception as e:
        print(f"\n❌ GPU computation test failed: {e}")
        return False

if __name__ == "__main__":
    success = check_cuda()
    sys.exit(0 if success else 1)
```

**Run:**

```bash
python scripts/validate_gpu.py
```

### Infrastructure as Code (Terraform)

**Minimal IaC for Staging:**

```hcl
# terraform/staging/main.tf
provider "aws" {
  region = "us-east-1"
}

# EC2 GPU instance for training
resource "aws_instance" "ml_training" {
  ami           = "ami-0c55b159cbfafe1f0"  # Deep Learning AMI
  instance_type = "g4dn.xlarge"  # 1x T4 GPU, 4 vCPUs, 16GB RAM
  
  tags = {
    Name        = "regime-ml-training-staging"
    Environment = "staging"
    ManagedBy   = "terraform"
  }
  
  user_data = <<-EOF
    #!/bin/bash
    apt-get update
    apt-get install -y docker.io
    docker pull your-registry.io/regime-ml:1.0.0
  EOF
}

# S3 bucket for model artifacts
resource "aws_s3_bucket" "model_artifacts" {
  bucket = "regime-ml-models-staging"
  
  versioning {
    enabled = true
  }
  
  lifecycle_rule {
    enabled = true
    
    transition {
      days          = 90
      storage_class = "GLACIER"
    }
  }
}

output "training_instance_ip" {
  value = aws_instance.ml_training.public_ip
}
```

**Deploy:**

```bash
cd terraform/staging
terraform init
terraform apply -var="environment=staging"
```

---

## Data Ingestion & Preprocessing

### File Formats

**Expected Input Format (OHLCV CSV):**

```csv
timestamp,open,high,low,close,volume
2023-01-01T00:00:00Z,36500.00,36750.00,36450.00,36700.00,1250.75
2023-01-01T01:00:00Z,36700.00,36850.00,36650.00,36800.00,980.50
...
```

**Output Format (Features HDF5):**

```python
# Structure: features.h5
/BTC-USD/
  /features  # shape: (n_samples, 20) dtype: float32
  /labels    # shape: (n_samples,) dtype: int8
  /timestamps # shape: (n_samples,) dtype: 'datetime64[ns]'
```

### Data Collection Script

**`collect_market_data.py` (already created, enhanced version):**

```python
#!/usr/bin/env python
"""Download historical market data for ML training"""
import argparse
import logging
from pathlib import Path
from datetime import datetime
import yfinance as yf
import pandas as pd

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

ASSETS = {
    "BTC-USD": {"start": "2021-01-01", "end": "2024-01-01"},
    "ETH-USD": {"start": "2021-01-01", "end": "2024-01-01"},
    "SPY": {"start": "2021-01-01", "end": "2024-01-01"},
}

def download_asset(symbol: str, start: str, end: str, output_dir: Path):
    """Download and save one asset"""
    logger.info(f"Downloading {symbol} from {start} to {end}...")
    
    try:
        df = yf.download(symbol, start=start, end=end, interval="1h", progress=False)
        
        # Validate
        if df.empty:
            logger.error(f"  ❌ No data returned for {symbol}")
            return False
        
        # Standardize columns
        df.columns = [c.lower() for c in df.columns]
        df = df[['open', 'high', 'low', 'close', 'volume']]
        
        # Save
        symbol_dir = output_dir / symbol.replace("-", "_")
        symbol_dir.mkdir(parents=True, exist_ok=True)
        filepath = symbol_dir / f"ohlcv_{start}_{end}.parquet"
        df.to_parquet(filepath)
        
        logger.info(f"  ✅ Saved {len(df)} bars to {filepath}")
        return True
        
    except Exception as e:
        logger.error(f"  ❌ Error: {e}")
        return False

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="data", help="Output directory")
    args = parser.parse_args()
    
    output_dir = Path(args.output_dir)
    output_dir.mkdir(exist_ok=True)
    
    success_count = 0
    for symbol, config in ASSETS.items():
        if download_asset(symbol, config["start"], config["end"], output_dir):
            success_count += 1
    
    logger.info(f"\n✅ Downloaded {success_count}/{len(ASSETS)} assets")

if __name__ == "__main__":
    main()
```

### Feature Engineering Pipeline

**`src/ml/feature_engine.py`:**

```python
import numpy as np
import pandas as pd
from typing import Dict
import talib
from src.features.hurst import calculate_hurst_exponent
from src.features.indicators import calculate_adx, calculate_volatility_ratio

class FeatureEngine:
    """Compute all 20 features for ML model"""
    
    FEATURE_NAMES = [
        'hurst_300', 'adx_14', 'atr_14', 'atr_100', 'vol_ratio',
        'bb_width_20', 'roc_1h', 'roc_4h', 'roc_24h', 'rsi_14',
        'stoch_k', 'stoch_d', 'ema_slope_12', 'ema_slope_26', 'macd_hist',
        'volume_ratio_30', 'obv_slope_14', 'hl_range_pct',
        'close_position', 'price_std_20'
    ]
    
    def compute_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Input: DataFrame with OHLCV columns
        Output: DataFrame with 20 feature columns
        """
        features = pd.DataFrame(index=df.index)
        
        # Trend features
        features['hurst_300'] = self._rolling_hurst(df['close'], 300)
        features['adx_14'] = talib.ADX(df['high'], df['low'], df['close'], timeperiod=14)
        features['ema_slope_12'] = self._ema_slope(df['close'], 12)
        features['ema_slope_26'] = self._ema_slope(df['close'], 26)
        features['macd_hist'] = talib.MACD(df['close'])[2]  # histogram
        
        # Volatility features
        features['atr_14'] = talib.ATR(df['high'], df['low'], df['close'], timeperiod=14)
        features['atr_100'] = talib.ATR(df['high'], df['low'], df['close'], timeperiod=100)
        features['vol_ratio'] = features['atr_14'] / features['atr_100']
        features['bb_width_20'] = self._bollinger_width(df['close'], 20)
        features['price_std_20'] = df['close'].rolling(20).std()
        
        # Momentum features
        features['roc_1h'] = df['close'].pct_change(1)
        features['roc_4h'] = df['close'].pct_change(4)
        features['roc_24h'] = df['close'].pct_change(24)
        features['rsi_14'] = talib.RSI(df['close'], timeperiod=14)
        features['stoch_k'], features['stoch_d'] = talib.STOCH(
            df['high'], df['low'], df['close'],
            fastk_period=14, slowk_period=3, slowd_period=3
        )
        
        # Volume features
        features['volume_ratio_30'] = df['volume'] / df['volume'].rolling(30).mean()
        features['obv_slope_14'] = self._obv_slope(df, 14)
        
        # Price action
        features['hl_range_pct'] = (df['high'] - df['low']) / df['close'] * 100
        features['close_position'] = (df['close'] - df['low']) / (df['high'] - df['low'])
        
        return features
    
    def _rolling_hurst(self, series: pd.Series, window: int) -> pd.Series:
        """Rolling Hurst exponent"""
        return series.rolling(window).apply(
            lambda x: calculate_hurst_exponent(x.values) if len(x) == window else np.nan,
            raw=False
        )
    
    def _ema_slope(self, series: pd.Series, period: int) -> pd.Series:
        """EMA slope (degrees)"""
        ema = talib.EMA(series, timeperiod=period)
        slope = ema.diff() / ema.shift(1) * 100  # percentage slope
        return slope
    
    def _bollinger_width(self, series: pd.Series, period: int) -> pd.Series:
        """Bollinger Band width"""
        upper, middle, lower = talib.BBANDS(series, timeperiod=period)
        return (upper - lower) / middle * 100
    
    def _obv_slope(self, df: pd.DataFrame, period: int) -> pd.Series:
        """On-Balance Volume slope"""
        obv = talib.OBV(df['close'], df['volume'])
        slope = obv.diff(period) / period  # linear slope
        return slope
```

**Usage:**

```python
# Compute features for all assets
from src.ml.feature_engine import FeatureEngine

engine = FeatureEngine()
for symbol in ['BTC-USD', 'ETH-USD', 'SPY']:
    df = pd.read_parquet(f"data/{symbol}/ohlcv_2021-01-01_2024-01-01.parquet")
    features = engine.compute_features(df)
    features.to_hdf(f"data/{symbol}/features.h5", key='features')
```

---

## Model Code Structure

### Module Layout

```
src/ml/
├── __init__.py
├── regime_dataset.py      # PyTorch Dataset
├── regime_model.py        # LSTM architecture
├── regime_classifier.py   # Inference wrapper
└── training/
    ├── train.py           # Training script
    ├── evaluate.py        # Evaluation script
    ├── callbacks.py       # Early stopping, checkpointing
    └── utils.py           # Helper functions
```

### PyTorch Dataset (`src/ml/regime_dataset.py`)

```python
import torch
from torch.utils.data import Dataset
import pandas as pd
import numpy as np
from sklearn.preprocessing import RobustScaler
import joblib

class RegimeDataset(Dataset):
    """Time-series dataset for regime classification"""
    
    def __init__(self, features_file: str, labels_file: str,
                 sequence_length: int = 50,
                 scaler: RobustScaler = None,
                 fit_scaler: bool = False):
        """
        Args:
            features_file: Path to HDF5 with features
            labels_file: Path to CSV with labels
            sequence_length: Number of bars in each sequence
            scaler: Pre-fitted scaler (for val/test sets)
            fit_scaler: If True, fit scaler on this data (train set only)
        """
        # Load features
        self.features = pd.read_hdf(features_file, key='features').values
        self.labels = pd.read_csv(labels_file)['regime'].values
        
        self.sequence_length = sequence_length
        self.n_features = self.features.shape[1]
        
        # Normalization
        if fit_scaler:
            self.scaler = RobustScaler()
            self.features = self.scaler.fit_transform(self.features)
        elif scaler is not None:
            self.scaler = scaler
            self.features = self.scaler.transform(self.features)
        else:
            raise ValueError("Must provide scaler or set fit_scaler=True")
    
    def __len__(self):
        return len(self.features) - self.sequence_length
    
    def __getitem__(self, idx):
        # Extract sequence
        seq = self.features[idx:idx + self.sequence_length]
        label = self.labels[idx + self.sequence_length - 1]  # Label of last bar
        
        return {
            'features': torch.tensor(seq, dtype=torch.float32),
            'label': torch.tensor(label, dtype=torch.long)
        }
    
    def save_scaler(self, path: str):
        """Save scaler for inference"""
        joblib.dump(self.scaler, path)
```

### LSTM Model (`src/ml/regime_model.py`)

```python
import torch
import torch.nn as nn

class RegimeLSTM(nn.Module):
    """LSTM with attention for regime classification"""
    
    def __init__(self,
                 input_size: int = 20,
                 hidden_size_1: int = 128,
                 hidden_size_2: int = 64,
                 num_classes: int = 4,
                 dropout: float = 0.3):
        super().__init__()
        
        # Bidirectional LSTM layers
        self.lstm1 = nn.LSTM(input_size, hidden_size_1 // 2,
                             bidirectional=True, batch_first=True)
        self.dropout1 = nn.Dropout(dropout)
        
        self.lstm2 = nn.LSTM(hidden_size_1, hidden_size_2 // 2,
                             bidirectional=True, batch_first=True)
        self.dropout2 = nn.Dropout(dropout)
        
        # Attention mechanism
        self.attention = nn.Sequential(
            nn.Linear(hidden_size_2, hidden_size_2),
            nn.Tanh(),
            nn.Linear(hidden_size_2, 1)
        )
        
        # Classification head
        self.fc1 = nn.Linear(hidden_size_2, 128)
        self.relu = nn.ReLU()
        self.dropout3 = nn.Dropout(0.4)
        self.fc2 = nn.Linear(128, num_classes)
    
    def forward(self, x):
        """
        Args:
            x: (batch, seq_len, input_size)
        Returns:
            logits: (batch, num_classes)
        """
        # LSTM layers
        out, _ = self.lstm1(x)
        out = self.dropout1(out)
        out, _ = self.lstm2(out)  # (batch, seq_len, hidden_size_2)
        out = self.dropout2(out)
        
        # Attention
        attn_weights = self.attention(out)  # (batch, seq_len, 1)
        attn_weights = torch.softmax(attn_weights, dim=1)
        context = torch.sum(out * attn_weights, dim=1)  # (batch, hidden_size_2)
        
        # Classification
        out = self.fc1(context)
        out = self.relu(out)
        out = self.dropout3(out)
        logits = self.fc2(out)
        
        return logits
```

### Config Example (`configs/regime.yml`)

```yaml
model:
  type: "RegimeLSTM"
  params:
    input_size: 20
    hidden_size_1: 128
    hidden_size_2: 64
    num_classes: 4
    dropout: 0.3

training:
  batch_size: 64
  epochs: 50
  learning_rate: 0.0005
  weight_decay: 0.0001
  early_stopping_patience: 10
  grad_clip_max_norm: 1.0

data:
  train_file: "data/splits/train.h5"
  val_file: "data/splits/val.h5"
  test_file: "data/splits/test.h5"
  sequence_length: 50

loss:
  type: "CrossEntropyLoss"
  class_weights: [1.2, 1.5, 1.1, 0.8]  # QUIET_TREND, VOLATILE_TREND, QUIET_RANGE, NOISE

optimizer:
  type: "AdamW"
  betas: [0.9, 0.999]

scheduler:
  type: "ReduceLROnPlateau"
  mode: "min"
  factor: 0.5
  patience: 5

mlflow:
  experiment_name: "regime_lstm"
  tracking_uri: "http://localhost:5000"
```

---

## Hyperparameter Search Plan

### Optuna Configuration

**`src/ml/training/hyperparameter_search.py`:**

```python
import optuna
from optuna.pruners import MedianPruner
import torch
from src.ml.regime_model import RegimeLSTM
from src.ml.training.train import train_one_epoch, validate

def objective(trial):
    """Optuna objective function"""
    # Suggest hyperparameters
    hidden_size_1 = trial.suggest_categorical('hidden_size_1', [64, 128, 256])
    hidden_size_2 = trial.suggest_categorical('hidden_size_2', [32, 64, 128])
    dropout = trial.suggest_float('dropout', 0.2, 0.5)
    learning_rate = trial.suggest_loguniform('learning_rate', 1e-4, 1e-3)
    
    # Build model
    model = RegimeLSTM(
        input_size=20,
        hidden_size_1=hidden_size_1,
        hidden_size_2=hidden_size_2,
        dropout=dropout
    ).cuda()
    
    optimizer = torch.optim.AdamW(model.parameters(), lr=learning_rate)
    
    # Training loop (abbreviated)
    best_val_f1 = 0
    for epoch in range(20):  # Max 20 epochs for search
        train_loss = train_one_epoch(model, train_loader, optimizer)
        val_loss, val_f1 = validate(model, val_loader)
        
        # Report intermediate value
        trial.report(val_f1, epoch)
        
        # Pruning
        if trial.should_prune():
            raise optuna.TrialPruned()
        
        best_val_f1 = max(best_val_f1, val_f1)
    
    return best_val_f1

# Run optimization
study = optuna.create_study(
    direction='maximize',
    pruner=MedianPruner(n_startup_trials=5, n_warmup_steps=5)
)
study.optimize(objective, n_trials=20, timeout=36000)  # 10 hours

print("Best hyperparameters:", study.best_params)
print("Best F1 score:", study.best_value)
```

**Compute Budget:**

- 20 trials × ~30 min/trial = 10 GPU-hours
- Median pruner stops bad trials early (saves ~30% compute)

---

## Evaluation & Testing

### Unit Tests (`tests/unit/test_ml_model.py`)

```python
import pytest
import torch
from src.ml.regime_model import RegimeLSTM

def test_model_forward_pass():
    """Test model produces correct output shape"""
    model = RegimeLSTM(input_size=20, num_classes=4)
    x = torch.randn(32, 50, 20)  # batch=32, seq=50, features=20
    
    output = model(x)
    
    assert output.shape == (32, 4), f"Expected (32, 4), got {output.shape}"
    assert not torch.isnan(output).any(), "Output contains NaN"

def test_model_grad_flow():
    """Test gradients flow through model"""
    model = RegimeLSTM(input_size=20, num_classes=4)
    x = torch.randn(8, 50, 20)
    labels = torch.randint(0, 4, (8,))
    
    output = model(x)
    loss = torch.nn.functional.cross_entropy(output, labels)
    loss.backward()
    
    # Check gradients exist
    for name, param in model.named_parameters():
        assert param.grad is not None, f"No gradient for {name}"
        assert not torch.isnan(param.grad).any(), f"NaN gradient in {name}"
```

### Evaluation Script (`src/ml/training/evaluate.py`)

```python
#!/usr/bin/env python
"""Evaluate trained model on test set"""
import argparse
import torch
from torch.utils.data import DataLoader
from sklearn.metrics import classification_report, confusion_matrix
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from src.ml.regime_model import RegimeLSTM
from src.ml.regime_dataset import RegimeDataset

def evaluate_model(model_path: str, test_data_path: str):
    """Generate full evaluation report"""
    # Load model
    model = torch.jit.load(model_path)  # TorchScript
    model.eval()
    
    # Load test data
    test_dataset = RegimeDataset(test_data_path, scaler_path="models/feature_scaler.pkl")
    test_loader = DataLoader(test_dataset, batch_size=64, shuffle=False)
    
    # Predict
    all_preds = []
    all_labels = []
    all_probs = []
    
    with torch.no_grad():
        for batch in test_loader:
            features = batch['features'].cuda()
            labels = batch['label']
            
            logits = model(features)
            probs = torch.softmax(logits, dim=1)
            preds = torch.argmax(probs, dim=1)
            
            all_preds.extend(preds.cpu().numpy())
            all_labels.extend(labels.numpy())
            all_probs.extend(probs.cpu().numpy())
    
    # Metrics
    report = classification_report(
        all_labels, all_preds,
        target_names=['QUIET_TREND', 'VOLATILE_TREND', 'QUIET_RANGE', 'NOISE'],
        digits=3
    )
    
    cm = confusion_matrix(all_labels, all_preds)
    
    # Save report
    with open("reports/test_evaluation.txt", "w") as f:
        f.write(report)
        f.write("\n\nConfusion Matrix:\n")
        f.write(str(cm))
    
    # Plot confusion matrix
    plt.figure(figsize=(8, 6))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
                xticklabels=['QT', 'VT', 'QR', 'N'],
                yticklabels=['QT', 'VT', 'QR', 'N'])
    plt.title("Confusion Matrix")
    plt.ylabel("True Label")
    plt.xlabel("Predicted Label")
    plt.savefig("reports/confusion_matrix.png")
    
    print(report)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True, help="Path to model.pt")
    parser.add_argument("--test-data", required=True, help="Path to test.h5")
    args = parser.parse_args()
    
    evaluate_model(args.model, args.test_data)
```

### Backtest Harness (Integration Test)

```python
# tests/integration/test_backtest_ml.py
def test_ml_vs_rule_based_backtest():
    """Compare ML and rule-based regime detectors in backtest"""
    from src.validation.wfa import WalkForwardAnalysis
    from src.ml.regime_classifier import MLRegimeDetector
    from src.features.regime import RegimeDetector as RuleBasedDetector
    
    # Load historical data
    data = load_test_data()  # 90 days
    
    # Run backtest with ML
    ml_detector = MLRegimeDetector(model_path="models/regime_lstm_v1.0.0.pt")
    ml_results = run_backtest(data, ml_detector)
    
    # Run backtest with rule-based
    rule_detector = RuleBasedDetector()
    rule_results = run_backtest(data, rule_detector)
    
    # Compare
    assert ml_results['sharpe'] >= rule_results['sharpe'] * 0.95, \
        "ML Sharpe ratio regressed >5% vs rule-based"
    
    assert ml_results['max_drawdown'] <= rule_results['max_drawdown'] * 1.05, \
        "ML max drawdown increased >5% vs rule-based"
```

---

## CI/CD & Deployment

### GitHub Actions Workflow

**`.github/workflows/ml-model-ci.yml`:**

```yaml
name: ML Model CI/CD

on:
  push:
    branches: [main, develop]
    paths:
      - 'src/ml/**'
      - 'configs/regime.yml'
  pull_request:
    branches: [main]

jobs:
  lint-and-test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Setup Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.10'
      
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install pytest black flake8
      
      - name: Lint
        run: |
          black --check src/ml/
          flake8 src/ml/ --max-line-length=100
      
      - name: Unit Tests
        run: pytest tests/unit/test_ml_model.py -v
  
  train-model:
    runs-on: self-hosted  # GPU runner
    if: github.ref == 'refs/heads/main'
    needs: lint-and-test
    steps:
      - uses: actions/checkout@v3
      
      - name: Train Model
        run: |
          python src/ml/training/train.py --config configs/regime.yml
      
      - name: Evaluate Model
        run: |
          python src/ml/training/evaluate.py \
            --model models/latest.pt \
            --test-data data/splits/test.h5
      
      - name: Upload to MLflow
        env:
          MLFLOW_TRACKING_URI: ${{ secrets.MLFLOW_URI }}
        run: |
          python scripts/upload_to_mlflow.py \
            --model models/latest.pt \
            --metrics reports/test_evaluation.txt
  
  deploy-staging:
    runs-on: ubuntu-latest
    needs: train-model
    steps:
      - name: Deploy to Staging
        run: |
          ./deploy.sh --version $(cat VERSION) --env staging
```

### Deployment Script

**`deploy.sh`:**

```bash
#!/bin/bash
set -e

VERSION=$1
ENV=$2  # staging or prod

echo "Deploying regime-ml:${VERSION} to ${ENV}..."

# Pull latest model from MLflow
mlflow models download \
  --model-uri "models:/regime_lstm/${VERSION}" \
  --dst models/

# Build Docker image
docker build -t regime-ml:${VERSION} .

# Push to registry
docker tag regime-ml:${VERSION} your-registry.io/regime-ml:${VERSION}
docker push your-registry.io/regime-ml:${VERSION}

# Deploy to Kubernetes
kubectl set image deployment/regime-ml \
  regime-ml=your-registry.io/regime-ml:${VERSION} \
  --namespace=${ENV}

# Wait for rollout
kubectl rollout status deployment/regime-ml --namespace=${ENV}

echo "✅ Deployment complete"
```

---

## Monitoring & Telemetry

### Metrics List

**Prometheus Metrics:**

```python
# src/ml/metrics.py
from prometheus_client import Counter, Histogram, Gauge

# Prediction metrics
PREDICTION_COUNTER = Counter(
    'regime_predictions_total',
    'Total number of regime predictions',
    ['regime', 'model_version']
)

PREDICTION_LATENCY = Histogram(
    'regime_prediction_latency_seconds',
    'Prediction latency in seconds',
    buckets=[0.01, 0.05, 0.1, 0.2, 0.5, 1.0]
)

PREDICTION_CONFIDENCE = Histogram(
    'regime_prediction_confidence',
    'Prediction confidence score',
    ['regime'],
    buckets=[0.25, 0.5, 0.7, 0.85, 0.95, 1.0]
)

# Error metrics
ERROR_COUNTER = Counter(
    'regime_prediction_errors_total',
    'Total prediction errors',
    ['error_type']
)

FALLBACK_COUNTER = Counter(
    'regime_fallback_total',
    'Count of fallbacks to rule-based detector'
)

# Model metrics
MODEL_VERSION = Gauge(
    'regime_model_version',
    'Current model version (as integer)',
    ['version_string']
)

DRIFT_SCORE = Gauge(
    'regime_model_drift_score',
    'Model drift score (0-1, higher=more drift)'
)
```

### Alert Thresholds

**Prometheus Alert Rules (`prometheus/alerts.yml`):**

```yaml
groups:
  - name: regime_ml_alerts
    interval: 30s
    rules:
      - alert: HighErrorRate
        expr: rate(regime_prediction_errors_total[5m]) > 0.05
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "Regime ML error rate >5%"
          description: "{{ $value }} errors/sec in last 5 min"
      
      - alert: HighLatency
        expr: histogram_quantile(0.99, regime_prediction_latency_seconds) > 0.1
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Regime ML latency p99 >100ms"
      
      - alert: ModelDrift
        expr: regime_model_drift_score > 0.15
        for: 1h
        labels:
          severity: warning
        annotations:
          summary: "Model drift detected"
          description: "Drift score: {{ $value }}"
      
      - alert: HighFallbackRate
        expr: rate(regime_fallback_total[1h]) > 0.1
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "Frequent fallbacks to rule-based"
```

### Monitoring Dashboard Panels

**Grafana Dashboard JSON (12 Panels):**

1. **Prediction Rate** (requests/sec, by regime)
2. **Latency Distribution** (p50, p95, p99 over time)
3. **Confidence Score Distribution** (histogram, by regime)
4. **Error Rate** (errors/sec, by error type)
5. **Fallback Rate** (fallbacks/sec)
6. **Model Version** (current deployed version)
7. **Drift Score** (gauge, 0-1)
8. **Regime Distribution** (pie chart, last 24h)
9. **Regime Transitions** (count/hour)
10. **GPU Utilization** (%, memory usage)
11. **Prediction Volume** (total predictions/day)
12. **Model Accuracy** (rolling 7-day estimate)

**Create Dashboard:**

```bash
# Import dashboard JSON to Grafana
curl -X POST http://grafana:3000/api/dashboards/db \
  -H "Content-Type: application/json" \
  -d @monitoring/grafana_dashboard.json \
  -u admin:admin
```

### Drift Detection Hook

**`src/ml/drift_detector.py`:**

```python
import numpy as np
from scipy.stats import ks_2samp

class DriftDetector:
    """Detect distribution shift in features or predictions"""
    
    def __init__(self, reference_data: np.ndarray, threshold: float = 0.05):
        """
        Args:
            reference_data: Training set features (reference distribution)
            threshold: p-value threshold for KS test (0.05 = 5% significance)
        """
        self.reference_data = reference_data
        self.threshold = threshold
    
    def detect_drift(self, new_data: np.ndarray) -> tuple[bool, float]:
        """
        Kolmogorov-Smirnov test for distribution shift
        
        Returns:
            (drift_detected, p_value)
        """
        ks_statistic, p_value = ks_2samp(
            self.reference_data.flatten(),
            new_data.flatten()
        )
        
        drift = p_value < self.threshold
        return drift, p_value

# Usage in production
drift_detector = DriftDetector(reference_data=train_features)

# Every hour, check recent predictions
if drift_detector.detect_drift(recent_features)[0]:
    logger.warning("DRIFT DETECTED - Consider retraining model")
    metrics.DRIFT_SCORE.set(1.0)
else:
    metrics.DRIFT_SCORE.set(0.0)
```

---

## Agent Operating Block

```yaml
agent_usage: |
  - Agents may execute scripts in this document to setup environment, train models, deploy
  - Agents MUST validate GPU before training (run validate_gpu.py)
  - Agents MUST run unit tests before deployment
  - Agents MUST generate evaluation report after training

tooling_interfaces:
  - environment_setup: "conda env create -f environment.yml"
  - gpu_validation: "python scripts/validate_gpu.py"
  - data_collection: "python collect_market_data.py --output-dir data"
  - training: "python src/ml/training/train.py --config configs/regime.yml"
  - evaluation: "python src/ml/training/evaluate.py --model models/latest.pt --test-data data/splits/test.h5"
  - deployment: "./deploy.sh <version> <staging|prod>"
  - monitoring: "http://grafana:3000/d/regime-ml"

operational_constraints:
  - gpu_required_for_training: true
  - gpu_min_vram_gb: 6
  - training_timeout_hours: 12
  - unit_tests_must_pass: true

execution_rules:
  - Agents must run validate_gpu.py before any training
  - Agents must save evaluation report to reports/ after training
  - Agents must tag Docker images with semantic version
  - Agents must update monitoring dashboards if metrics change
  - Agents must not deploy to production without human approval (staging OK)
```
