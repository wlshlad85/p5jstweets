"""Unit tests for validation (US4)"""
import pytest
import pandas as pd
import numpy as np
from src.reporting.metrics import calculate_metrics
from src.validation.wfa import WalkForwardAnalysis
from src.execution.engine import TradingEngine

def test_calculate_metrics():
    """Test performance metrics calculation."""
    # Create equity curve: 100 -> 110 -> 105 -> 120
    equity = pd.Series([100, 110, 105, 120])
    
    metrics = calculate_metrics(equity)
    
    assert metrics['Total Return'] == pytest.approx(0.20) # (120/100) - 1
    assert metrics['Max Drawdown'] < 0 # Should be negative (approx -0.045)
    assert metrics['Win Rate (Period)'] > 0

def test_wfa_initialization():
    """Test WFA harness initialization."""
    engine = TradingEngine(warm_up_bars=0)
    wfa = WalkForwardAnalysis(engine)
    assert wfa.engine == engine

def test_wfa_run_structure():
    """Test WFA run structure (mock data)."""
    # Create dummy data
    dates = pd.date_range('2023-01-01', periods=100, freq='1h', tz='UTC')
    df = pd.DataFrame({
        'open': 100.0, 'high': 105.0, 'low': 95.0, 'close': 100.0, 'volume': 1000.0
    }, index=dates)
    
    # Ensure float64 for TA-Lib
    for col in ['open', 'high', 'low', 'close', 'volume']:
        df[col] = df[col].astype('float64')
    
    engine = TradingEngine(warm_up_bars=0)
    wfa = WalkForwardAnalysis(engine)
    
    # Run WFA: 50 train, 20 test, 20 step
    results = wfa.run(df, train_window=50, test_window=20, step=20)
    
    assert 'window_results' in results
    assert 'aggregate_metrics' in results
    assert 'equity_curve' in results
    assert len(results['window_results']) > 0
