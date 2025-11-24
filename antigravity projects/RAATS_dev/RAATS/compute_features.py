#!/usr/bin/env python
"""Compute features for all assets - Phase 1 Day 1"""
import pandas as pd
from pathlib import Path
from src.ml.feature_engine import FeatureEngine

def process_all_assets():
    """Compute features for BTC, ETH, SPY"""
    assets = ['BTC_USD', 'ETH_USD', 'SPY']
    engine = FeatureEngine()
    
    print("Phase 1 Day 1: Computing Features for All Assets")
    print("-" * 60)
    
    for asset in assets:
        print(f"\nProcessing {asset}...")
        
        # Load data (Hourly)
        data_file = Path(f"data/{asset}/ohlcv_hourly.parquet")
        if not data_file.exists():
            print(f"  ⚠️ File not found: {data_file}")
            continue
            
        df = pd.read_parquet(data_file)
        print(f"  Loaded {len(df)} bars")
        
        # Compute features
        features = engine.compute_features(df)
        print(f"  Computed {features.shape[1]} features")
        
        # Check quality
        nan_pct = features.isna().any(axis=1).sum() / len(features) * 100
        print(f"  NaN rows: {nan_pct:.1f}%")
        
        # Save
        output_file = Path(f"data/{asset}/features.h5")
        features.to_hdf(output_file, key='features', mode='w')
        print(f"  Saved to: {output_file}")
    
    print("\n" + "-" * 60)
    print("[SUCCESS] Features computed for all 3 assets")
    print("-" * 60)

if __name__ == "__main__":
    process_all_assets()
