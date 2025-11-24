#!/usr/bin/env python
"""Train LightGBM baseline model - Phase 2 Day 6"""
import pandas as pd
import numpy as np
import lightgbm as lgb
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score, f1_score
import joblib
from pathlib import Path
import matplotlib.pyplot as plt
import seaborn as sns

def train_baseline():
    print("Phase 2 Day 6: Training LightGBM Baseline")
    print("-" * 60)
    
    # Load data
    print("Loading splits...")
    X_train = pd.read_hdf("data/splits/train_features.h5", key='features')
    y_train_raw = pd.read_csv("data/splits/train_labels.csv")['regime']
    
    X_val = pd.read_hdf("data/splits/val_features.h5", key='features')
    y_val_raw = pd.read_csv("data/splits/val_labels.csv")['regime']
    
    X_test = pd.read_hdf("data/splits/test_features.h5", key='features')
    y_test_raw = pd.read_csv("data/splits/test_labels.csv")['regime']
    
    print(f"Train shape: {X_train.shape}")
    print(f"Val shape:   {X_val.shape}")
    print(f"Test shape:  {X_test.shape}")
    
    # Encode labels
    label_map = {
        'QUIET_TREND': 0,
        'VOLATILE_TREND': 1,
        'QUIET_RANGE': 2,
        'NOISE': 3
    }
    
    y_train = y_train_raw.map(label_map)
    y_val = y_val_raw.map(label_map)
    y_test = y_test_raw.map(label_map)
    
    # LightGBM Dataset
    train_data = lgb.Dataset(X_train, label=y_train)
    val_data = lgb.Dataset(X_val, label=y_val, reference=train_data)
    
    # Parameters
    params = {
        'objective': 'multiclass',
        'num_class': 4,
        'metric': 'multi_logloss',
        'boosting_type': 'gbdt',
        'num_leaves': 31,
        'learning_rate': 0.05,
        'feature_fraction': 0.9,
        'verbosity': -1,
        'device': 'gpu',
        'gpu_platform_id': 0,
        'gpu_device_id': 0
    }
    
    # Train
    print("\nTraining model...")
    model = lgb.train(
        params,
        train_data,
        num_boost_round=1000,
        valid_sets=[train_data, val_data],
        callbacks=[lgb.early_stopping(stopping_rounds=50), lgb.log_evaluation(100)]
    )
    
    # Evaluate
    print("\nEvaluating on Test set...")
    y_pred_prob = model.predict(X_test)
    y_pred = [np.argmax(x) for x in y_pred_prob]
    
    # Metrics
    acc = accuracy_score(y_test, y_pred)
    f1 = f1_score(y_test, y_pred, average='weighted')
    
    print(f"\nBaseline Results:")
    print(f"  Accuracy: {acc:.4f}")
    print(f"  F1 Score: {f1:.4f}")
    
    print("\nClassification Report:")
    # Get unique classes in test set
    unique_classes = sorted(list(set(y_test) | set(y_pred)))
    target_names = [list(label_map.keys())[i] for i in unique_classes]
    
    report = classification_report(y_test, y_pred, target_names=target_names, zero_division=0)
    print(report)
    
    # Save model
    models_dir = Path("models")
    models_dir.mkdir(exist_ok=True)
    model.save_model(models_dir / "baseline_lgbm.txt")
    print(f"\nSaved model to {models_dir / 'baseline_lgbm.txt'}")
    
    # Save metrics
    with open("reports/baseline_metrics.txt", "w") as f:
        f.write(f"Accuracy: {acc:.4f}\n")
        f.write(f"F1 Score: {f1:.4f}\n")
        f.write("\nClassification Report:\n")
        f.write(report)

    print("-" * 60)
    print("[SUCCESS] Baseline training complete")

if __name__ == "__main__":
    train_baseline()
