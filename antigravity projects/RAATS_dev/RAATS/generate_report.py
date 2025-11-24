"""Generate Sample Report

Demonstrates reporting capabilities.
"""
import pandas as pd
import numpy as np
import os
from src.reporting.visualizations import plot_equity_curve, plot_regime_strip
from src.reporting.reports import generate_html_report
from src.reporting.metrics import calculate_metrics
from src.features.regime import RegimeState

def main():
    print("Generating sample data...")
    dates = pd.date_range('2023-01-01', periods=100, freq='1d')
    
    # Dummy Equity
    equity = pd.Series(10000 + np.cumsum(np.random.randn(100) * 100), index=dates)
    
    # Dummy Regimes
    regimes_list = [RegimeState.QUIET_TREND] * 30 + \
                   [RegimeState.VOLATILE_TREND] * 20 + \
                   [RegimeState.QUIET_RANGE] * 30 + \
                   [RegimeState.NOISE] * 20
    regimes = pd.Series(regimes_list, index=dates)
    
    print("Calculating metrics...")
    metrics = calculate_metrics(equity)
    
    print("Generating charts...")
    equity_b64 = plot_equity_curve(equity)
    regime_b64 = plot_regime_strip(regimes)
    
    print("Creating HTML report...")
    output_path = "sample_report.html"
    generate_html_report(metrics, equity_b64, regime_b64, output_path)
    
    print(f"✓ Report generated: {os.path.abspath(output_path)}")

if __name__ == "__main__":
    main()
