"""Configuration data models for market data pipeline.

Provides dataclasses that mirror the structure of config.yaml.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import List


@dataclass
class AlpacaConfig:
    """Alpaca API configuration.

    Attributes:
        api_key: Alpaca API key (from environment variable)
        secret_key: Alpaca secret key (from environment variable)
        data_url: Alpaca data API endpoint
    """
    api_key: str
    secret_key: str
    data_url: str


@dataclass
class IngestionConfig:
    """Market data ingestion configuration.

    Attributes:
        symbols: List of ticker symbols to download
        start_date: Start of historical period
        end_date: End of historical period
        timeframe: Bar interval (e.g., '1Min', '5Min')
        output_dir: Directory for Parquet files
        compression: Parquet compression algorithm
    """
    symbols: List[str]
    start_date: datetime
    end_date: datetime
    timeframe: str
    output_dir: str
    compression: str


@dataclass
class QualityCheckConfig:
    """Quality check configuration.

    Attributes:
        missing_data_threshold: Maximum acceptable missing data % (0.0 to 1.0)
        outlier_threshold: Intrabar price change % for outlier detection
        auto_report: Auto-generate QC report after ingestion
    """
    missing_data_threshold: float
    outlier_threshold: float
    auto_report: bool


@dataclass
class DataConfig:
    """Complete configuration for market data pipeline.

    Attributes:
        alpaca: Alpaca API configuration
        ingestion: Ingestion parameters
        quality_check: Quality check parameters

    Example:
        >>> config = DataConfig(
        ...     alpaca=AlpacaConfig(
        ...         api_key='PK...',
        ...         secret_key='...',
        ...         data_url='https://data.alpaca.markets'
        ...     ),
        ...     ingestion=IngestionConfig(
        ...         symbols=['SPY', 'QQQ'],
        ...         start_date=datetime(2024, 1, 1),
        ...         end_date=datetime(2024, 12, 31),
        ...         timeframe='1Min',
        ...         output_dir='./data',
        ...         compression='snappy'
        ...     ),
        ...     quality_check=QualityCheckConfig(
        ...         missing_data_threshold=0.05,
        ...         outlier_threshold=0.20,
        ...         auto_report=True
        ...     )
        ... )
    """
    alpaca: AlpacaConfig
    ingestion: IngestionConfig
    quality_check: QualityCheckConfig


def from_dict(config_dict: dict) -> DataConfig:
    """Create DataConfig from dictionary (loaded from YAML).

    Args:
        config_dict: Dictionary from config.yaml

    Returns:
        Populated DataConfig instance

    Example:
        >>> from src.lib.config_loader import load_config
        >>> config_dict = load_config('config.yaml')
        >>> config = from_dict(config_dict)
    """
    # Parse dates
    from dateutil import parser

    start_str = config_dict['ingestion']['date_range']['start']
    end_str = config_dict['ingestion']['date_range']['end']

    # Handle 'today' keyword
    if end_str.lower() == 'today':
        end_date = datetime.now()
    else:
        end_date = parser.parse(end_str)

    start_date = parser.parse(start_str)

    # Get credentials from environment
    import os
    api_key_var = config_dict['alpaca']['credentials_env']['api_key']
    secret_key_var = config_dict['alpaca']['credentials_env']['secret_key']

    api_key = os.getenv(api_key_var)
    secret_key = os.getenv(secret_key_var)

    if not api_key or not secret_key:
        raise ValueError(
            f"Credentials not found in environment: {api_key_var}, {secret_key_var}"
        )

    return DataConfig(
        alpaca=AlpacaConfig(
            api_key=api_key,
            secret_key=secret_key,
            data_url=config_dict['alpaca']['data_url']
        ),
        ingestion=IngestionConfig(
            symbols=config_dict['ingestion']['symbols'],
            start_date=start_date,
            end_date=end_date,
            timeframe=config_dict['ingestion']['timeframe'],
            output_dir=config_dict['ingestion']['output']['directory'],
            compression=config_dict['ingestion']['output']['compression']
        ),
        quality_check=QualityCheckConfig(
            missing_data_threshold=config_dict['quality_check']['missing_data_threshold'],
            outlier_threshold=config_dict['quality_check']['outlier_threshold'],
            auto_report=config_dict['quality_check']['auto_report']
        )
    )
