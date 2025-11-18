"""Utility functions for market data pipeline.

This module contains utility functions:
- config_loader: Load and validate configuration
- alpaca_client: Create Alpaca API client
- parquet_io: Read/write Parquet files with schema enforcement
"""

# Will be populated when utilities are implemented
__all__ = [
    'load_config',
    'create_client',
    'write_parquet',
    'read_parquet',
    'MARKET_BAR_SCHEMA',
]
