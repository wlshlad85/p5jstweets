# Regime Detection Contract

**Purpose**: Defines the interface and behavior for the regime detection state machine.

## Interface

```python
from enum import Enum
from dataclasses import dataclass
from datetime import datetime

class RegimeState(Enum):
    QUIET_TREND = "QUIET_TREND"
    VOLATILE_TREND = "VOLATILE_TREND"
    QUIET_RANGE = "QUIET_RANGE"
    NOISE = "NOISE"

@dataclass
class RegimeFeatures:
    hurst: float          # [0.0, 1.0]
    adx: float            # [0, 100]
    volatility_ratio: float  # > 0

@dataclass
class Regime:
    timestamp: datetime
    state: RegimeState
    previous_state: RegimeState | None
    bars_in_state: int
    features: RegimeFeatures

class RegimeDetector:
    def __init__(self):
        self.current_state: RegimeState = RegimeState.NOISE
        self.bars_in_state: int = 0
    
    def detect(self, features: RegimeFeatures, timestamp: datetime) -> Regime:
        """
        Classify market regime based on features.
        
        Args:
            features: Calculated market features (Hurst, ADX, Vol Ratio)
            timestamp: Current bar timestamp
        
        Returns:
            Regime object with state and metadata
        """
        pass
```

## State Transition Rules (with Hysteresis)

### Entry Conditions

| State | Entry Condition |
|-------|-----------------|
| `QUIET_TREND` | `hurst > 0.6 AND adx > 25 AND volatility_ratio < 1.2` |
| `VOLATILE_TREND` | `hurst > 0.6 AND adx > 25 AND volatility_ratio > 1.2` |
| `QUIET_RANGE` | `hurst < 0.4 AND adx < 20 AND volatility_ratio < 1.0` |
| `NOISE` | `(volatility_ratio > 1.5 AND adx < 20) OR (0.4 <= hurst <= 0.6)` |

### Exit Conditions (Hysteresis)

| State | Exit Condition | Notes |
|-------|----------------|-------|
| `QUIET_TREND` | `adx < 20` | NOT < 25 (hysteresis) |
| `VOLATILE_TREND` | `volatility_ratio < 1.0` | NOT < 1.2 (hysteresis) |
| `QUIET_RANGE` | `hurst > 0.5` | NOT > 0.4 (hysteresis) |
| `NOISE` | Any other state's entry condition met | Default fallback |

## Behavior Requirements

1. **Hysteresis Enforcement**:
   - State changes MUST use different thresholds for entry vs. exit
   - This prevents rapid state flickering (whipsaw)

2. **State Persistence**:
   - `bars_in_state` increments on each bar while in same state
   - Resets to 1 on state change

3. **Feature Validation**:
   - `hurst` MUST be in range [0.0, 1.0]
   - `adx` MUST be in range [0, 100]
   - `volatility_ratio` MUST be > 0

4. **Default State**:
   - If no conditions match, default to `NOISE`

## Testing Contract

### Unit Tests Required

1. **Test Entry Conditions**:

   ```python
   def test_quiet_trend_entry():
       detector = RegimeDetector()
       features = RegimeFeatures(hurst=0.7, adx=30, volatility_ratio=1.0)
       regime = detector.detect(features, datetime.now())
       assert regime.state == RegimeState.QUIET_TREND
   ```

2. **Test Hysteresis**:

   ```python
   def test_hysteresis_prevents_flicker():
       detector = RegimeDetector()
       # Enter QUIET_TREND
       f1 = RegimeFeatures(hurst=0.7, adx=26, volatility_ratio=1.0)
       r1 = detector.detect(f1, datetime.now())
       assert r1.state == RegimeState.QUIET_TREND
       
       # ADX drops to 22 (above exit threshold of 20)
       f2 = RegimeFeatures(hurst=0.7, adx=22, volatility_ratio=1.0)
       r2 = detector.detect(f2, datetime.now())
       assert r2.state == RegimeState.QUIET_TREND  # Should NOT exit!
       
       # ADX drops to 19 (below exit threshold)
       f3 = RegimeFeatures(hurst=0.7, adx=19, volatility_ratio=1.0)
       r3 = detector.detect(f3, datetime.now())
       assert r3.state != RegimeState.QUIET_TREND  # Should exit
   ```

3. **Test State Counting**:

   ```python
   def test_bars_in_state_counter():
       detector = RegimeDetector()
       features = RegimeFeatures(hurst=0.7, adx=30, volatility_ratio=1.0)
       
       r1 = detector.detect(features, datetime.now())
       assert r1.bars_in_state == 1
       
       r2 = detector.detect(features, datetime.now())
       assert r2.bars_in_state == 2
   ```

## Example Usage

```python
# Initialize detector
detector = RegimeDetector()

# Calculate features
hurst = calculate_hurst(prices, window=200)
adx = calculate_adx(df, period=14)
vol_ratio = calculate_volatility_ratio(df)

features = RegimeFeatures(hurst=hurst, adx=adx, volatility_ratio=vol_ratio)

# Detect regime
regime = detector.detect(features, timestamp=df.index[-1])

print(f"Current Regime: {regime.state}")
print(f"Bars in State: {regime.bars_in_state}")
print(f"Hurst: {regime.features.hurst:.3f}, ADX: {regime.features.adx:.1f}")
```

## Performance Requirements

- Detection latency: < 10ms per bar (excluding feature calculation)
- Memory footprint: < 100MB for 10,000-bar history
- State history logging: Optional, but recommended for debugging

---

This contract ensures that the regime detection component is:

- **Testable**: Clear input/output specification
- **Observable**: All state transitions are traceable
- **Robust**: Hysteresis prevents noise-driven flicker
