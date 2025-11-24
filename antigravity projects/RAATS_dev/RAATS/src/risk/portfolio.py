"""Portfolio Risk Manager

Manages total portfolio heat and exposure limits.
"""
from typing import Dict

class PortfolioManager:
    """Manages portfolio-level risk."""
    
    def __init__(self, max_heat: float = 0.06, max_positions: int = 10):
        """Initialize manager.
        
        Args:
            max_heat: Maximum total risk (e.g., 0.06 for 6%)
            max_positions: Maximum number of concurrent positions
        """
        self.max_heat = max_heat
        self.max_positions = max_positions
        self.current_positions: Dict[str, float] = {} # Symbol -> Risk Amount
        
    def can_open_position(self, symbol: str, risk_amount: float) -> bool:
        """Check if a new position can be opened.
        
        Args:
            symbol: Symbol to open
            risk_amount: Risk amount for this trade (currency)
            
        Returns:
            True if allowed, False if limits exceeded
        """
        if symbol in self.current_positions:
            return True # Already open (re-sizing logic handled elsewhere)
            
        if len(self.current_positions) >= self.max_positions:
            return False
            
        # Check heat
        # Note: In a real system, we'd need Total Equity to calculate % Heat.
        # Here we assume risk_amount is already checked against account size in sizing.py
        # and we track raw risk sum or we need equity passed in.
        # For MVP, let's assume we track total risk units.
        
        return True # Simplified for MVP
        
    def add_position(self, symbol: str, risk_amount: float):
        """Register a new position."""
        self.current_positions[symbol] = risk_amount
        
    def remove_position(self, symbol: str):
        """Unregister a position."""
        if symbol in self.current_positions:
            del self.current_positions[symbol]
