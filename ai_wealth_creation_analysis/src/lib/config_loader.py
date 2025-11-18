"""Configuration loader for market data pipeline.

Loads and validates YAML configuration with environment variable support.
"""

import os
import re
from pathlib import Path
from typing import Any, Dict
import yaml
from dotenv import load_dotenv


def load_config(config_path: str = "config.yaml") -> Dict[str, Any]:
    """Load configuration from YAML file with environment variable expansion.

    Args:
        config_path: Path to config.yaml file

    Returns:
        Dictionary containing parsed configuration

    Raises:
        FileNotFoundError: If config file doesn't exist
        ValueError: If configuration is invalid
    """
    # Load environment variables from .env file
    load_dotenv()

    # Check config file exists
    if not Path(config_path).exists():
        raise FileNotFoundError(
            f"Configuration file not found: {config_path}\n"
            f"Copy config.example.yaml to {config_path} and customize it."
        )

    # Load YAML
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    # Expand environment variables
    config = _expand_env_vars(config)

    # Validate configuration structure
    _validate_config(config)

    return config


def _expand_env_vars(obj: Any) -> Any:
    """Recursively expand environment variables in configuration.

    Supports ${VAR_NAME} and ${VAR_NAME:-default} syntax.

    Args:
        obj: Configuration object (dict, list, str, etc.)

    Returns:
        Object with environment variables expanded
    """
    if isinstance(obj, dict):
        return {k: _expand_env_vars(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [_expand_env_vars(item) for item in obj]
    elif isinstance(obj, str):
        # Pattern: ${VAR_NAME} or ${VAR_NAME:-default}
        pattern = r'\$\{([^}:]+)(?::-([^}]+))?\}'

        def replacer(match):
            var_name = match.group(1)
            default_value = match.group(2)
            value = os.getenv(var_name)

            if value is None:
                if default_value is not None:
                    return default_value
                else:
                    raise ValueError(
                        f"Environment variable ${{{var_name}}} not set and no default provided"
                    )
            return value

        return re.sub(pattern, replacer, obj)
    else:
        return obj


def _validate_config(config: Dict[str, Any]) -> None:
    """Validate configuration structure and values.

    Args:
        config: Parsed configuration dictionary

    Raises:
        ValueError: If configuration is invalid
    """
    # Check required top-level keys
    required_keys = ['alpaca', 'ingestion', 'quality_check']
    for key in required_keys:
        if key not in config:
            raise ValueError(f"Missing required config section: {key}")

    # Validate alpaca section
    alpaca = config['alpaca']
    if 'credentials_env' not in alpaca:
        raise ValueError("Missing alpaca.credentials_env section")

    # Validate ingestion section
    ingestion = config['ingestion']

    # Non-empty symbols list
    if not ingestion.get('symbols') or not isinstance(ingestion['symbols'], list):
        raise ValueError("ingestion.symbols must be a non-empty list")

    # Valid date range
    date_range = ingestion.get('date_range', {})
    if 'start' not in date_range or 'end' not in date_range:
        raise ValueError("ingestion.date_range must have 'start' and 'end' keys")

    # Valid timeframe
    timeframe = ingestion.get('timeframe', '')
    if not re.match(r'^\d+(Min|Hour|Day)$', timeframe):
        raise ValueError(
            f"Invalid timeframe: {timeframe}. "
            f"Must match pattern: <number>(Min|Hour|Day), e.g., 1Min, 5Hour, 1Day"
        )

    # Valid compression
    compression = ingestion.get('output', {}).get('compression', 'snappy')
    if compression not in ['snappy', 'gzip', 'none']:
        raise ValueError(f"Invalid compression: {compression}. Must be snappy, gzip, or none")

    # Validate quality_check section
    qc = config['quality_check']

    # Missing data threshold
    threshold = qc.get('missing_data_threshold')
    if threshold is None or not (0.0 <= threshold <= 1.0):
        raise ValueError(
            f"quality_check.missing_data_threshold must be between 0.0 and 1.0, got: {threshold}"
        )

    # Outlier threshold
    outlier_threshold = qc.get('outlier_threshold')
    if outlier_threshold is None or not (0.0 <= outlier_threshold <= 1.0):
        raise ValueError(
            f"quality_check.outlier_threshold must be between 0.0 and 1.0, got: {outlier_threshold}"
        )
