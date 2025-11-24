"""Trading Engine

Orchestrates the data pipeline, regime detection, and strategy execution.
"""
import logging
import pandas as pd
from typing import Dict, Optional

from src.features.regime import RegimeDetector, RegimeState, MarketFeatures
from src.features.hurst import calculate_hurst_exponent
from src.features.indicators import calculate_adx, calculate_volatility_ratio, calculate_atr
from src.strategies.base import Strategy
from src.strategies.trend import TrendFollowingStrategy
from src.strategies.mean_reversion import MeanReversionStrategy
from src.strategies.preservation import PreservationStrategy
from src.execution.signals import Signal, SignalType
from src.risk.sizing import calculate_position_size

class TradingEngine:
    """Main trading engine."""
    
    def __init__(self, warm_up_bars: int = 300, account_balance: float = 10000.0, use_ml: bool = False):
        """Initialize engine.
        
        Args:
            warm_up_bars: Number of bars required for regime detection
            account_balance: Initial account balance for sizing
            use_ml: If True, use ML regime detector instead of rule-based
        """
        # Initialize regime detector based on mode
        if use_ml:
            from src.ml.ml_regime_detector import MLRegimeDetector
            self.regime_detector = MLRegimeDetector(warm_up_bars=warm_up_bars)
            self.logger = logging.getLogger("RAATS.Engine")
            self.logger.info("Initialized TradingEngine with ML regime detector")
        else:
            self.regime_detector = RegimeDetector(warm_up_bars=warm_up_bars)
            self.logger = logging.getLogger("RAATS.Engine")
        
        self.account_balance = account_balance
        self.use_ml = use_ml
        
        # Initialize strategies
        self.strategies: Dict[RegimeState, Strategy] = {
            RegimeState.QUIET_TREND: TrendFollowingStrategy(),
            RegimeState.VOLATILE_TREND: TrendFollowingStrategy(), # Could use defensive params
            RegimeState.QUIET_RANGE: MeanReversionStrategy(),
            RegimeState.NOISE: PreservationStrategy()
        }
        
    def process_bar(self, data: pd.DataFrame) -> Optional[Signal]:
        """Process a new bar of data and generate a signal.
        
        Args:
            data: OHLCV data up to current bar
            
        Returns:
            Signal if generated, else None
        """
        if len(data) < self.regime_detector.warm_up_bars:
            return None
            
        # 1. Calculate Features
        # Optimization: Only calculate needed window
        window_size = 300
        window_data = data.iloc[-window_size:]
        
        hurst = calculate_hurst_exponent(window_data['close'].values, window=min(len(window_data), 300))
        adx = calculate_adx(window_data, period=14).iloc[-1]
        vol_ratio = calculate_volatility_ratio(window_data).iloc[-1]
        
        features = MarketFeatures(hurst=hurst, adx=adx, vol_ratio=vol_ratio)
        
        # 2. Detect Regime
        # Pass OHLCV data for ML detector (rule-based will ignore it)
        regime = self.regime_detector.update(ohlcv_data=window_data, features=features)
        
        # 3. Select Strategy
        strategy = self.strategies[regime]
        
        # 4. Generate Signal
        signal = strategy.generate_signal(data)
        
        # 5. Apply Risk Management (Sizing)
        if signal.type in [SignalType.BUY, SignalType.SELL]:
            atr = calculate_atr(window_data, period=14).iloc[-1]
            
            # Risk 1% per trade
            size = calculate_position_size(
                account_balance=self.account_balance,
                risk_per_trade=0.01,
                atr_value=atr,
                atr_multiplier=2.0
            )
            
            # Update signal metadata with sizing info
            if signal.metadata is None:
                signal.metadata = {}
            signal.metadata['position_size'] = size
            signal.metadata['atr'] = atr
            
            self.logger.info(f"Signal Generated: {signal.type.value} | Regime: {regime.value} | Size: {size:.4f}")
        
        # Attach regime info to signal metadata
        if signal.metadata is None:
            signal.metadata = {}
        signal.metadata['regime'] = regime.value
        
        return signal
