"""Visualization Module

Generates charts for reporting.
"""
import pandas as pd
import matplotlib.pyplot as plt
import io
import base64

def plot_equity_curve(equity_curve: pd.Series) -> str:
    """Generate equity curve chart as base64 string.
    
    Args:
        equity_curve: Series of account equity
        
    Returns:
        Base64 encoded PNG string
    """
    plt.figure(figsize=(10, 6))
    plt.plot(equity_curve.index, equity_curve.values, label='Equity')
    plt.title('Account Equity Curve')
    plt.xlabel('Date')
    plt.ylabel('Equity ($)')
    plt.grid(True)
    plt.legend()
    
    # Save to buffer
    buf = io.BytesIO()
    plt.savefig(buf, format='png', bbox_inches='tight')
    plt.close()
    
    # Encode
    buf.seek(0)
    image_base64 = base64.b64encode(buf.read()).decode('utf-8')
    return image_base64

def plot_regime_strip(regimes: pd.Series) -> str:
    """Generate regime strip chart as base64 string.
    
    Args:
        regimes: Series of RegimeState values
        
    Returns:
        Base64 encoded PNG string
    """
    # Convert regimes to numeric for plotting
    # QUIET_TREND=0, VOLATILE_TREND=1, QUIET_RANGE=2, NOISE=3
    regime_map = {
        'QUIET_TREND': 0,
        'VOLATILE_TREND': 1,
        'QUIET_RANGE': 2,
        'NOISE': 3
    }
    
    numeric_regimes = regimes.map(lambda x: regime_map.get(x.value if hasattr(x, 'value') else str(x), 3))
    
    plt.figure(figsize=(10, 2))
    plt.plot(numeric_regimes.index, numeric_regimes.values, drawstyle='steps-post')
    plt.yticks(list(regime_map.values()), list(regime_map.keys()))
    plt.title('Market Regimes')
    plt.grid(True, axis='x')
    
    # Save to buffer
    buf = io.BytesIO()
    plt.savefig(buf, format='png', bbox_inches='tight')
    plt.close()
    
    # Encode
    buf.seek(0)
    image_base64 = base64.b64encode(buf.read()).decode('utf-8')
    return image_base64
