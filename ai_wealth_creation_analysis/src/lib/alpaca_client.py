"""Alpaca API client factory for market data pipeline.

Creates authenticated Alpaca StockHistoricalDataClient instances.
"""

import os
from typing import Optional
from alpaca.data.historical import StockHistoricalDataClient


def create_client(
    api_key: Optional[str] = None,
    secret_key: Optional[str] = None
) -> StockHistoricalDataClient:
    """Create authenticated Alpaca StockHistoricalDataClient.

    Args:
        api_key: Alpaca API key (defaults to ALPACA_API_KEY env var)
        secret_key: Alpaca secret key (defaults to ALPACA_SECRET_KEY env var)

    Returns:
        Configured StockHistoricalDataClient instance

    Raises:
        ValueError: If API credentials are not provided or found in environment

    Example:
        >>> client = create_client()
        >>> # Or with explicit credentials
        >>> client = create_client(api_key="PK...", secret_key="...")
    """
    # Get credentials from args or environment
    api_key = api_key or os.getenv('ALPACA_API_KEY')
    secret_key = secret_key or os.getenv('ALPACA_SECRET_KEY')

    # Validate credentials exist
    if not api_key or not secret_key:
        raise ValueError(
            "Alpaca API credentials not found. "
            "Set ALPACA_API_KEY and ALPACA_SECRET_KEY environment variables, "
            "or create a .env file with these values."
        )

    # Create and return client
    return StockHistoricalDataClient(
        api_key=api_key,
        secret_key=secret_key
    )


def validate_credentials() -> bool:
    """Check if Alpaca credentials are available in environment.

    Returns:
        True if both API key and secret key are set, False otherwise

    Example:
        >>> if not validate_credentials():
        ...     print("Please set ALPACA_API_KEY and ALPACA_SECRET_KEY")
    """
    return bool(os.getenv('ALPACA_API_KEY') and os.getenv('ALPACA_SECRET_KEY'))
