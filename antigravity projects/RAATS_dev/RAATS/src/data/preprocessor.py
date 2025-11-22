"""RAATS Data Preprocessing Module

Handles data quality: forward-fill gaps, validate completeness per FR-013.
"""
from typing import Tuple
import pandas as pd
import numpy as np
import logging

logger = logging.getLogger(__name__)


class DataPreprocessor:
    """Preprocess OHLCV data with gap handling and validation."""
    
    def __init__(
        self,
        forward_fill_limit: int = 3,
        gap_threshold: float = 0.10,
        window_size: int = 100
    ):
        """Initialize preprocessor with data quality parameters.
        
        Args:
            forward_fill_limit: Max consecutive bars to forward-fill (FR-013: ≤3)
            gap_threshold: Max fraction of missing bars in rolling window (FR-013: 0.10)
            window_size: Rolling window size for gap detection (100 bars)
        """
        self.forward_fill_limit = forward_fill_limit
        self.gap_threshold = gap_threshold
        self.window_size = window_size
        
    def process(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, dict]:
        """Process OHLCV data with gap handling and validation.
        
        Args:
            df: Raw OHLCV DataFrame with DatetimeIndex
            
        Returns:
            Tuple of (processed_df, quality_report)
            - processed_df: Cleaned data with forward-filled gaps
            - quality_report: Dict with gap stats and validation results
            
        Raises:
            ValueError: If data quality fails validation (>10% missing in window)
        """
        df = df.copy()
        original_len = len(df)
        quality_report = {
            'original_bars': original_len,
            'gaps_filled': 0,
            'gaps_remaining': 0,
            'max_consecutive_gap': 0,
            'validation_passed': True,
            'rejected_windows': []
        }
        
        # Detect gaps (missing timestamps in regular interval)
        expected_freq = pd.infer_freq(df.index[:min(100, len(df))])
        if expected_freq:
            # Create complete date range
            full_range = pd.date_range(
                start=df.index.min(),
                end=df.index.max(),
                freq=expected_freq
            )
            
            # Reindex to fill gaps with NaN
            df = df.reindex(full_range)
            gaps_created = df['close'].isna().sum()
            logger.info(f"Detected {gaps_created} missing bars in date range")
        
        # Forward-fill with limit
        if self.forward_fill_limit > 0:
            before_fill = df['close'].isna().sum()
            df = df.fillna(method='ffill', limit=self.forward_fill_limit)
            after_fill = df['close'].isna().sum()
            quality_report['gaps_filled'] = before_fill - after_fill
            quality_report['gaps_remaining'] = after_fill
            
            if quality_report['gaps_filled'] > 0:
                logger.info(
                    f"Forward-filled {quality_report['gaps_filled']} gaps "
                    f"(limit={self.forward_fill_limit} bars)"
                )
        
        # Calculate max consecutive gap
        is_na = df['close'].isna()
        consecutive_gaps = is_na.groupby((~is_na).cumsum()).cumsum()
        quality_report['max_consecutive_gap'] = int(consecutive_gaps.max()) if len(consecutive_gaps) > 0 else 0
        
        # Validate rolling window completeness (FR-013: reject if >10% missing)
        if len(df) >= self.window_size:
            rolling_missing = (
                df['close']
                .isna()
                .rolling(window=self.window_size, min_periods=1)
                .sum()
            )
            rolling_missing_pct = rolling_missing / self.window_size
            
            # Find windows exceeding threshold
            bad_windows = rolling_missing_pct > self.gap_threshold
            if bad_windows.any():
                quality_report['validation_passed'] = False
                bad_indices = df.index[bad_windows].tolist()
                quality_report['rejected_windows'] = [
                    str(idx) for idx in bad_indices[:10]  # Limit to first 10
                ]
                
                raise ValueError(
                    f"Data quality validation failed: {bad_windows.sum()} windows "
                    f"have >{self.gap_threshold*100:.0f}% missing bars\n"
                    f"First rejected window: {bad_indices[0]}\n"
                    f"Max missing in window: {rolling_missing_pct.max()*100:.1f}%\n"
                    f"Threshold: {self.gap_threshold*100:.0f}%"
                )
        
        # Drop any remaining NaN rows
        before_drop = len(df)
        df = df.dropna()
        dropped = before_drop - len(df)
        if dropped > 0:
            logger.warning(f"Dropped {dropped} rows with NaN values after forward-fill")
        
        quality_report['final_bars'] = len(df)
        quality_report['total_dropped'] = original_len - len(df)
        
        return df, quality_report
    
    def validate_completeness(self, df: pd.DataFrame) -> bool:
        """Quick validation check without processing.
        
        Args:
            df: DataFrame to validate
            
        Returns:
            True if data quality is acceptable, False otherwise
        """
        try:
            _, report = self.process(df)
            return report['validation_passed']
        except ValueError:
            return False
