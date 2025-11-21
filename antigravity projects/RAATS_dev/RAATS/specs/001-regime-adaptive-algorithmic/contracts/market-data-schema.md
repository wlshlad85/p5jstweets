# Market Data Schema

**Purpose**: Defines the structure and validation rules for OHLCV market data.

## Parquet Schema

```python
{
    "timestamp": "datetime64[ns, UTC]",  # Primary key
    "open": "float64",                   # > 0
    "high": "float64",                   # >= max(open, close)
    "low": "float64",                    # <= min(open, close)
    "close": "float64",                  # > 0
    "volume": "float64"                  # >= 0
}
```

## Validation Rules

1. **Timestamp**:
   - MUST be timezone-aware (UTC)
   - MUST be unique (no duplicate timestamps)
   - MUST be sorted in ascending order

2. **Price Constraints**:
   - `open > 0`
   - `high > 0`
   - `low > 0`
   - `close > 0`
   - `high >= max(open, close)`
   - `low <= min(open, close)`

3. **Volume**:
   - `volume >= 0`

4. **Data Quality**:
   - No NULL values allowed
   - Gaps (missing bars) MUST NOT exceed 10% of rolling window
   - Outlier detection: Flag bars where `(high - low) / close > 0.5` (50% range)

## Example (JSON representation)

```json
{
    "timestamp": "2025-11-21T12:00:00Z",
    "open": 45000.50,
    "high": 45200.75,
    "low": 44950.25,
    "close": 45100.00,
    "volume": 123.456
}
```

## Loading Pattern (Python)

```python
import pandas as pd

def load_market_data(symbol: str, timeframe: str) -> pd.DataFrame:
    """
    Load OHLCV data from Parquet.
    
    Args:
        symbol: Asset symbol (e.g., "BTC-USD")
        timeframe: Bar timeframe (e.g., "1h")
    
    Returns:
        DataFrame with validated OHLCV data
    """
    path = f"data/{symbol}/{timeframe}.parquet"
    df = pd.read_parquet(path)
    
    # Validate schema
    assert df.index.tz is not None, "Timestamp must be timezone-aware"
    assert (df['high'] >= df[['open', 'close']].max(axis=1)).all()
    assert (df['low'] <= df[['open', 'close']].min(axis=1)).all()
    assert (df['volume'] >= 0).all()
    
    return df
```
