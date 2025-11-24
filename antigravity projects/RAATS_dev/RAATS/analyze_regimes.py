"""Analyze Regimes in Real Market Data

Studies feature distributions to understand real market behavior.
"""
import pandas as pd
import numpy as np
import logging
from pathlib import Path
from src.data.loader import OHLCVLoader
from src.features.hurst import calculate_hurst_exponent
from src.features.indicators import calculate_adx, calculate_volatility_ratio

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger("RegimeAnalysis")

def analyze_asset(symbol: str, start: str, end: str):
    """Analyze regime features for a single asset."""
    logger.info(f"\nAnalyzing {symbol}...")
    
    # Load Data
    loader = OHLCVLoader("data")
    df = loader.load(symbol, start, end)
    
    if df is None or len(df) < 300:
        logger.error(f"  Insufficient data for {symbol}")
        return None
    
    # Calculate Features over rolling windows
    window_size = 300
    results = []
    
    for i in range(window_size, len(df), 100):  # Every 100 bars
        window = df.iloc[i-window_size:i]
        
        hurst = calculate_hurst_exponent(window['close'].values)
        adx = calculate_adx(window, period=14).iloc[-1]
        vol_ratio = calculate_volatility_ratio(window).iloc[-1]
        
        results.append({
            'timestamp': df.index[i],
            'hurst': hurst,
            'adx': adx,
            'vol_ratio': vol_ratio
        })
    
    features_df = pd.DataFrame(results)
    
    # Statistics
    logger.info(f"  Hurst Stats:")
    logger.info(f"    Mean: {features_df['hurst'].mean():.2f}")
    logger.info(f"    Median: {features_df['hurst'].median():.2f}")
    logger.info(f"    Min: {features_df['hurst'].min():.2f}")
    logger.info(f"    Max: {features_df['hurst'].max():.2f}")
    logger.info(f"    25th %ile: {features_df['hurst'].quantile(0.25):.2f}")
    logger.info(f"    75th %ile: {features_df['hurst'].quantile(0.75):.2f}")
    
    logger.info(f"  ADX Stats:")
    logger.info(f"    Mean: {features_df['adx'].mean():.1f}")
    logger.info(f"    Median: {features_df['adx'].median():.1f}")
    logger.info(f"    25th %ile: {features_df['adx'].quantile(0.25):.1f}")
    logger.info(f"    75th %ile: {features_df['adx'].quantile(0.75):.1f}")
    
    logger.info(f"  Vol Ratio Stats:")
    logger.info(f"    Mean: {features_df['vol_ratio'].mean():.2f}")
    logger.info(f"    Median: {features_df['vol_ratio'].median():.2f}")
    
    # Current Thresholds Analysis
    logger.info(f"\n  Current Threshold Analysis:")
    logger.info(f"    Hurst > 0.6: {(features_df['hurst'] > 0.6).sum()} / {len(features_df)} ({(features_df['hurst'] > 0.6).mean()*100:.1f}%)")
    logger.info(f"    Hurst < 0.4: {(features_df['hurst'] < 0.4).sum()} / {len(features_df)} ({(features_df['hurst'] < 0.4).mean()*100:.1f}%)")
    logger.info(f"    ADX > 25: {(features_df['adx'] > 25).sum()} / {len(features_df)} ({(features_df['adx'] > 25).mean()*100:.1f}%)")
    logger.info(f"    ADX < 20: {(features_df['adx'] < 20).sum()} / {len(features_df)} ({(features_df['adx'] < 20).mean()*100:.1f}%)")
    
    return features_df

def main():
    """Analyze regime features across multiple assets."""
    logger.info("Starting Regime Feature Analysis...")
    
    assets = [
        ("BTC-USD", "2021-01-01", "2024-01-01"),
        ("ETH-USD", "2021-01-01", "2024-01-01"),
        ("SPY", "2021-01-01", "2024-01-01"),
    ]
    
    all_features = []
    
    for symbol, start, end in assets:
        features = analyze_asset(symbol, start, end)
        if features is not None:
            features['asset'] = symbol
            all_features.append(features)
    
    if all_features:
        # Combined Analysis
        combined = pd.concat(all_features, ignore_index=True)
        
        logger.info("\n" + "="*60)
        logger.info("COMBINED ANALYSIS (All Assets)")
        logger.info("="*60)
        logger.info(f"Total Windows: {len(combined)}")
        logger.info(f"\nHurst Distribution:")
        logger.info(f"  Mean: {combined['hurst'].mean():.2f}")
        logger.info(f"  Median: {combined['hurst'].median():.2f}")
        logger.info(f"  Std: {combined['hurst'].std():.2f}")
        logger.info(f"  10th %ile: {combined['hurst'].quantile(0.10):.2f}")
        logger.info(f"  90th %ile: {combined['hurst'].quantile(0.90):.2f}")
        
        logger.info(f"\nRecommended Thresholds:")
        logger.info(f"  Hurst Trend (80th %ile): {combined['hurst'].quantile(0.80):.2f}")
        logger.info(f"  Hurst Range (20th %ile): {combined['hurst'].quantile(0.20):.2f}")
        logger.info(f"  ADX Trend (70th %ile): {combined['adx'].quantile(0.70):.1f}")
        logger.info(f"  ADX Range (30th %ile): {combined['adx'].quantile(0.30):.1f}")
        
        # Save
        combined.to_csv("regime_features_analysis.csv", index=False)
        logger.info(f"\n✓ Analysis saved to regime_features_analysis.csv")

if __name__ == "__main__":
    main()
