"""Preservation Strategy

Capital preservation strategy for noise regimes.
"""
import pandas as pd
from src.strategies.base import Strategy
from src.execution.signals import Signal, SignalType

class PreservationStrategy(Strategy):
    """Preservation strategy (Cash)."""
    
    def __init__(self):
        super().__init__(name="Preservation")
        
    def generate_signal(self, data: pd.DataFrame) -> Signal:
        """Generate signal.
        
        Logic:
        - Always EXIT/HOLD (Cash)
        """
        return self._create_signal(
            data, 
            SignalType.EXIT, 
            strength=0.0,
            metadata={"reason": "Noise Regime - Capital Preservation"}
        )
