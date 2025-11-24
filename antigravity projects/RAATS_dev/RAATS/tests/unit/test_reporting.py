"""Unit tests for reporting (US5)"""
import pytest
import pandas as pd
import os
from src.reporting.visualizations import plot_equity_curve, plot_regime_strip
from src.reporting.reports import generate_html_report
from src.features.regime import RegimeState

def test_plot_equity_curve():
    """Test equity curve generation."""
    equity = pd.Series([100, 110, 105, 120], index=pd.date_range('2023-01-01', periods=4))
    b64 = plot_equity_curve(equity)
    assert isinstance(b64, str)
    assert len(b64) > 100 # Should contain data

def test_plot_regime_strip():
    """Test regime strip generation."""
    regimes = pd.Series(
        [RegimeState.QUIET_TREND, RegimeState.VOLATILE_TREND, RegimeState.NOISE],
        index=pd.date_range('2023-01-01', periods=3)
    )
    b64 = plot_regime_strip(regimes)
    assert isinstance(b64, str)
    assert len(b64) > 100

def test_generate_html_report(tmp_path):
    """Test HTML report generation."""
    metrics = {'Return': 0.1, 'Sharpe': 1.5}
    equity_b64 = "dummy_equity_b64"
    regime_b64 = "dummy_regime_b64"
    output_file = tmp_path / "report.html"
    
    generate_html_report(metrics, equity_b64, regime_b64, str(output_file))
    
    assert output_file.exists()
    content = output_file.read_text()
    assert "RAATS Performance Report" in content
    assert "dummy_equity_b64" in content
