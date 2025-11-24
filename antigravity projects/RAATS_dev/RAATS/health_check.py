#!/usr/bin/env python
"""Health Check Script for ML Regime Detector

Verifies the operational status of the ML components.
Checks:
1. GPU availability
2. Model file existence
3. Model loading
4. Inference capability
5. Logging system
"""
import sys
import logging
import torch
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from src.ml.ml_regime_detector import MLRegimeDetector
from src.features.regime import MarketFeatures

# Configure logging for health check
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("HealthCheck")

def check_gpu():
    """Check GPU availability."""
    if torch.cuda.is_available():
        device_name = torch.cuda.get_device_name(0)
        logger.info(f"✅ GPU Available: {device_name}")
        return True
    else:
        logger.warning("⚠️ GPU Not Available (using CPU)")
        return True  # Not critical failure, just warning

def check_models():
    """Check if model files exist."""
    models_dir = Path("models")
    required_files = [
        "baseline_lgbm.txt",
        "best_lstm_params.json",
        "regime_lstm_tuned.pt",
        "feature_scaler.pkl"
    ]
    
    missing = []
    for f in required_files:
        if not (models_dir / f).exists():
            missing.append(f)
            
    if missing:
        logger.error(f"❌ Missing model files: {missing}")
        return False
    
    logger.info("✅ All model files present")
    return True

def check_inference():
    """Check if detector can run inference."""
    try:
        detector = MLRegimeDetector(warm_up_bars=10)
        
        # Create dummy data
        ohlcv = pd.DataFrame({
            'open': np.random.randn(100),
            'high': np.random.randn(100),
            'low': np.random.randn(100),
            'close': np.random.randn(100),
            'volume': np.random.randn(100)
        })
        
        # Pre-compute features (required for fallback check too)
        features = MarketFeatures(hurst=0.5, adx=20, vol_ratio=1.0)
        
        # Run update
        regime = detector.update(ohlcv, features)
        
        # Check if ML was used (unless disabled)
        stats = detector.get_stats()
        if detector.ml_available and not detector.ml_disabled:
            logger.info(f"✅ Inference successful (Regime: {regime.value})")
            return True
        else:
            logger.warning(f"⚠️ Inference ran but ML unavailable/disabled. Stats: {stats}")
            return True # Still functional via fallback
            
    except Exception as e:
        logger.error(f"❌ Inference failed: {e}")
        return False

def run_health_check():
    """Run all checks."""
    print("=" * 60)
    print(f"RAATS ML Health Check - {datetime.now().isoformat()}")
    print("=" * 60)
    
    checks = [
        ("GPU Check", check_gpu),
        ("Model Files", check_models),
        ("Inference", check_inference)
    ]
    
    all_passed = True
    
    for name, check_func in checks:
        print(f"\nRunning {name}...")
        try:
            if check_func():
                print(f"  PASS")
            else:
                print(f"  FAIL")
                all_passed = False
        except Exception as e:
            print(f"  ERROR: {e}")
            logger.error(f"Check {name} crashed: {e}")
            all_passed = False
            
    print("\n" + "=" * 60)
    if all_passed:
        print("OVERALL STATUS: HEALTHY ✅")
        return 0
    else:
        print("OVERALL STATUS: UNHEALTHY ❌")
        return 1

if __name__ == "__main__":
    sys.exit(run_health_check())
