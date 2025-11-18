"""MarketBar data model for OHLCV market data.

Represents a single bar of market data with timestamp, symbol, and OHLCV values.
"""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class MarketBar:
    """Single OHLCV bar for a symbol at a specific timestamp.

    Attributes:
        timestamp: UTC timestamp with nanosecond precision
        symbol: Ticker symbol (e.g., 'SPY')
        open: Opening price in USD
        high: Highest price in USD
        low: Lowest price in USD
        close: Closing price in USD
        volume: Trading volume (number of shares)
        timeframe: Bar interval (e.g., '1Min', '5Min', '1Hour', '1Day')

    Example:
        >>> bar = MarketBar(
        ...     timestamp=datetime(2024, 1, 1, 9, 30, tzinfo=timezone.utc),
        ...     symbol='SPY',
        ...     open=475.50,
        ...     high=476.00,
        ...     low=475.25,
        ...     close=475.75,
        ...     volume=1000000,
        ...     timeframe='1Min'
        ... )
    """
    timestamp: datetime
    symbol: str
    open: float
    high: float
    low: float
    close: float
    volume: int
    timeframe: str

    def __post_init__(self):
        """Validate OHLCV invariants after initialization.

        Raises:
            ValueError: If OHLC values violate invariants
        """
        # Validate high is highest
        if self.high < self.open or self.high < self.close or self.high < self.low:
            raise ValueError(
                f"Invalid OHLC: high ({self.high}) must be >= open ({self.open}), "
                f"close ({self.close}), and low ({self.low})"
            )

        # Validate low is lowest
        if self.low > self.open or self.low > self.close or self.low > self.high:
            raise ValueError(
                f"Invalid OHLC: low ({self.low}) must be <= open ({self.open}), "
                f"close ({self.close}), and high ({self.high})"
            )

        # Validate prices are positive
        if any(price <= 0 for price in [self.open, self.high, self.low, self.close]):
            raise ValueError("All OHLC prices must be positive")

        # Validate volume is non-negative
        if self.volume < 0:
            raise ValueError(f"Volume must be non-negative, got: {self.volume}")

        # Validate symbol is non-empty
        if not self.symbol or not self.symbol.strip():
            raise ValueError("Symbol must be non-empty")

        # Validate timeframe format
        import re
        if not re.match(r'^\d+(Min|Hour|Day)$', self.timeframe):
            raise ValueError(
                f"Invalid timeframe format: {self.timeframe}. "
                f"Must match pattern: <number>(Min|Hour|Day)"
            )
