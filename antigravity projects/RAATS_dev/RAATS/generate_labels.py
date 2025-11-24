#!/usr/bin/env python
"""Generate bootstrap labels using rule-based RegimeDetector - Phase 1 Day 2"""
import pandas as pd
import numpy as np
from pathlib import Path
from dataclasses import dataclass
from src.features.regime import RegimeDetector, RegimeState

@dataclass
class MarketFeatures:
    """Market features for regime detection"""
    hurst: float
    adx: float
    vol_ratio: float

def generate_labels_for_asset(asset: str) -> pd.DataFrame:
    """Generate regime labels for one asset"""
    print(f"\nGenerating labels for {asset}...")
    
    # Load data and features
    data_file = Path(f"data/{asset}/ohlcv_hourly.parquet")
    features_file = Path(f"data/{asset}/features.h5")
    
    df = pd.read_parquet(data_file)
    features = pd.read_hdf(features_file, key='features')
    
    print(f"  Loaded {len(df)} bars")
    
    # Initialize detector with original HOURLY thresholds
    # Now that we have hourly data, these should work as intended
    detector = RegimeDetector(
        hurst_trend=0.550,
        hurst_range=0.500,
        adx_trend_entry=34.2,
        adx_trend_exit=25.1,
        vol_high=1.114,
        vol_low=0.966
    )
    
    # Generate labels
    labels = []
    for i in range(len(df)):
        if i < 300:  # Warm-up period
            labels.append(RegimeState.NOISE.value)
            continue
        
        # Create MarketFeatures using our computed features
        market_features = MarketFeatures(
            hurst=features.iloc[i]['hurst_300'],
            adx=features.iloc[i]['adx_14'],
            vol_ratio=features.iloc[i]['vol_ratio']
        )
        
        # Get regime
        regime = detector.update(market_features)
        labels.append(regime.value)
    
    # Create DataFrame
    result = pd.DataFrame({
        'timestamp': df.index,
        'regime': labels,
        'asset': asset
    })
    
    # Stats
    label_counts = pd.Series(labels).value_counts()
    print(f"  Label distribution:")
    for regime_val, count in label_counts.items():
        pct = count / len(labels) * 100
        print(f"    {regime_val}: {count} ({pct:.1f}%)")
    
    return result

def main():
    """Generate labels for all assets"""
    print("Phase 1 Day 2-3: Bootstrap Label Generation")
    print("-" * 60)
    
    assets = ['BTC_USD', 'ETH_USD', 'SPY']
    all_labels = []
    
    for asset in assets:
        labels = generate_labels_for_asset(asset)
        all_labels.append(labels)
    
    # Combine
    combined = pd.concat(all_labels, ignore_index=True)
    
    # Save
    output_file = Path("data/labels_bootstrap_v1.csv")
    combined.to_csv(output_file, index=False)
    print(f"\n[SUCCESS] Saved {len(combined)} labels to {output_file}")
    
    # Overall stats
    print("\nOverall distribution:")
    overall_counts = combined['regime'].value_counts()
    for regime, count in overall_counts.items():
        pct = count / len(combined) * 100
        print(f"  {regime}: {count} ({pct:.1f}%)")
    
    print("\n" + "-" * 60)

if __name__ == "__main__":
    main()
