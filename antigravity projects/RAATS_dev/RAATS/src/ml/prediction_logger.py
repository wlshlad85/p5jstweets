"""Prediction Logger for ML Regime Detector

Logs structured prediction data to CSV for monitoring and analysis.
Tracks timestamp, predicted regime, confidence, latency, and errors.
"""
import csv
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)

class PredictionLogger:
    """Log ML predictions to CSV file."""
    
    def __init__(self, log_file: str = "logs/predictions.csv"):
        """
        Initialize prediction logger.
        
        Args:
            log_file: Path to CSV log file
        """
        self.log_file = Path(log_file)
        
        # Create directory if needed
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize CSV with header if it doesn't exist
        if not self.log_file.exists():
            try:
                with open(self.log_file, 'w', newline='') as f:
                    writer = csv.writer(f)
                    writer.writerow([
                        'timestamp', 
                        'regime', 
                        'confidence',
                        'latency_ms', 
                        'error', 
                        'model_version'
                    ])
                logger.info(f"Initialized prediction log at {self.log_file}")
            except Exception as e:
                logger.error(f"Failed to initialize prediction log: {e}")
    
    def log_prediction(
        self, 
        regime: str, 
        confidence: float, 
        latency_ms: float, 
        error: Optional[str] = None,
        model_version: str = "1.0.0"
    ):
        """
        Log a single prediction event.
        
        Args:
            regime: Predicted regime string
            confidence: Prediction confidence (0.0-1.0)
            latency_ms: Inference latency in milliseconds
            error: Error message if prediction failed
            model_version: Version of the model used
        """
        try:
            with open(self.log_file, 'a', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([
                    datetime.now().isoformat(),
                    regime,
                    f"{confidence:.4f}",
                    f"{latency_ms:.2f}",
                    error or "",
                    model_version
                ])
        except Exception as e:
            # Don't crash the application if logging fails
            logger.error(f"Failed to log prediction: {e}")
