"""Error Rate Tracker for ML Components

Tracks success/failure events in a rolling window to determine system health.
Used to auto-disable ML components if error rates exceed thresholds.
"""
from collections import deque
from datetime import datetime, timedelta
import logging
from typing import Tuple

logger = logging.getLogger(__name__)

class ErrorRateTracker:
    """Track error rates in a rolling time window."""
    
    def __init__(self, window_minutes: int = 60, error_threshold: float = 0.05):
        """
        Initialize tracker.
        
        Args:
            window_minutes: Size of rolling window in minutes
            error_threshold: Error rate (0.0-1.0) that triggers disable
        """
        self.window = timedelta(minutes=window_minutes)
        self.error_threshold = error_threshold
        
        # Circular buffer of (timestamp, is_success)
        # We use a maxlen to prevent memory leaks if cleanup fails, 
        # but main logic relies on timestamp
        self.events: deque[Tuple[datetime, bool]] = deque(maxlen=10000)
        
        self.disabled = False
        self.last_error: str = None
        
    def record_success(self):
        """Record a successful operation."""
        self.events.append((datetime.now(), True))
        self._cleanup_old()
        
    def record_error(self, error: Exception = None):
        """
        Record a failed operation.
        
        Args:
            error: Optional exception to log
        """
        self.events.append((datetime.now(), False))
        if error:
            self.last_error = str(error)
            
        self._cleanup_old()
        
        # Check if we should disable
        if self.should_disable() and not self.disabled:
            self.disabled = True
            rate = self.error_rate()
            logger.critical(
                f"Error rate {rate:.1%} exceeds threshold {self.error_threshold:.1%}. "
                f"Marking component as DISABLED."
            )
            
    def error_rate(self) -> float:
        """Calculate current error rate in window."""
        if not self.events:
            return 0.0
            
        errors = sum(1 for _, success in self.events if not success)
        return errors / len(self.events)
    
    def should_disable(self) -> bool:
        """Check if error rate exceeds threshold."""
        # Require minimum events to avoid noise
        if len(self.events) < 10:
            return False
            
        return self.error_rate() > self.error_threshold
    
    def _cleanup_old(self):
        """Remove events older than window."""
        cutoff = datetime.now() - self.window
        while self.events and self.events[0][0] < cutoff:
            self.events.popleft()
            
    def reset(self):
        """Reset tracker state."""
        self.events.clear()
        self.disabled = False
        self.last_error = None
        logger.info("ErrorRateTracker reset")
