"""Mean Reversion Strategy

Captures overextended price movements using RSI and Bollinger Bands.
"""
import pandas as pd
from src.strategies.base import Strategy
from src.execution.signals import Signal, SignalType
from src.features.indicators import calculate_rsi, calculate_bollinger_bands

class MeanReversionStrategy(Strategy):
    """Mean reversion strategy using RSI and Bollinger Bands."""
    
    def __init__(self, rsi_period: int = 14, bb_period: int = 20, bb_std: float = 2.0):
        """Initialize strategy.
        
        Args:
            rsi_period: RSI lookback period
            bb_period: Bollinger Bands period
            bb_std: Bollinger Bands standard deviations
        """
        super().__init__(name="MeanReversion")
        self.rsi_period = rsi_period
        self.bb_period = bb_period
        self.bb_std = bb_std
        
    def generate_signal(self, data: pd.DataFrame) -> Signal:
        """Generate signal based on RSI and BB.
        
        Logic:
        - Buy when RSI < 30 AND Price < Lower Band
        - Sell when RSI > 70 AND Price > Upper Band
        - Exit when RSI returns to neutral (40-60)
        """
        if len(data) < max(self.rsi_period, self.bb_period):
            return self._create_signal(data, SignalType.HOLD, strength=0.0)
            
        # Calculate indicators
        rsi = calculate_rsi(data, period=self.rsi_period)
        bb = calculate_bollinger_bands(data, period=self.bb_period, num_std=self.bb_std)
        
        current_rsi = rsi.iloc[-1]
        current_price = data['close'].iloc[-1]
        lower_band = bb['bb_lower'].iloc[-1]
        upper_band = bb['bb_upper'].iloc[-1]
        
        signal_type = SignalType.HOLD
        
        # Entry Logic
        if current_rsi < 30 and current_price < lower_band:
            signal_type = SignalType.BUY
        elif current_rsi > 70 and current_price > upper_band:
            signal_type = SignalType.SELL
            
        # Exit Logic (simple version: cross mid-point or neutral RSI)
        # For MVP, we'll stick to entry signals or HOLD. 
        # A real system would manage state (position) to know when to exit.
        # Here we assume the engine handles state or we just emit "Buy" until condition clears.
        
        return self._create_signal(
            data, 
            signal_type, 
            strength=1.0,
            metadata={
                "rsi": current_rsi,
                "bb_lower": lower_band,
                "bb_upper": upper_band
            }
        )
