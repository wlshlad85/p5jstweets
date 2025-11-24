#!/usr/bin/env python
"""Analyze feature distributions to calibrate thresholds for daily data"""
import pandas as pd
import numpy as np
from pathlib import Path

def analyze_features():
    """Analyze Hurst, ADX, Vol distributions to find appropriate thresholds"""
    print("Analyzing Feature Distributions for Daily Data")
    print("-" * 60)
    
    all_features = []
    for asset in ['BTC_USD', 'ETH_USD', 'SPY']:
        features = pd.read_hdf(f"data/{asset}/features.h5", key='features')
        # Remove NaN rows
        features = features.dropna()
        all_features.append(features)
    
    combined = pd.concat(all_features, ignore_index=True)
    print(f"\nAnalyzing {len(combined)} valid feature vectors\n")
    
    # Key features for regime detection
    key_features = ['hurst_300', 'adx_14', 'vol_ratio']
    
    for feat in key_features:
        print(f"{feat}:")
        stats = combined[feat].describe(percentiles=[0.1, 0.25, 0.5, 0.75, 0.9])
        print(f"  Min:  {stats['min']:.3f}")
        print(f"  10%:  {stats['10%']:.3f}")
        print(f"  25%:  {stats['25%']:.3f}")
        print(f"  50%:  {stats['50%']:.3f}")
        print(f"  75%:  {stats['75%']:.3f}")
        print(f"  90%:  {stats['90%']:.3f}")
        print(f"  Max:  {stats['max']:.3f}")
        print()
    
    # Current thresholds (hourly-tuned)
    print("-" * 60)
    print("Current Thresholds (Hourly-Tuned):")
    print("  Hurst Trend: > 0.6")
    print("  Hurst Range: < 0.4")
    print("  ADX Trend Entry: > 25")
    print("  ADX Trend Exit: > 20")
    print("  Vol High: > 1.2")
    print("  Vol Low: < 1.0")
    
    # Proposed thresholds based on actual data
    hurst_median = combined['hurst_300'].median()
    hurst_75 = combined['hurst_300'].quantile(0.75)
    hurst_25 = combined['hurst_300'].quantile(0.25)
    
    adx_median = combined['adx_14'].median()
    adx_75 = combined['adx_14'].quantile(0.75)
    
    vol_median = combined['vol_ratio'].median()
    vol_75 = combined['vol_ratio'].quantile(0.75)
    vol_25 = combined['vol_ratio'].quantile(0.25)
    
    print("\nProposed Thresholds (Daily-Calibrated):")
    print(f"  Hurst Trend: > {hurst_75:.2f} (was 0.6)")
    print(f"  Hurst Range: < {hurst_25:.2f} (was 0.4)")
    print(f"  ADX Trend Entry: > {adx_75:.1f} (was 25)")
    print(f"  ADX Trend Exit: > {adx_median:.1f} (was 20)")
    print(f"  Vol High: > {vol_75:.2f} (was 1.2)")
    print(f"  Vol Low: < {vol_median:.2f} (was 1.0)")
    
    print("\n" + "-" * 60)
    print("Recommendation: Use 75th percentile for trend detection")
    print("This ensures ~25% of data classified as trending")
    print("-" * 60)
    
    return {
        'hurst_trend': hurst_75,
        'hurst_range': hurst_25,
        'adx_trend_entry': adx_75,
        'adx_trend_exit': adx_median,
        'vol_high': vol_75,
        'vol_low': vol_median
    }

if __name__ == "__main__":
    thresholds = analyze_features()
    
    print("\nNext step: Update RegimeDetector with these thresholds")
    print("Code to update:")
    print(f"""
detector = RegimeDetector(
    hurst_trend={thresholds['hurst_trend']:.3f},
    hurst_range={thresholds['hurst_range']:.3f},
    adx_trend_entry={thresholds['adx_trend_entry']:.1f},
    adx_trend_exit={thresholds['adx_trend_exit']:.1f},
    vol_high={thresholds['vol_high']:.3f},
    vol_low={thresholds['vol_low']:.3f}
)
    """)
