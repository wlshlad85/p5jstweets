"""Walk-Forward Analysis Harness

Implements rolling window validation.
"""
import pandas as pd
from typing import List, Dict
from src.execution.engine import TradingEngine
from src.execution.signals import Signal, SignalType
from src.reporting.metrics import calculate_metrics

class WalkForwardAnalysis:
    """Walk-Forward Analysis Harness."""
    
    def __init__(self, engine: TradingEngine):
        """Initialize WFA.
        
        Args:
            engine: Trading engine instance
        """
        self.engine = engine
        
    def run(
        self, 
        data: pd.DataFrame, 
        train_window: int, 
        test_window: int, 
        step: int
    ) -> Dict:
        """Run Walk-Forward Analysis.
        
        Args:
            data: Full OHLCV dataset
            train_window: Number of bars for training (optimization)
            test_window: Number of bars for testing (out-of-sample)
            step: Number of bars to shift forward
            
        Returns:
            Dictionary with WFA results
        """
        results = []
        equity_curve = [self.engine.account_balance]
        current_equity = self.engine.account_balance
        
        # Simple simulation loop
        # In a real WFA, we would Optimize parameters in the train_window
        # and then apply them to the test_window.
        # For this MVP, we are just validating the "Walk-Forward" mechanism
        # by running the engine over the test windows sequentially.
        # Since our strategies don't have "training" (they are rule-based),
        # this acts more like a backtest with rolling windows.
        
        start_idx = 0
        while start_idx + train_window + test_window <= len(data):
            # Define windows
            train_start = start_idx
            train_end = start_idx + train_window
            test_start = train_end
            test_end = train_end + test_window
            
            # Train Data (Optimization would happen here)
            # train_data = data.iloc[train_start:train_end]
            # optimized_params = optimize(train_data)
            # self.engine.update_params(optimized_params)
            
            # Test Data (Out-of-Sample)
            test_data_slice = data.iloc[test_start:test_end]
            
            # Run simulation on test window
            window_pnl = 0.0
            
            # Note: Engine needs history. We should provide history up to test_start
            # but only trade on test_data.
            
            for i in range(len(test_data_slice)):
                # Data up to current bar (including history)
                current_bar_idx = test_start + i
                history = data.iloc[:current_bar_idx+1]
                
                signal = self.engine.process_bar(history)
                
                # Simple PnL simulation (Close-to-Close)
                if signal and signal.type == SignalType.BUY:
                    # Assume we hold for 1 bar
                    if i < len(test_data_slice) - 1:
                        entry_price = data.iloc[current_bar_idx]['close']
                        exit_price = data.iloc[current_bar_idx+1]['close']
                        size = signal.metadata.get('position_size', 0)
                        pnl = (exit_price - entry_price) * size
                        window_pnl += pnl
                        current_equity += pnl
                        equity_curve.append(current_equity)
                
                elif signal and signal.type == SignalType.SELL:
                     # Assume we hold for 1 bar
                    if i < len(test_data_slice) - 1:
                        entry_price = data.iloc[current_bar_idx]['close']
                        exit_price = data.iloc[current_bar_idx+1]['close']
                        size = signal.metadata.get('position_size', 0)
                        pnl = (entry_price - exit_price) * size # Short
                        window_pnl += pnl
                        current_equity += pnl
                        equity_curve.append(current_equity)
                        
            results.append({
                "window_start": data.index[test_start],
                "window_end": data.index[test_end-1],
                "pnl": window_pnl
            })
            
            # Move forward
            start_idx += step
            
        # Calculate aggregate metrics
        equity_series = pd.Series(equity_curve)
        metrics = calculate_metrics(equity_series)
        
        return {
            "window_results": results,
            "aggregate_metrics": metrics,
            "equity_curve": equity_curve
        }
