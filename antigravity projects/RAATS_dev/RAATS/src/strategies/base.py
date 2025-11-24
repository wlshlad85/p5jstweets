"""Base Strategy Interface

Abstract base class that all strategies must implement.
"""
from abc import ABC, abstractmethod
import pandas as pd
from typing import Optional

from src.execution.signals import Signal, SignalType

class Strategy(ABC):
    """Abstract base class for trading strategies."""
    
    def __init__(self, name: str):
        """Initialize strategy.
        
        Args:
            name: Unique identifier for the strategy
        """
        self.name = name

    @abstractmethod
    def generate_signal(self, data: pd.DataFrame) -> Signal:
        """Generate a trading signal from market data.
        
        Args:
            data: DataFrame with OHLCV data (must have datetime index)
            
        Returns:
            Signal object
        """
        pass

    def _create_signal(
        self, 
        data: pd.DataFrame, 
        signal_type: SignalType, 
        strength: float = 1.0,
        metadata: Optional[dict] = None
    ) -> Signal:
        """Helper to create a Signal object from current data state.
        
        Args:
            data: Current market data (uses last bar)
            signal_type: Type of signal
            strength: Signal strength
            metadata: Optional metadata
            
        Returns:
            Signal object
        """
        last_bar = data.iloc[-1]
        timestamp = data.index[-1]
        
        # Try to infer symbol from data if possible, otherwise generic
        # In a real system, symbol might be passed in or stored in the class
        symbol = "UNKNOWN" 
        
        return Signal(
            timestamp=timestamp,
            symbol=symbol, # Strategies usually operate on a specific symbol context
            type=signal_type,
            strategy_name=self.name,
            strength=strength,
            price=last_bar['close'],
            metadata=metadata
        )
