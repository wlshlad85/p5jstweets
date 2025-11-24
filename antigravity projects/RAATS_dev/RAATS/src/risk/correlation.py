"""Correlation Filter Module

Prevents over-exposure to highly correlated assets.
"""
import pandas as pd
import numpy as np
from typing import List, Dict

class CorrelationFilter:
    """Filters trades based on portfolio correlation."""
    
    def __init__(self, threshold: float = 0.7):
        """Initialize filter.
        
        Args:
            threshold: Maximum allowed correlation (Pearson)
        """
        self.threshold = threshold
        
    def check_correlation(
        self, 
        candidate_symbol: str, 
        current_positions: List[str], 
        market_data: Dict[str, pd.DataFrame]
    ) -> bool:
        """Check if candidate is too correlated with existing positions.
        
        Args:
            candidate_symbol: Symbol to check
            current_positions: List of symbols currently held
            market_data: Dictionary of DataFrames for all symbols (must have 'close')
            
        Returns:
            True if correlation is acceptable (safe to trade), False otherwise
        """
        if not current_positions:
            return True
            
        if candidate_symbol not in market_data:
            return True # Can't check, assume safe or handle error
            
        candidate_prices = market_data[candidate_symbol]['close']
        
        for pos_symbol in current_positions:
            if pos_symbol not in market_data:
                continue
                
            pos_prices = market_data[pos_symbol]['close']
            
            # Align data
            aligned_data = pd.concat([candidate_prices, pos_prices], axis=1, join='inner')
            if len(aligned_data) < 30: # Need some history
                continue
                
            corr = aligned_data.corr().iloc[0, 1]
            
            if abs(corr) > self.threshold:
                return False
                
        return True
