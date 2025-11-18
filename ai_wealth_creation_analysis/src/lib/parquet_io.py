"""Parquet I/O utilities with schema enforcement.

Provides functions for reading and writing Parquet files with strict schema validation.
"""

import os
from pathlib import Path
from typing import Optional
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq


# Define strict schema for market bar data
MARKET_BAR_SCHEMA = pa.schema([
    ('timestamp', pa.timestamp('ns', tz='UTC')),
    ('symbol', pa.string()),
    ('open', pa.float64()),
    ('high', pa.float64()),
    ('low', pa.float64()),
    ('close', pa.float64()),
    ('volume', pa.int64()),
    ('timeframe', pa.string())
])


def write_parquet(
    df: pd.DataFrame,
    file_path: str,
    schema: pa.Schema = MARKET_BAR_SCHEMA,
    compression: str = 'snappy'
) -> None:
    """Write DataFrame to Parquet file with schema validation and atomic writes.

    Args:
        df: DataFrame to write
        file_path: Destination file path
        schema: PyArrow schema for validation (defaults to MARKET_BAR_SCHEMA)
        compression: Compression algorithm ('snappy', 'gzip', 'none')

    Raises:
        ValueError: If DataFrame doesn't match schema
        OSError: If write fails

    Example:
        >>> df = pd.DataFrame({
        ...     'timestamp': pd.date_range('2024-01-01', periods=10, freq='1min', tz='UTC'),
        ...     'symbol': ['SPY'] * 10,
        ...     'open': [100.0] * 10,
        ...     # ... other OHLCV columns
        ... })
        >>> write_parquet(df, 'data/SPY_1Min.parquet')
    """
    # Ensure output directory exists
    Path(file_path).parent.mkdir(parents=True, exist_ok=True)

    # Convert DataFrame to PyArrow Table with schema enforcement
    try:
        table = pa.Table.from_pandas(df, schema=schema)
    except pa.ArrowInvalid as e:
        raise ValueError(f"DataFrame schema doesn't match required schema: {e}")

    # Atomic write: write to temp file then rename
    temp_path = f"{file_path}.tmp"
    try:
        pq.write_table(
            table,
            temp_path,
            compression=compression,
            use_dictionary=True,  # Enable dictionary encoding for efficiency
            write_statistics=True  # Enable column statistics for faster queries
        )
        # Atomic rename (POSIX atomic on same filesystem)
        os.replace(temp_path, file_path)
    except Exception as e:
        # Clean up temp file on error
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise OSError(f"Failed to write Parquet file {file_path}: {e}")


def read_parquet(
    file_path: str,
    columns: Optional[list] = None
) -> pd.DataFrame:
    """Read Parquet file into DataFrame.

    Args:
        file_path: Path to Parquet file
        columns: Optional list of columns to read (None = all columns)

    Returns:
        DataFrame with data from Parquet file

    Raises:
        FileNotFoundError: If file doesn't exist
        ValueError: If file is corrupted or invalid

    Example:
        >>> df = read_parquet('data/SPY_1Min.parquet')
        >>> # Or read specific columns only
        >>> df = read_parquet('data/SPY_1Min.parquet', columns=['timestamp', 'close'])
    """
    if not Path(file_path).exists():
        raise FileNotFoundError(f"Parquet file not found: {file_path}")

    try:
        df = pd.read_parquet(file_path, columns=columns)
        return df
    except Exception as e:
        raise ValueError(f"Failed to read Parquet file {file_path}: {e}")


def validate_parquet_schema(file_path: str, schema: pa.Schema = MARKET_BAR_SCHEMA) -> bool:
    """Validate that Parquet file matches expected schema.

    Args:
        file_path: Path to Parquet file
        schema: Expected PyArrow schema

    Returns:
        True if schema matches, False otherwise

    Example:
        >>> if not validate_parquet_schema('data/SPY_1Min.parquet'):
        ...     print("Schema mismatch - file may be corrupted")
    """
    try:
        parquet_file = pq.ParquetFile(file_path)
        file_schema = parquet_file.schema_arrow

        # Compare field names and types
        if len(file_schema) != len(schema):
            return False

        for file_field, schema_field in zip(file_schema, schema):
            if file_field.name != schema_field.name:
                return False
            if file_field.type != schema_field.type:
                return False

        return True
    except Exception:
        return False
