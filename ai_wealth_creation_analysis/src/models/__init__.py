"""Data models for market data pipeline.

This module contains dataclasses representing core entities:
- MarketBar: Single OHLCV bar
- DataConfig: Configuration object
- QualityReport: QC results
"""

# Will be populated when models are implemented
__all__ = [
    'MarketBar',
    'DataConfig',
    'AlpacaConfig',
    'IngestionConfig',
    'QualityCheckConfig',
    'QualityReport',
    'OutlierBar',
    'MissingDataRange',
]
