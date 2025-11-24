"""Trend Following Strategy

Captures sustained price movements using EMA crossovers.
"""
import pandas as pd
from src.strategies.base import Strategy
from src.execution.signals import Signal, SignalType
from src.features.indicators import calculate_ema

class TrendFollowingStrategy(Strategy):
    """Trend following strategy using EMA crossover."""
    
    def __init__(self, fast_period: int = 20, slow_period: int = 50):
        """Initialize strategy.
        
        Args:
            fast_period: Fast EMA period
            slow_period: Slow EMA period
        """
        super().__init__(name="TrendFollowing")
        self.fast_period = fast_period
        self.slow_period = slow_period
        
    def generate_signal(self, data: pd.DataFrame) -> Signal:
        """Generate signal based on EMA crossover.
        
        Logic:
        - Buy when Fast EMA > Slow EMA
        - Sell when Fast EMA < Slow EMA
        """
        # Need enough data
        if len(data) < self.slow_period:
            return self._create_signal(data, SignalType.HOLD, strength=0.0)
            
        # Calculate indicators
        ema_fast = calculate_ema(data, period=self.fast_period)
        ema_slow = calculate_ema(data, period=self.slow_period)
        
        current_fast = ema_fast.iloc[-1]
        current_slow = ema_slow.iloc[-1]
        
        # Determine signal
        if current_fast > current_slow:
            signal_type = SignalType.BUY
        elif current_fast < current_slow:
            signal_type = SignalType.SELL
        else:
            signal_type = SignalType.HOLD
            
        return self._create_signal(
            data, 
            signal_type, 
            strength=1.0,
            metadata={
                "ema_fast": current_fast, 
                "ema_slow": current_slow
            }
        )
