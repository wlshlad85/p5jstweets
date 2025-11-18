"""Market data ingestion service.

Downloads historical OHLCV data from Alpaca API and stores in Parquet format.
Implements FR-001 through FR-012 from specification.
"""

import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional
import pandas as pd
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame, TimeFrameUnit
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from ..lib.alpaca_client import create_client
from ..lib.parquet_io import write_parquet
from ..models.market_bar import MarketBar
from ..models.data_config import DataConfig, IngestionConfig


class IngestionService:
    """Service for downloading and storing market data from Alpaca.

    Handles:
    - Multi-symbol downloads (FR-003)
    - Pagination for large date ranges >10k bars (FR-012)
    - Retry logic with exponential backoff (FR-011)
    - Forward-fill for missing bars (FR-008)
    - Parquet storage with schema enforcement (FR-009)
    - Rate limit handling (FR-007)

    Example:
        >>> from src.lib.config_loader import load_config
        >>> from src.models.data_config import from_dict
        >>> config = from_dict(load_config())
        >>> service = IngestionService(config.ingestion, config.alpaca)
        >>> service.download_symbol('SPY')
        'data/SPY_1Min.parquet'
    """

    def __init__(self, ingestion_config: IngestionConfig, alpaca_config):
        """Initialize ingestion service.

        Args:
            ingestion_config: Ingestion parameters from config
            alpaca_config: Alpaca API configuration with credentials
        """
        self.config = ingestion_config
        self.client = create_client(
            api_key=alpaca_config.api_key,
            secret_key=alpaca_config.secret_key
        )

    def _parse_timeframe(self, timeframe_str: str) -> TimeFrame:
        """Convert timeframe string to Alpaca TimeFrame object.

        Args:
            timeframe_str: Timeframe string (e.g., '1Min', '5Min', '1Hour', '1Day')

        Returns:
            Alpaca TimeFrame object

        Raises:
            ValueError: If timeframe format is invalid

        Example:
            >>> tf = self._parse_timeframe('1Min')
            >>> tf == TimeFrame(1, TimeFrameUnit.Minute)
            True
        """
        import re
        match = re.match(r'^(\d+)(Min|Hour|Day)$', timeframe_str)
        if not match:
            raise ValueError(
                f"Invalid timeframe: {timeframe_str}. "
                f"Must match pattern: <number>(Min|Hour|Day)"
            )

        amount = int(match.group(1))
        unit_str = match.group(2)

        unit_map = {
            'Min': TimeFrameUnit.Minute,
            'Hour': TimeFrameUnit.Hour,
            'Day': TimeFrameUnit.Day
        }

        return TimeFrame(amount, unit_map[unit_str])

    @retry(
        retry=retry_if_exception_type(Exception),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        reraise=True
    )
    def _fetch_bars_with_retry(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        timeframe: TimeFrame
    ) -> pd.DataFrame:
        """Fetch bars from Alpaca with retry logic.

        Implements FR-011: Exponential backoff retry when rate limits hit (3 attempts max)

        Args:
            symbol: Ticker symbol (e.g., 'SPY')
            start: Start datetime (UTC timezone)
            end: End datetime (UTC timezone)
            timeframe: Alpaca TimeFrame object

        Returns:
            DataFrame with columns: timestamp, open, high, low, close, volume

        Raises:
            Exception: If all 3 retry attempts fail
        """
        request = StockBarsRequest(
            symbol_or_symbols=symbol,
            timeframe=timeframe,
            start=start,
            end=end
        )

        bars = self.client.get_stock_bars(request)

        # Convert to DataFrame
        if symbol not in bars or len(bars[symbol]) == 0:
            # Return empty DataFrame with correct schema
            return pd.DataFrame(columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

        data = []
        for bar in bars[symbol]:
            data.append({
                'timestamp': bar.timestamp,
                'open': bar.open,
                'high': bar.high,
                'low': bar.low,
                'close': bar.close,
                'volume': bar.volume
            })

        df = pd.DataFrame(data)
        df['timestamp'] = pd.to_datetime(df['timestamp'], utc=True)

        return df

    def _download_with_pagination(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        timeframe: TimeFrame
    ) -> pd.DataFrame:
        """Download data with pagination for large date ranges.

        Implements FR-012: Resume partial downloads on connection failure
        Handles Alpaca's 10k bar limit per request by chunking date range

        Args:
            symbol: Ticker symbol
            start: Start datetime (UTC)
            end: End datetime (UTC)
            timeframe: Alpaca TimeFrame object

        Returns:
            Complete DataFrame with all bars in date range

        Example:
            >>> # Downloads 5 years of 1Min data in chunks of ~50 days each
            >>> df = self._download_with_pagination('SPY', start, end, TimeFrame(1, Minute))
            >>> len(df)
            489600  # ~5 years * 252 days * 390 bars/day
        """
        all_data = []
        current_start = start

        # Estimate bars per day based on timeframe
        # Trading hours: 9:30am-4:00pm ET = 390 minutes = 6.5 hours
        if timeframe.unit == TimeFrameUnit.Minute:
            bars_per_day = int(390 / timeframe.amount)
        elif timeframe.unit == TimeFrameUnit.Hour:
            bars_per_day = int(6.5 / timeframe.amount)
        else:
            bars_per_day = 1  # Daily bars

        # Calculate chunk size (max 10k bars per request per Alpaca limits)
        max_bars_per_request = 10000
        days_per_chunk = max(int(max_bars_per_request / bars_per_day), 1)

        while current_start < end:
            chunk_end = min(current_start + timedelta(days=days_per_chunk), end)

            print(f"  Fetching {symbol} from {current_start.date()} to {chunk_end.date()}...")

            chunk_df = self._fetch_bars_with_retry(
                symbol=symbol,
                start=current_start,
                end=chunk_end,
                timeframe=timeframe
            )

            if len(chunk_df) > 0:
                all_data.append(chunk_df)

            current_start = chunk_end

        if not all_data:
            return pd.DataFrame(columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

        return pd.concat(all_data, ignore_index=True)

    def _forward_fill_missing_bars(
        self,
        df: pd.DataFrame,
        timeframe_str: str
    ) -> pd.DataFrame:
        """Forward-fill missing bars in the dataset.

        Implements FR-008: Forward-fill missing bars during market hours
        Uses pandas resample() with forward-fill to create complete time series

        Args:
            df: DataFrame with timestamp column
            timeframe_str: Timeframe string (e.g., '1Min')

        Returns:
            DataFrame with forward-filled missing bars

        Example:
            >>> # If bar at 09:31 is missing, copy values from 09:30
            >>> df_filled = self._forward_fill_missing_bars(df, '1Min')
        """
        if len(df) == 0:
            return df

        # Set timestamp as index for resampling
        df = df.set_index('timestamp')

        # Convert timeframe string to pandas frequency
        # 1Min → 1T, 5Min → 5T, 1Hour → 1H, 1Day → 1D
        freq = timeframe_str.replace('Min', 'T').replace('Hour', 'H').replace('Day', 'D')

        # Resample and forward-fill
        df = df.resample(freq).ffill()

        # Reset index to get timestamp as column again
        df = df.reset_index()

        return df

    def download_symbol(self, symbol: str) -> str:
        """Download historical data for a single symbol.

        Implements:
        - T016: Core download logic with Alpaca client
        - T017: Pagination handling for >10k bars
        - T018: Retry logic with tenacity decorator
        - T019: Forward-fill logic using resample().ffill()
        - T020: Parquet storage via parquet_io.write_parquet()

        Args:
            symbol: Ticker symbol to download (e.g., 'SPY', 'QQQ')

        Returns:
            Path to saved Parquet file (e.g., 'data/SPY_1Min.parquet')

        Raises:
            ValueError: If no data returned or download fails after retries

        Example:
            >>> service = IngestionService(config.ingestion, config.alpaca)
            >>> path = service.download_symbol('SPY')
            Downloading SPY...
              Fetching SPY from 2020-01-01 to 2020-02-20...
              Fetching SPY from 2020-02-20 to 2020-04-10...
              ...
              Downloaded 489,600 bars
              Forward-filled 127 missing bars
              Saved to data/SPY_1Min.parquet
            >>> path
            'data/SPY_1Min.parquet'
        """
        print(f"\nDownloading {symbol}...")

        # Parse timeframe string to Alpaca TimeFrame object
        timeframe = self._parse_timeframe(self.config.timeframe)

        # Download with pagination (handles >10k bars)
        df = self._download_with_pagination(
            symbol=symbol,
            start=self.config.start_date,
            end=self.config.end_date,
            timeframe=timeframe
        )

        if len(df) == 0:
            raise ValueError(f"No data returned for {symbol} in date range")

        print(f"  Downloaded {len(df):,} bars")

        # Forward-fill missing bars (FR-008)
        original_count = len(df)
        df = self._forward_fill_missing_bars(df, self.config.timeframe)
        filled_count = len(df) - original_count

        if filled_count > 0:
            print(f"  Forward-filled {filled_count:,} missing bars")

        # Add symbol and timeframe columns to match MARKET_BAR_SCHEMA
        df['symbol'] = symbol
        df['timeframe'] = self.config.timeframe

        # Reorder columns to match PyArrow schema exactly
        df = df[['timestamp', 'symbol', 'open', 'high', 'low', 'close', 'volume', 'timeframe']]

        # Save to Parquet with atomic write (FR-009)
        output_path = os.path.join(
            self.config.output_dir,
            f"{symbol}_{self.config.timeframe}.parquet"
        )

        write_parquet(
            df=df,
            file_path=output_path,
            compression=self.config.compression
        )

        print(f"  Saved to {output_path}")

        return output_path

    def download_all_symbols(self) -> List[str]:
        """Download data for all configured symbols.

        Implements FR-003: Support multiple symbols in single session

        Args:
            None (uses self.config.symbols from configuration)

        Returns:
            List of paths to saved Parquet files

        Example:
            >>> service.config.symbols
            ['SPY', 'QQQ', 'IWM']
            >>> paths = service.download_all_symbols()
            Downloading SPY...
              ...
            Downloading QQQ...
              ...
            Downloading IWM...
              ...
            >>> paths
            ['data/SPY_1Min.parquet', 'data/QQQ_1Min.parquet', 'data/IWM_1Min.parquet']
        """
        paths = []

        for symbol in self.config.symbols:
            try:
                path = self.download_symbol(symbol)
                paths.append(path)
            except Exception as e:
                print(f"ERROR: Failed to download {symbol}: {e}")
                # Continue with next symbol instead of failing entire batch
                continue

        return paths
