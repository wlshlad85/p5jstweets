"""Tests for MarketBar dataclass.

Tests OHLCV validation logic and invariants.
"""

import pytest
from datetime import datetime, timezone
from src.models.market_bar import MarketBar


class TestMarketBarValidation:
    """Test OHLCV validation in MarketBar.__post_init__."""

    def test_valid_market_bar(self):
        """Test that valid OHLCV data passes validation."""
        bar = MarketBar(
            timestamp=datetime(2024, 1, 1, 9, 30, tzinfo=timezone.utc),
            symbol='SPY',
            open=475.50,
            high=476.00,
            low=475.25,
            close=475.75,
            volume=1000000,
            timeframe='1Min'
        )

        assert bar.symbol == 'SPY'
        assert bar.open == 475.50
        assert bar.high == 476.00
        assert bar.low == 475.25
        assert bar.close == 475.75
        assert bar.volume == 1000000

    def test_high_must_be_highest(self):
        """Test that high must be >= open, close, low."""
        with pytest.raises(ValueError, match="high .* must be >= open"):
            MarketBar(
                timestamp=datetime(2024, 1, 1, 9, 30, tzinfo=timezone.utc),
                symbol='SPY',
                open=476.00,  # open > high (invalid)
                high=475.00,
                low=474.00,
                close=475.00,
                volume=1000000,
                timeframe='1Min'
            )

    def test_low_must_be_lowest(self):
        """Test that low must be <= open, close, high."""
        with pytest.raises(ValueError, match="low .* must be <= open"):
            MarketBar(
                timestamp=datetime(2024, 1, 1, 9, 30, tzinfo=timezone.utc),
                symbol='SPY',
                open=475.00,
                high=476.00,
                low=476.50,  # low > open (invalid)
                close=475.50,
                volume=1000000,
                timeframe='1Min'
            )

    def test_prices_must_be_positive(self):
        """Test that all OHLC prices must be positive."""
        with pytest.raises(ValueError, match="All OHLC prices must be positive"):
            MarketBar(
                timestamp=datetime(2024, 1, 1, 9, 30, tzinfo=timezone.utc),
                symbol='SPY',
                open=0.0,  # invalid: zero price
                high=476.00,
                low=0.0,
                close=475.50,
                volume=1000000,
                timeframe='1Min'
            )

    def test_volume_must_be_non_negative(self):
        """Test that volume must be non-negative."""
        with pytest.raises(ValueError, match="Volume must be non-negative"):
            MarketBar(
                timestamp=datetime(2024, 1, 1, 9, 30, tzinfo=timezone.utc),
                symbol='SPY',
                open=475.00,
                high=476.00,
                low=474.00,
                close=475.50,
                volume=-1000,  # invalid: negative volume
                timeframe='1Min'
            )

    def test_symbol_must_be_non_empty(self):
        """Test that symbol must be non-empty."""
        with pytest.raises(ValueError, match="Symbol must be non-empty"):
            MarketBar(
                timestamp=datetime(2024, 1, 1, 9, 30, tzinfo=timezone.utc),
                symbol='',  # invalid: empty symbol
                open=475.00,
                high=476.00,
                low=474.00,
                close=475.50,
                volume=1000000,
                timeframe='1Min'
            )

    def test_timeframe_format_validation(self):
        """Test that timeframe must match pattern: <number>(Min|Hour|Day)."""
        # Valid timeframes
        valid_timeframes = ['1Min', '5Min', '15Min', '1Hour', '4Hour', '1Day']
        for tf in valid_timeframes:
            bar = MarketBar(
                timestamp=datetime(2024, 1, 1, 9, 30, tzinfo=timezone.utc),
                symbol='SPY',
                open=475.00,
                high=476.00,
                low=474.00,
                close=475.50,
                volume=1000000,
                timeframe=tf
            )
            assert bar.timeframe == tf

        # Invalid timeframes
        invalid_timeframes = ['1min', '5 Min', 'Daily', '1M', '']
        for tf in invalid_timeframes:
            with pytest.raises(ValueError, match="Invalid timeframe format"):
                MarketBar(
                    timestamp=datetime(2024, 1, 1, 9, 30, tzinfo=timezone.utc),
                    symbol='SPY',
                    open=475.00,
                    high=476.00,
                    low=474.00,
                    close=475.50,
                    volume=1000000,
                    timeframe=tf
                )


class TestMarketBarEdgeCases:
    """Test edge cases for MarketBar."""

    def test_zero_volume_allowed(self):
        """Test that zero volume is allowed (valid during pre-market/after-hours)."""
        bar = MarketBar(
            timestamp=datetime(2024, 1, 1, 9, 30, tzinfo=timezone.utc),
            symbol='SPY',
            open=475.00,
            high=475.00,
            low=475.00,
            close=475.00,
            volume=0,  # zero volume is valid
            timeframe='1Min'
        )
        assert bar.volume == 0

    def test_high_equals_low(self):
        """Test that high can equal low (no price movement)."""
        bar = MarketBar(
            timestamp=datetime(2024, 1, 1, 9, 30, tzinfo=timezone.utc),
            symbol='SPY',
            open=475.00,
            high=475.00,
            low=475.00,  # high == low is valid
            close=475.00,
            volume=1000000,
            timeframe='1Min'
        )
        assert bar.high == bar.low

    def test_large_volume(self):
        """Test that very large volumes are accepted."""
        bar = MarketBar(
            timestamp=datetime(2024, 1, 1, 9, 30, tzinfo=timezone.utc),
            symbol='SPY',
            open=475.00,
            high=476.00,
            low=474.00,
            close=475.50,
            volume=999999999999,  # very large volume
            timeframe='1Min'
        )
        assert bar.volume == 999999999999
