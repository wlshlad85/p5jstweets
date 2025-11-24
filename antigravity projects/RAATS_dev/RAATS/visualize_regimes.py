"""RAATS Regime Detection Visualization - Standalone

Creates visual charts showing regime classification over time with metrics.
No external dependencies beyond NumPy, Pandas, Matplotlib.
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from enum import Enum
from dataclasses import dataclass

# ========== Regime Detection Components (Standalone) ==========

class RegimeState(Enum):
    """Market regime states."""
    QUIET_TREND = "QUIET_TREND"
    VOLATILE_TREND = "VOLATILE_TREND"
    QUIET_RANGE = "QUIET_RANGE"
    NOISE = "NOISE"

@dataclass
class MarketFeatures:
    """Market features for regime classification."""
    hurst: float
    adx: float
    vol_ratio: float

def calculate_hurst_exponent(series, window=300):
    """Calculate Hurst Exponent using R/S method."""
    if len(series) < window:
        raise ValueError(f"Need {window} bars, got {len(series)}")
    
    data = series[-window:]
    returns = np.diff(data)
    mean_return = np.mean(returns)
    cumsum = np.cumsum(returns - mean_return)
    R = np.max(cumsum) - np.min(cumsum)
    S = np.std(returns, ddof=1)
    
    if S == 0:
        return 0.5
    
    RS = R / S
    if RS <= 0:
        return 0.5
    
    H = np.log(RS) / np.log(len(returns))
    return np.clip(H, 0.0, 1.0)

def simple_atr(high, low, close, period=14):
    """Simple ATR calculation."""
    tr = np.maximum(high - low, np.abs(high - np.roll(close, 1)))
    tr = np.maximum(tr, np.abs(low - np.roll(close, 1)))
    tr[0] = high[0] - low[0]
    return pd.Series(tr).rolling(period).mean().values

def simple_adx(high, low, close, period=14):
    """Simplified ADX calculation."""
    up_move = high - np.roll(high, 1)
    down_move = np.roll(low, 1) - low
    
    plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0)
    minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0)
    
    atr = simple_atr(high, low, close, period)
    atr[atr == 0] = 1
    
    plus_di = 100 * pd.Series(plus_dm).rolling(period).mean() / atr
    minus_di = 100 * pd.Series(minus_dm).rolling(period).mean() / atr
    
    dx = 100 * np.abs(plus_di - minus_di) / (plus_di + minus_di + 1e-10)
    adx = pd.Series(dx).rolling(period).mean().values
    
    return np.clip(adx, 0, 100)

class RegimeDetector:
    """Detect market regimes with hysteresis."""
    
    def __init__(self, warm_up_bars=300):
        self.warm_up_bars = warm_up_bars
        self.current_state = RegimeState.NOISE
        self.bar_count = 0
        
    def update(self, features):
        """Update regime based on features."""
        self.bar_count += 1
        
        if self.bar_count < self.warm_up_bars:
            return RegimeState.NOISE
        
        h, adx, vol = features.hurst, features.adx, features.vol_ratio
        
        # Classify regime
        if h > 0.6 and adx > 25 and vol < 1.2:
            new_state = RegimeState.QUIET_TREND
        elif h > 0.6 and adx > 25 and vol >= 1.2:
            new_state = RegimeState.VOLATILE_TREND
        elif h < 0.4 and adx < 20 and vol < 1.0:
            new_state = RegimeState.QUIET_RANGE
        else:
            new_state = RegimeState.NOISE
        
        # Apply hysteresis
        if self.current_state in [RegimeState.QUIET_TREND, RegimeState.VOLATILE_TREND]:
            if adx >= 20:
                if new_state in [RegimeState.QUIET_TREND, RegimeState.VOLATILE_TREND]:
                    self.current_state = new_state
            else:
                self.current_state = new_state
        else:
            self.current_state = new_state
            
        return self.current_state

# ========== Visualization ==========

plt.style.use('seaborn-v0_8-darkgrid')

print("=" * 60)
print("RAATS Regime Detection Visualization")
print("=" * 60)
print()
print("Generating synthetic market data...")

# Generate data with 4 distinct regimes
np.random.seed(42)
n = 1000

# Segment 1: Strong uptrend (0-300)
trend1 = np.arange(300) * 0.5 + 100
seg1 = trend1 + np.random.randn(300) * 3

# Segment 2: Range/Mean-reverting (300-600)
range2 = np.sin(np.arange(300) * 0.08) * 15 + 250
seg2 = range2 + np.random.randn(300) * 2

# Segment 3: Volatile uptrend (600-900)
trend3 = np.arange(300) * 0.4 + 250
seg3 = trend3 + np.random.randn(300) * 12

# Segment 4: Noise (900-1000)
seg4 = np.random.randn(100) * 20 + 380

close = np.concatenate([seg1, seg2, seg3, seg4])

dates = pd.date_range('2023-01-01', periods=n, freq='1H', tz='UTC')
df = pd.DataFrame({'close': close}, index=dates)
df['open'] = df['close'] - np.random.uniform(0, 2, n)
df['high'] = df['close'] + np.random.uniform(1, 5, n)
df['low'] = df['close'] - np.random.uniform(1, 5, n)

print(f"✓ Generated {len(df)} bars")
print()

# Calculate metrics
print("Calculating metrics...")
window = 300
hurst_vals, adx_vals, vol_vals, regimes = [], [], [], []

detector = RegimeDetector(warm_up_bars=window)

for i in range(len(df)):
    if i < window - 1:
        hurst_vals.append(np.nan)
        adx_vals.append(np.nan)
        vol_vals.append(np.nan)
        regimes.append(RegimeState.NOISE.value)
    else:
        win = df.iloc[max(0, i - window + 1):i + 1]
        
        h = calculate_hurst_exponent(win['close'].values, window=len(win))
        a = simple_adx(win['high'].values, win['low'].values, win['close'].values, 14)[-1]
        
        atr14 = simple_atr(win['high'].values, win['low'].values, win['close'].values, 14)[-1]
        atr100 = simple_atr(win['high'].values, win['low'].values, win['close'].values, 100)[-1]
        v = atr14 / atr100 if atr100 > 0 else 1.0
        
        regime = detector.update(MarketFeatures(h, a, v))
        
        hurst_vals.append(h)
        adx_vals.append(a)
        vol_vals.append(v)
        regimes.append(regime.value)

df['hurst'] = hurst_vals
df['adx'] = adx_vals
df['vol_ratio'] = vol_vals
df['regime'] = regimes

print("✓ All metrics calculated")
print()

# Create figure
print("Creating visualization...")
fig, axes = plt.subplots(5, 1, figsize=(16, 12), sharex=True)
fig.suptitle('RAATS Regime Detection System - Live Metrics', fontsize=16, fontweight='bold')

regime_colors = {
    'QUIET_TREND': '#2ecc71',
    'VOLATILE_TREND': '#f39c12',
    'QUIET_RANGE': '#3498db',
    'NOISE': '#95a5a6'
}

# Plot 1: Price
ax1 = axes[0]
ax1.plot(df.index, df['close'], 'k-', linewidth=1.5, label='Close Price')
for i in range(len(df) - 1):
    if pd.notna(df['regime'].iloc[i]):
        ax1.axvspan(df.index[i], df.index[i + 1], alpha=0.2,
                    color=regime_colors.get(df['regime'].iloc[i], '#95a5a6'), linewidth=0)
ax1.set_ylabel('Price ($)', fontsize=11, fontweight='bold')
ax1.set_title('Market Price', fontsize=12, fontweight='bold', loc='left')
ax1.grid(True, alpha=0.3)
ax1.legend(loc='upper left')

# Plot 2: Hurst
ax2 = axes[1]
ax2.plot(df.index, df['hurst'], color='#9b59b6', linewidth=1.5)
ax2.axhline(0.6, color='red', linestyle='--', linewidth=1, alpha=0.7, label='Trend (0.6)')
ax2.axhline(0.4, color='blue', linestyle='--', linewidth=1, alpha=0.7, label='Range (0.4)')
ax2.axhline(0.5, color='gray', linestyle=':', linewidth=1, alpha=0.5, label='Random (0.5)')
ax2.set_ylabel('Hurst', fontsize=11, fontweight='bold')
ax2.set_title('Hurst Exponent', fontsize=12, fontweight='bold', loc='left')
ax2.set_ylim(0, 1)
ax2.grid(True, alpha=0.3)
ax2.legend(loc='upper right', fontsize=8)

# Plot 3: ADX
ax3 = axes[2]
ax3.plot(df.index, df['adx'], color='#e74c3c', linewidth=1.5)
ax3.axhline(25, color='green', linestyle='--', linewidth=1, alpha=0.7, label='Entry (25)')
ax3.axhline(20, color='orange', linestyle='--', linewidth=1, alpha=0.7, label='Exit (20)')
ax3.set_ylabel('ADX', fontsize=11, fontweight='bold')
ax3.set_title('ADX (Trend Strength)', fontsize=12, fontweight='bold', loc='left')
ax3.set_ylim(0, 60)
ax3.grid(True, alpha=0.3)
ax3.legend(loc='upper right', fontsize=8)

# Plot 4: Volatility
ax4 = axes[3]
ax4.plot(df.index, df['vol_ratio'], color='#1abc9c', linewidth=1.5)
ax4.axhline(1.0, color='blue', linestyle='--', linewidth=1, alpha=0.7, label='Quiet (1.0)')
ax4.axhline(1.2, color='orange', linestyle='--', linewidth=1, alpha=0.7, label='High (1.2)')
ax4.axhline(1.5, color='red', linestyle='--', linewidth=1, alpha=0.7, label='Noise (1.5)')
ax4.set_ylabel('Vol Ratio', fontsize=11, fontweight='bold')
ax4.set_title('Volatility Ratio', fontsize=12, fontweight='bold', loc='left')
ax4.set_ylim(0, 3)
ax4.grid(True, alpha=0.3)
ax4.legend(loc='upper right', fontsize=8)

# Plot 5: Regime
ax5 = axes[4]
regime_map = {'QUIET_TREND': 3, 'VOLATILE_TREND': 2, 'QUIET_RANGE': 1, 'NOISE': 0}
regime_nums = [regime_map.get(r, 0) for r in df['regime']]

for i in range(len(df) - 1):
    if pd.notna(df['regime'].iloc[i]):
        ax5.hlines(regime_nums[i], df.index[i], df.index[i + 1],
                   colors=regime_colors.get(df['regime'].iloc[i], '#95a5a6'), linewidth=3)

ax5.set_ylabel('Regime', fontsize=11, fontweight='bold')
ax5.set_xlabel('Time', fontsize=11, fontweight='bold')
ax5.set_title('Detected Regime', fontsize=12, fontweight='bold', loc='left')
ax5.set_ylim(-0.5, 3.5)
ax5.set_yticks([0, 1, 2, 3])
ax5.set_yticklabels(['NOISE', 'QUIET\nRANGE', 'VOLATILE\nTREND', 'QUIET\nTREND'], fontsize=9)
ax5.grid(True, alpha=0.3, axis='x')

patches = [mpatches.Patch(color=c, label=l) for l, c in [
    ('Quiet Trend', regime_colors['QUIET_TREND']),
    ('Volatile Trend', regime_colors['VOLATILE_TREND']),
    ('Quiet Range', regime_colors['QUIET_RANGE']),
    ('Noise', regime_colors['NOISE'])
]]
ax5.legend(handles=patches, loc='upper right', fontsize=8)

plt.tight_layout()

import os
os.makedirs('data', exist_ok=True)
out = 'data/regime_visualization.png'
plt.savefig(out, dpi=150, bbox_inches='tight')
print(f"✓ Saved: {out}")
print()

# Stats
print("=" * 60)
print("REGIME DISTRIBUTION")
print("=" * 60)
for regime in ['QUIET_TREND', 'VOLATILE_TREND', 'QUIET_RANGE', 'NOISE']:
    count = (df['regime'] == regime).sum()
    pct = count / len(df) * 100
    print(f"{regime:20s}: {count:4d} ({pct:5.1f}%) {'#' * int(pct / 2)}")

print()
print("=" * 60)
print("✓ Done! Opening chart...")
print("=" * 60)
plt.show()
