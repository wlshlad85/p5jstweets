"""Unit tests for risk management (US3)"""
import pytest
import pandas as pd
import numpy as np
from src.risk.sizing import calculate_position_size
from src.risk.correlation import CorrelationFilter
from src.risk.portfolio import PortfolioManager

def test_position_sizing():
    """Test inverse volatility sizing."""
    account = 10000
    risk_pct = 0.01
    atr = 50.0 # High volatility
    multiplier = 2.0
    
    # Risk Amount = 100
    # Stop Distance = 100
    # Size = 1.0
    size = calculate_position_size(account, risk_pct, atr, multiplier)
    assert size == 1.0
    
    # Low volatility
    atr = 10.0
    # Stop Distance = 20
    # Size = 5.0
    size = calculate_position_size(account, risk_pct, atr, multiplier)
    assert size == 5.0

def test_correlation_filter():
    """Test correlation filtering."""
    filter = CorrelationFilter(threshold=0.7)
    
    # Create correlated data
    dates = pd.date_range('2023-01-01', periods=100)
    s1 = pd.Series(np.random.randn(100), index=dates, name='close')
    s2 = s1 + np.random.normal(0, 0.1, 100) # Highly correlated
    s3 = pd.Series(np.random.randn(100), index=dates, name='close') # Uncorrelated
    
    market_data = {
        'BTC': pd.DataFrame({'close': s1}),
        'ETH': pd.DataFrame({'close': s2}),
        'SOL': pd.DataFrame({'close': s3})
    }
    
    # Check BTC vs ETH (High Correlation)
    allowed = filter.check_correlation('ETH', ['BTC'], market_data)
    assert allowed is False
    
    # Check BTC vs SOL (Low Correlation)
    allowed = filter.check_correlation('SOL', ['BTC'], market_data)
    assert allowed is True

def test_portfolio_limits():
    """Test portfolio heat and position limits."""
    manager = PortfolioManager(max_positions=2)
    
    assert manager.can_open_position('BTC', 100) is True
    manager.add_position('BTC', 100)
    
    assert manager.can_open_position('ETH', 100) is True
    manager.add_position('ETH', 100)
    
    assert manager.can_open_position('SOL', 100) is False # Max positions reached
