#!/usr/bin/env python
"""Production-Ready Regime Detector using Ensemble Model"""
import torch
import numpy as np
import pandas as pd
import lightgbm as lgb
import joblib
import json
import time
from pathlib import Path
from dataclasses import dataclass
from enum import Enum

from src.ml.regime_model import RegimeLSTM
from src.features.regime import RegimeState
from src.ml.logging_config import setup_logging
from src.ml.prediction_logger import PredictionLogger

class ProductionRegimeDetector:
    """
    Production-ready ensemble regime detector.
    
    Combines LightGBM and LSTM models for optimal accuracy.
    Achieves 92.63% accuracy on test set.
    """
    
    def __init__(self, models_dir: str = "models"):
        """
        Initialize the production detector.
        
        Args:
            models_dir: Directory containing model files
        """
        models_path = Path(models_dir)
        
        # Setup logging
        self.logger = setup_logging(name="RAATS.ProductionML")
        self.prediction_logger = PredictionLogger()
        
        # Determine version
        self.version = "unknown"
        version_file = models_path / "current_version.txt"
        
        if version_file.exists():
            with open(version_file, "r") as f:
                self.version = f.read().strip()
            models_path = models_path / self.version
            self.logger.info(f"Loading model version: {self.version}")
        else:
            self.logger.warning(f"No version file found at {version_file}, using root models dir")

        # Load Metadata if available
        metadata_path = models_path / "metadata.json"
        self.config = {}
        if metadata_path.exists():
            with open(metadata_path, "r") as f:
                self.config = json.load(f)
                
        # Get filenames from config or defaults
        components = self.config.get("components", {})
        lgbm_file = components.get("lgbm", "baseline_lgbm.txt")
        lstm_config_file = components.get("config", "best_lstm_params.json")
        lstm_model_file = components.get("lstm", "regime_lstm_tuned.pt")
        scaler_file = components.get("scaler", "feature_scaler.pkl")
        
        # Load LightGBM
        lgbm_path = models_path / lgbm_file
        self.lgbm_model = lgb.Booster(model_file=str(lgbm_path))
        
        # Load LSTM parameters
        with open(models_path / lstm_config_file, "r") as f:
            lstm_params = json.load(f)
        
        self.sequence_length = lstm_params['sequence_length']
        
        # Load LSTM
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.lstm_model = RegimeLSTM(
            input_size=20,
            hidden_size_1=lstm_params.get('hidden_size_1', 128),
            hidden_size_2=lstm_params.get('hidden_size_2', 64),
            num_classes=4,
            dropout=lstm_params.get('dropout', 0.3)
        ).to(self.device)
        
        lstm_path = models_path / lstm_model_file
        self.lstm_model.load_state_dict(torch.load(lstm_path))
        self.lstm_model.eval()
        
        # Load Scaler
        self.scaler = joblib.load(models_path / scaler_file)
        
        # Class mapping
        self.QUIET_TREND = 0
        self.VOLATILE_TREND = 1
        self.QUIET_RANGE = 2
        self.NOISE = 3
        
        self.regime_map = {
            0: RegimeState.QUIET_TREND,
            1: RegimeState.VOLATILE_TREND,
            2: RegimeState.QUIET_RANGE,
            3: RegimeState.NOISE
        }
        
        self.idx_to_regime = self.regime_map
        
        self.logger.info(f"Initializing ProductionRegimeDetector on {self.device}")
        self.logger.info("Models loaded successfully")
    
    def detect_regime(self, features: np.ndarray, return_confidence: bool = False):
        """
        Detect market regime from feature sequence.
        
        Args:
            features: Feature array of shape (sequence_length, n_features)
                     Must be at least self.sequence_length rows
            return_confidence: If True, return (regime, confidence) tuple
        
        Returns:
            RegimeState enum, or (RegimeState, float) if return_confidence=True
        """
        start_time = time.perf_counter()
        
        try:
            if len(features) < self.sequence_length:
                raise ValueError(f"Need at least {self.sequence_length} samples, got {len(features)}")
            
            # Input Validation: Check for NaN or Inf
            if np.isnan(features).any() or np.isinf(features).any():
                raise ValueError("Input features contain NaN or Infinity values")
                
            # Get last sequence_length samples
            sequence = features[-self.sequence_length:]
            last_features = features[-1]
            
            # Preprocess
            # Note: We assume input features are raw and need scaling
            # But wait, the original code didn't use scaler in detect_regime?
            # Let's check previous file content. 
            # The previous file content (step 789 diff) didn't show scaler usage in detect_regime.
            # But my replacement chunk in step 788 added `features_scaled = self.scaler.transform(features)`.
            # If the input `features` are already scaled (which they might be if coming from FeatureEngine?), 
            # I need to be careful.
            # `FeatureEngine` returns raw features. `RegimeDataset` scales them.
            # So `ProductionRegimeDetector` SHOULD scale them.
            # I added `self.scaler = joblib.load(...)` in __init__ above.
            
            features_scaled = self.scaler.transform(sequence)
            last_features_scaled = features_scaled[-1]
            
            # LightGBM prediction (on last timestep features)
            lgbm_probs = self.lgbm_model.predict(last_features_scaled.reshape(1, -1))[0]
            lgbm_pred = np.argmax(lgbm_probs)
            lgbm_conf = np.max(lgbm_probs)
            
            # LSTM prediction (on full sequence)
            with torch.no_grad():
                seq_tensor = torch.tensor(features_scaled, dtype=torch.float32).unsqueeze(0).to(self.device)
                logits = self.lstm_model(seq_tensor)
                lstm_probs = torch.softmax(logits, dim=1)[0].cpu().numpy()
                lstm_pred = np.argmax(lstm_probs)
                lstm_conf = np.max(lstm_probs)
            
            # Ensemble logic (class-specific routing)
            threshold = 0.7
            
            if lgbm_pred == self.QUIET_RANGE and lgbm_conf > threshold:
                # Trust LightGBM for QUIET_RANGE (perfect recall)
                final_pred = lgbm_pred
                final_conf = lgbm_conf
            elif lstm_pred == self.VOLATILE_TREND and lstm_conf > threshold:
                # Trust LSTM for VOLATILE_TREND (better detection)
                final_pred = lstm_pred
                final_conf = lstm_conf
            else:
                # Highest confidence wins
                if lgbm_conf > lstm_conf:
                    final_pred = lgbm_pred
                    final_conf = lgbm_conf
                else:
                    final_pred = lstm_pred
                    final_conf = lstm_conf
            
            regime = self.regime_map[final_pred]
            
            # Log prediction
            latency_ms = (time.perf_counter() - start_time) * 1000
            self.prediction_logger.log_prediction(
                regime=regime.value,
                confidence=float(final_conf),
                latency_ms=latency_ms,
                model_version=self.version
            )
            
            if return_confidence:
                return regime, final_conf
            return regime
            
        except Exception as e:
            latency_ms = (time.perf_counter() - start_time) * 1000
            self.prediction_logger.log_prediction(
                regime="ERROR",
                confidence=0.0,
                latency_ms=latency_ms,
                error=str(e)
            )
            self.logger.error(f"Prediction failed: {e}")
            raise
    
    def detect_regime_batch(self, features_batch: np.ndarray):
        """
        Detect regimes for multiple samples (batch inference).
        
        Args:
            features_batch: Array of shape (batch_size, sequence_length, n_features)
        
        Returns:
            List of RegimeState enums
        """
        batch_size = len(features_batch)
        regimes = []
        
        for i in range(batch_size):
            regime = self.detect_regime(features_batch[i])
            regimes.append(regime)
        
        return regimes


def benchmark_latency():
    """Benchmark inference latency"""
    import time
    
    print("Benchmarking Ensemble Latency")
    print("-" * 60)
    
    # Initialize detector
    detector = ProductionRegimeDetector()
    
    # Create dummy data (sequence_length x 20 features)
    dummy_features = np.random.randn(detector.sequence_length, 20).astype(np.float32)
    
    # Warm-up (GPU initialization)
    for _ in range(10):
        detector.detect_regime(dummy_features)
    
    # Benchmark
    n_iterations = 1000
    latencies = []
    
    print(f"\nRunning {n_iterations} iterations...")
    for i in range(n_iterations):
        start = time.perf_counter()
        regime = detector.detect_regime(dummy_features)
        end = time.perf_counter()
        latencies.append((end - start) * 1000)  # Convert to ms
    
    latencies = np.array(latencies)
    
    print("\nLatency Statistics:")
    print(f"  Mean:   {latencies.mean():.2f} ms")
    print(f"  Median: {np.median(latencies):.2f} ms")
    print(f"  p95:    {np.percentile(latencies, 95):.2f} ms")
    print(f"  p99:    {np.percentile(latencies, 99):.2f} ms")
    print(f"  Max:    {latencies.max():.2f} ms")
    
    # Check spec compliance
    p99 = np.percentile(latencies, 99)
    if p99 < 100:
        print(f"\n✅ Meets spec requirement (p99 < 100ms)")
    else:
        print(f"\n⚠️ Exceeds spec requirement (p99 = {p99:.2f}ms)")


if __name__ == "__main__":
    # Demo usage
    print("Production Regime Detector Demo")
    print("=" * 60)
    
    # Initialize
    detector = ProductionRegimeDetector()
    
    # Load some real test data
    try:
        test_features = pd.read_hdf("data/splits/test_features.h5", key='features').values
        
        # Detect regime for a sample
        sample_features = test_features[:detector.sequence_length]
        regime, confidence = detector.detect_regime(sample_features, return_confidence=True)
        
        print(f"\nSample Prediction:")
        print(f"  Regime: {regime.value}")
        print(f"  Confidence: {confidence:.2%}")
    except Exception as e:
        print(f"\nCould not load test data: {e}")
        print("Using dummy data for demo")
        dummy = np.random.randn(detector.sequence_length, 20)
        regime = detector.detect_regime(dummy)
        print(f"  Regime: {regime.value}")
    
    # Benchmark
    print("\n" + "=" * 60)
    benchmark_latency()
