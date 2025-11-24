#!/usr/bin/env python
"""Create train/val/test splits - Phase 1 Day 5"""
import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import RobustScaler
import joblib

def create_splits():
    """Create chronological train/val/test splits (70/15/15)"""
    print("Phase 1 Day 5: Creating Train/Val/Test Splits")
    print("-" * 60)
    
    # Create output directory
    splits_dir = Path("data/splits")
    splits_dir.mkdir(exist_ok=True)
    
    # Load labels
    labels = pd.read_csv("data/labels_bootstrap_v1.csv", parse_dates=['timestamp'])
    print(f"\nLoaded {len(labels)} labels")
    
    # Load features for each asset and concatenate
    all_features = []
    all_labels = []
    
    for asset in ['BTC_USD', 'ETH_USD', 'SPY']:
        features = pd.read_hdf(f"data/{asset}/features.h5", key='features')
        asset_labels = labels[labels['asset'] == asset].copy()
        
        # Align by index
        features = features.loc[asset_labels['timestamp']]
        all_features.append(features)
        all_labels.append(asset_labels)
    
    # Combine
    X = pd.concat(all_features, ignore_index=True)
    y = pd.concat(all_labels, ignore_index=True)
    
    print(f"Combined features shape: {X.shape}")
    print(f"Combined labels: {len(y)}")
    
    # Remove NaN rows (from warm-up period)
    valid_idx = ~X.isna().any(axis=1)
    X = X[valid_idx]
    y = y[valid_idx].reset_index(drop=True)
    
    print(f"After removing NaN: {len(X)} samples")
    
    # Chronological split (70/15/15)
    n = len(X)
    train_end = int(n * 0.70)
    val_end = int(n * 0.85)
    
    X_train = X.iloc[:train_end]
    y_train = y.iloc[:train_end]
    
    X_val = X.iloc[train_end:val_end]
    y_val = y.iloc[train_end:val_end]
    
    X_test = X.iloc[val_end:]
    y_test = y.iloc[val_end:]
    
    print(f"\nSplit sizes:")
    print(f"  Train: {len(X_train)} ({len(X_train)/n*100:.1f}%)")
    print(f"  Val:   {len(X_val)} ({len(X_val)/n*100:.1f}%)")
    print(f"  Test:  {len(X_test)} ({len(X_test)/n*100:.1f}%)")
    
    # Fit scaler on training data only
    scaler = RobustScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_val_scaled = scaler.transform(X_val)
    X_test_scaled = scaler.transform(X_test)
    
    # Convert back to DataFrame
    X_train_scaled = pd.DataFrame(X_train_scaled, columns=X.columns, index=X_train.index)
    X_val_scaled = pd.DataFrame(X_val_scaled, columns=X.columns, index=X_val.index)
    X_test_scaled = pd.DataFrame(X_test_scaled, columns=X.columns, index=X_test.index)
    
    # Save features
    X_train_scaled.to_hdf(splits_dir / "train_features.h5", key='features', mode='w')
    X_val_scaled.to_hdf(splits_dir / "val_features.h5", key='features', mode='w')
    X_test_scaled.to_hdf(splits_dir / "test_features.h5", key='features', mode='w')
    
    # Save labels
    y_train.to_csv(splits_dir / "train_labels.csv", index=False)
    y_val.to_csv(splits_dir / "val_labels.csv", index=False)
    y_test.to_csv(splits_dir / "test_labels.csv", index=False)
    
    # Save scaler
    joblib.dump(scaler, "models/feature_scaler.pkl")
    
    print(f"\n[SUCCESS] Data splits created:")
    print(f"  Features: data/splits/*_features.h5")
    print(f"  Labels: data/splits/*_labels.csv")
    print(f"  Scaler: models/feature_scaler.pkl")
    
    print("\n" + "-" * 60)
    print("[M1] Phase 1 Complete - Data Pipeline Ready")
    print("-" * 60)

if __name__ == "__main__":
    create_splits()
