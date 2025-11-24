"""Regime Detection Exam

Generates synthetic data targeting specific regimes and verifies
if the RegimeDetector classifies them correctly.
"""
import pandas as pd
import numpy as np
import logging
from typing import List, Tuple
from src.features.regime import RegimeDetector, RegimeState, MarketFeatures
from src.features.hurst import calculate_hurst_exponent
from src.features.indicators import calculate_adx, calculate_volatility_ratio

# Configure simple logging
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger("Exam")

def generate_data(
    regime_target: RegimeState, 
    n: int = 500
) -> pd.DataFrame:
    """Generate synthetic data targeting a specific regime."""
    dates = pd.date_range('2023-01-01', periods=n, freq='1h', tz='UTC')
    
    # Base parameters
    trend_slope = 0.0
    noise_scale = 1.0
    vol_shock = False
    
    if regime_target == RegimeState.QUIET_TREND:
        # High Hurst (>0.6), High ADX (>25), Low Vol (<1.2)
        # Strong, smooth trend. 
        # To get High Hurst, we need persistence. 
        # A simple random walk with drift often yields H ~ 0.5.
        # We need to reduce mean reversion in noise.
        trend_slope = 1.0  # Stronger trend
        noise_scale = 0.5  # Low noise
        
    elif regime_target == RegimeState.VOLATILE_TREND:
        # High Hurst (>0.6), High ADX (>25), High Vol (>1.2)
        trend_slope = 1.5 # Very strong trend to overcome noise
        noise_scale = 3.0 # High noise
        
    elif regime_target == RegimeState.QUIET_RANGE:
        # Low Hurst (<0.4), Low ADX (<20), Low Vol (<1.0)
        # Pure Mean Reversion (Ornstein-Uhlenbeck)
        trend_slope = 0.0
        noise_scale = 0.5
        
    elif regime_target == RegimeState.NOISE:
        # Random walk
        trend_slope = 0.0
        noise_scale = 1.5
    
    # Generate Price
    if regime_target == RegimeState.QUIET_RANGE:
        # Mean reversion: Ornstein-Uhlenbeck process
        # dx = theta * (mu - x) * dt + sigma * dW
        price = np.zeros(n)
        price[0] = 100
        mu = 100
        theta = 0.1 # Mean reversion speed
        sigma = noise_scale
        for t in range(1, n):
            price[t] = price[t-1] + theta * (mu - price[t-1]) + np.random.randn() * sigma
            
    elif regime_target in [RegimeState.QUIET_TREND, RegimeState.VOLATILE_TREND]:
        # Trend + Noise
        # To boost Hurst, we can smooth the noise or add momentum
        price = np.zeros(n)
        price[0] = 100
        momentum = 0
        for t in range(1, n):
            # Simple momentum to create persistence (High Hurst)
            noise = np.random.randn() * noise_scale
            momentum = 0.8 * momentum + 0.2 * noise # Correlated noise
            price[t] = price[t-1] + trend_slope + momentum
            
    else: # NOISE
        # Random Walk
        price = 100 + np.cumsum(np.random.randn(n) * noise_scale)

    # Create DataFrame
    df = pd.DataFrame({
        'open': price - 0.1,
        'high': price + 0.2,
        'low': price - 0.2,
        'close': price,
        'volume': 1000.0
    }, index=dates)
    
    # Ensure float64
    for col in df.columns:
        df[col] = df[col].astype('float64')
        
    return df

def run_test_case(
    case_id: int, 
    target_regime: RegimeState, 
    detector: RegimeDetector
) -> bool:
    """Run a single test case."""
    logger.info(f"\nTest Case #{case_id}: Target = {target_regime.value}")
    
    # Generate Data
    df = generate_data(target_regime, n=600) # 300 warm-up + 300 eval
    
    # Reset Detector
    detector.reset()
    
    # Feed data
    detected_regime = RegimeState.NOISE
    final_features = None
    
    for i in range(300, len(df)):
        window_data = df.iloc[i-300:i+1] # 300 bar window
        
        # Calculate Features (Simplified for exam speed)
        hurst = calculate_hurst_exponent(window_data['close'].values)
        adx = calculate_adx(window_data, period=14).iloc[-1]
        vol_ratio = calculate_volatility_ratio(window_data).iloc[-1]
        
        features = MarketFeatures(hurst=hurst, adx=adx, vol_ratio=vol_ratio)
        detected_regime = detector.update(features)
        final_features = features
        
    # Evaluate
    logger.info(f"  Final Features: H={final_features.hurst:.2f}, ADX={final_features.adx:.1f}, Vol={final_features.vol_ratio:.2f}")
    logger.info(f"  Detected: {detected_regime.value}")
    
    if detected_regime == target_regime:
        logger.info("  Result: PASS ✅")
        return True
    else:
        logger.info("  Result: FAIL ❌")
        return False

def main():
    logger.info("Starting Regime Detection Exam...")
    detector = RegimeDetector(warm_up_bars=300)
    
    test_cases = [
        RegimeState.QUIET_TREND,
        RegimeState.VOLATILE_TREND,
        RegimeState.QUIET_RANGE,
        RegimeState.NOISE,
        RegimeState.QUIET_TREND, # Repeat to verify consistency
        RegimeState.QUIET_RANGE,
        RegimeState.VOLATILE_TREND,
        RegimeState.NOISE,
        RegimeState.QUIET_TREND,
        RegimeState.QUIET_RANGE
    ]
    
    score = 0
    for i, target in enumerate(test_cases):
        if run_test_case(i+1, target, detector):
            score += 1
            
    logger.info(f"\nExam Complete. Score: {score}/{len(test_cases)}")
    if score == len(test_cases):
        logger.info("Perfect Score! System is well-calibrated.")
    elif score >= 7:
        logger.info("Passing Score. System is mostly correct.")
    else:
        logger.info("Failing Score. System needs calibration.")

if __name__ == "__main__":
    main()
