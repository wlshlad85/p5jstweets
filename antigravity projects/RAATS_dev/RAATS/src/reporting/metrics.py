"""Performance Metrics Module

Calculates trading performance metrics.
"""
import pandas as pd
import numpy as np
from typing import Dict

def calculate_metrics(equity_curve: pd.Series) -> Dict[str, float]:
    """Calculate performance metrics from equity curve.
    
    Args:
        equity_curve: Series of account equity over time
        
    Returns:
        Dictionary of metrics
    """
    if len(equity_curve) < 2:
        return {}
        
    # Returns
    returns = equity_curve.pct_change().dropna()
    
    # Total Return
    total_return = (equity_curve.iloc[-1] / equity_curve.iloc[0]) - 1
    
    # Sharpe Ratio (Annualized, assuming hourly data -> 24*365 = 8760 bars/year)
    # Adjust frequency as needed. For MVP assume hourly.
    risk_free_rate = 0.0
    excess_returns = returns - risk_free_rate
    if returns.std() == 0:
        sharpe = 0.0
    else:
        sharpe = np.sqrt(252 * 24) * (excess_returns.mean() / returns.std())
        
    # Max Drawdown
    rolling_max = equity_curve.cummax()
    drawdown = (equity_curve - rolling_max) / rolling_max
    max_drawdown = drawdown.min()
    
    # Win Rate (if we had trade list, but here estimating from period returns)
    # This is "Period Win Rate", not "Trade Win Rate"
    win_rate = (returns > 0).mean()
    
    return {
        "Total Return": total_return,
        "Sharpe Ratio": sharpe,
        "Max Drawdown": max_drawdown,
        "Win Rate (Period)": win_rate
    }
