"""Regime Detection Engine with Hysteresis State Machine (T021-T024)

The core "brain" of RAATS - classifies market regimes for strategy selection.
"""
from enum import Enum
from dataclasses import dataclass
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class RegimeState(Enum):
    """Market regime states per FR-002."""
    QUIET_TREND = "QUIET_TREND"       # H>0.6 AND ADX>25 AND Vol<1.2
    VOLATILE_TREND = "VOLATILE_TREND"   # H>0.6 AND ADX>25 AND Vol>1.2
    QUIET_RANGE = "QUIET_RANGE"       # H<0.4 AND ADX<20 AND Vol<1.0
    NOISE = "NOISE"                   # (Vol>1.5 AND ADX<20) OR (0.4<H<0.6)


@dataclass
class MarketFeatures:
    """Market features for regime classification."""
    hurst: float          # Hurst Exponent (0-1)
    adx: float            # Average Directional Index (0-100)
    vol_ratio: float      # Volatility Ratio (ATR14/ATR100)


class RegimeDetector:
    """Detect market regimes with hysteresis to prevent flickering (FR-003)."""
    
    def __init__(
        self,
        hurst_trend: float = 0.6,
        hurst_range: float = 0.4,
        adx_trend_entry: float = 25,
        adx_trend_exit: float = 20,
        vol_high: float = 1.2,
        vol_low: float = 1.0,
        vol_noise: float = 1.5,
        warm_up_bars: int = 300
    ):
        """Initialize regime detector with thresholds.
        
        Args:
            hurst_trend: Hurst threshold for trending (default 0.6)
            hurst_range: Hurst threshold for mean-reversion (default 0.4)
            adx_trend_entry: ADX entry threshold for trend (default 25)
            adx_trend_exit: ADX exit threshold for trend (default 20)
            vol_high: Volatility threshold for "volatile" (default 1.2)
            vol_low: Volatility threshold for "quiet" (default 1.0)
            vol_noise: Volatility threshold for noise (default 1.5)
            warm_up_bars: Minimum bars before regime detection (FR-012: 300)
        """
        self.hurst_trend = hurst_trend
        self.hurst_range = hurst_range
        self.adx_trend_entry = adx_trend_entry
        self.adx_trend_exit = adx_trend_exit
        self.vol_high = vol_high
        self.vol_low = vol_low
        self.vol_noise = vol_noise
        self.warm_up_bars = warm_up_bars
        
        # State tracking
        self.current_state = RegimeState.NOISE
        self.previous_state: Optional[RegimeState] = None
        self.bar_count = 0
        self.logger = logging.getLogger("RAATS.Regime")
        
    def update(self, ohlcv_data: Optional['pd.DataFrame'] = None, features: Optional[MarketFeatures] = None) -> RegimeState:
        """Update regime based on current market features.
        
        Args:
            ohlcv_data: Optional OHLCV DataFrame (used by ML subclass, ignored here)
            features: MarketFeatures with hurst, adx, vol_ratio
            
        Returns:
            Current RegimeState
        """
        # Rule-based detector only uses features (ignores ohlcv_data)
        if features is None:
            raise ValueError("RegimeDetector requires features parameter")
        
        self.bar_count += 1
        
        # Log features for debugging
        self.logger.debug(f"Features: H={features.hurst:.2f}, ADX={features.adx:.1f}, Vol={features.vol_ratio:.2f}")
        
        # FR-012: NOISE during warm-up period
        if self.bar_count < self.warm_up_bars:
            return RegimeState.NOISE
        
        # Save previous state for logging
        self.previous_state = self.current_state
        
        # Classify regime
        new_state = self._classify_regime(features)
        
        # Apply hysteresis (FR-003)
        new_state = self._apply_hysteresis(new_state, features)
        
        # Log regime changes
        if new_state != self.current_state:
            self._log_regime_change(new_state, features)
            self.current_state = new_state
        
        return self.current_state

    def _classify_regime(self, features: MarketFeatures) -> RegimeState:
        """Classify regime based on Logic Table (FR-001)."""
        h = features.hurst
        adx = features.adx
        vol = features.vol_ratio
        
        # 1. QUIET TREND: H>0.6 AND ADX>25 AND Vol<1.2
        if h > self.hurst_trend and adx > self.adx_trend_entry and vol < self.vol_high:
            return RegimeState.QUIET_TREND
        
        # 2. VOLATILE TREND: H>0.6 AND ADX>25 AND Vol>1.2
        if h > self.hurst_trend and adx > self.adx_trend_entry and vol >= self.vol_high:
            return RegimeState.VOLATILE_TREND
        
        # 3. QUIET RANGE: H<0.4 AND ADX<20 AND Vol<1.0
        if h < self.hurst_range and adx < self.adx_trend_exit and vol < self.vol_low:
            return RegimeState.QUIET_RANGE
        
        # 4. NOISE: (Vol>1.5 AND ADX<20) OR (0.4<H<0.6)
        if (vol > self.vol_noise and adx < self.adx_trend_exit) or \
           (self.hurst_range <= h <= self.hurst_trend):
            return RegimeState.NOISE
        
        # Default to NOISE if no clear regime
        return RegimeState.NOISE
    
    def _apply_hysteresis(
        self,
        new_state: RegimeState,
        features: MarketFeatures
    ) -> RegimeState:
        """Apply hysteresis to prevent state flickering (FR-003).
        
        Hysteresis rules:
        - Enter trend at ADX > 25
        - Exit trend at ADX < 20 (5-point hysteresis band)
        """
        # If currently in any TREND state
        if self.current_state in [RegimeState.QUIET_TREND, RegimeState.VOLATILE_TREND]:
            # Stay in trend if ADX still above exit threshold
            if features.adx >= self.adx_trend_exit:
                # Only allow transition between trend types, not out of trend
                if new_state in [RegimeState.QUIET_TREND, RegimeState.VOLATILE_TREND]:
                    return new_state
                else:
                    # ADX is above exit but new state is non-trend - stay in current trend
                    return self.current_state
        
        return new_state
    
    def _log_regime_change(self, new_state: RegimeState, features: MarketFeatures) -> None:
        """Log regime changes with structured data (T024)."""
        logger.info(
            f"Regime change at bar {self.bar_count}: "
            f"{self.previous_state.value if self.previous_state else 'INIT'} → {new_state.value} | "
            f"H={features.hurst:.3f}, ADX={features.adx:.1f}, Vol={features.vol_ratio:.2f}",
            extra={
                'event': 'regime_change',
                'bar': self.bar_count,
                'old_regime': self.previous_state.value if self.previous_state else None,
                'new_regime': new_state.value,
                'hurst': features.hurst,
                'adx': features.adx,
                'volatility_ratio': features.vol_ratio
            }
        )
    
    def get_state(self) -> RegimeState:
        """Get current regime state."""
        return self.current_state
    
    def reset(self) -> None:
        """Reset detector to initial state."""
        self.current_state = RegimeState.NOISE
        self.previous_state = None
        self.bar_count = 0
        logger.info("RegimeDetector reset to initial state")
