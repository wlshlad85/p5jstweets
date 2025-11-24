"""Position Sizing Module

Implements Inverse Volatility Sizing.
"""
import pandas as pd
from src.features.indicators import calculate_atr

def calculate_position_size(
    account_balance: float,
    risk_per_trade: float,
    atr_value: float,
    atr_multiplier: float = 2.0
) -> float:
    """Calculate position size based on volatility.
    
    Formula:
        Risk Amount = Account Balance * Risk Per Trade (e.g., 0.01 for 1%)
        Stop Loss Distance = ATR * Multiplier
        Position Size = Risk Amount / Stop Loss Distance
        
    Args:
        account_balance: Total account equity
        risk_per_trade: Risk fraction (0.0 to 1.0)
        atr_value: Current ATR value
        atr_multiplier: Multiplier for stop loss distance
        
    Returns:
        Position size (units of asset)
    """
    if atr_value <= 0:
        return 0.0
        
    risk_amount = account_balance * risk_per_trade
    stop_distance = atr_value * atr_multiplier
    
    if stop_distance == 0:
        return 0.0
        
    return risk_amount / stop_distance
