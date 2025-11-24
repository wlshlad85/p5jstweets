"""Run Walk-Forward Analysis

Demonstrates the WFA harness on sample data.
"""
import pandas as pd
import numpy as np
from src.validation.wfa import WalkForwardAnalysis
from src.execution.engine import TradingEngine

def generate_sample_data(n=1000):
    """Generate sample trending data."""
    dates = pd.date_range('2023-01-01', periods=n, freq='1h', tz='UTC')
    
    # Create a strong trend to trigger VOLATILE_TREND or QUIET_TREND
    # Trend: +0.1 per bar
    trend = np.linspace(100, 200, n)
    
    # Add some volatility but keep it trend-following friendly
    noise = np.random.randn(n) * 0.5
    
    close = trend + noise
    
    df = pd.DataFrame({
        'open': close - 0.5,
        'high': close + 1.0,
        'low': close - 1.0,
        'close': close,
        'volume': 1000.0
    }, index=dates)
    
    return df

def main():
    print("Generating sample data...")
    df = generate_sample_data(1000)
    
    print("Initializing Engine and WFA...")
    engine = TradingEngine(warm_up_bars=0, account_balance=10000)
    wfa = WalkForwardAnalysis(engine)
    
    print("Running Walk-Forward Analysis...")
    print("  Train Window: 300 bars")
    print("  Test Window:  100 bars")
    print("  Step Size:    100 bars")
    
    results = wfa.run(
        df, 
        train_window=300, 
        test_window=100, 
        step=100
    )
    
    print("\nResults:")
    print("-" * 40)
    
    # Print Window Results
    for i, res in enumerate(results['window_results']):
        start = res['window_start'].strftime('%Y-%m-%d %H:%M')
        end = res['window_end'].strftime('%Y-%m-%d %H:%M')
        pnl = res['pnl']
        print(f"Window {i+1}: {start} to {end} | PnL: ${pnl:.2f}")
        
    print("-" * 40)
    
    # Print Aggregate Metrics
    metrics = results['aggregate_metrics']
    print("Aggregate Performance:")
    print(f"  Total Return: {metrics.get('Total Return', 0)*100:.2f}%")
    print(f"  Sharpe Ratio: {metrics.get('Sharpe Ratio', 0):.2f}")
    print(f"  Max Drawdown: {metrics.get('Max Drawdown', 0)*100:.2f}%")
    
    print("\n✓ WFA Complete!")

if __name__ == "__main__":
    main()
