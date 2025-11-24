#!/usr/bin/env python
"""Test feature engineering pipeline on downloaded data"""
import sys
import pandas as pd
from pathlib import Path
from src.ml.feature_engine import FeatureEngine

def test_feature_computation():
    """Test FeatureEngine on BTC data"""
    print("Feature Engineering Test - Day 1")
    print("-" * 60)
    
    # Load BTC data
    data_file = Path("data/BTC_USD/ohlcv_2021-01-01_2024-01-01.parquet")
    print(f"\n1. Loading data from {data_file}...")
    
    if not data_file.exists():
        print(f"   [ERROR] Data file not found: {data_file}")
        return False
    
    df = pd.read_parquet(data_file)
    print(f"   [OK] Loaded {len(df)} bars")
    print(f"   Columns: {list(df.columns)}")
    print(f"   Date range: {df.index[0]} to {df.index[-1]}")
    
    # Initialize FeatureEngine
    print("\n2. Initializing FeatureEngine...")
    engine = FeatureEngine()
    print(f"   [OK] Will compute {len(engine.FEATURE_NAMES)} features")
    
    # Compute features
    print("\n3. Computing features...")
    try:
        features = engine.compute_features(df)
        print(f"   [OK] Features computed: shape {features.shape}")
    except Exception as e:
        print(f"   [ERROR]: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Validate
    print("\n4. Validating features...")
    
    # Check for NaN
    nan_count = features.isna().sum()
    if nan_count.any():
        print(f"   [WARNING] NaN values found:")
        for col, count in nan_count[nan_count > 0].items():
            pct = count / len(features) * 100
            print(f"      {col}: {count} ({pct:.1f}%)")
    else:
        print(f"   [OK] No NaN values")
    
    # Check for Inf
    inf_count = features.apply(lambda x: np.isinf(x).sum())
    if inf_count.any():
        print(f"   [WARNING] Inf values found:")
        for col, count in inf_count[inf_count > 0].items():
            print(f"      {col}: {count}")
    else:
        print(f"   [OK] No Inf values")
    
    # Summary stats
    print("\n5. Feature Summary:")
    print(features.describe().T[['mean', 'std', 'min', 'max']])
    
    # Save test output
    output_file = Path("data/BTC_USD/features_test.h5")
    print(f"\n6. Saving features to {output_file}...")
    features.to_hdf(output_file, key='features', mode='w')
    print(f"   [OK] Saved {len(features)} feature vectors")
    
    print("\n" + "-"*60)
    print("[SUCCESS] Feature Engineering Test PASSED")
    print("-"*60)
    return True

if __name__ == "__main__":
    import numpy as np
    success = test_feature_computation()
    sys.exit(0 if success else 1)
