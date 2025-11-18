"""Data quality checking service.

Validates market data for missing bars, outliers, and schema compliance.
Implements FR-004, FR-006, FR-010 from specification.
"""

import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple
import pandas as pd
import json

from ..lib.parquet_io import read_parquet, validate_parquet_schema
from ..models.data_config import QualityCheckConfig


class QualityCheckResult:
    """Results from quality check analysis.

    Attributes:
        symbol: Ticker symbol checked
        file_path: Path to Parquet file
        total_bars: Total number of bars in dataset
        missing_bars: Number of missing bars detected
        missing_percentage: Percentage of missing bars (0.0 to 1.0)
        outliers: List of (timestamp, price_change) tuples for detected outliers
        schema_valid: Whether Parquet schema matches MARKET_BAR_SCHEMA
        passed: Overall pass/fail status
        checks: Dictionary of individual check results
    """

    def __init__(
        self,
        symbol: str,
        file_path: str,
        total_bars: int,
        missing_bars: int,
        missing_percentage: float,
        outliers: List[Tuple[datetime, float]],
        schema_valid: bool,
        passed: bool,
        checks: Dict[str, bool]
    ):
        self.symbol = symbol
        self.file_path = file_path
        self.total_bars = total_bars
        self.missing_bars = missing_bars
        self.missing_percentage = missing_percentage
        self.outliers = outliers
        self.schema_valid = schema_valid
        self.passed = passed
        self.checks = checks

    def to_dict(self) -> dict:
        """Convert result to dictionary for JSON serialization."""
        return {
            'symbol': self.symbol,
            'file_path': self.file_path,
            'total_bars': self.total_bars,
            'missing_bars': self.missing_bars,
            'missing_percentage': self.missing_percentage,
            'outliers_count': len(self.outliers),
            'outliers': [
                {
                    'timestamp': ts.isoformat(),
                    'price_change_pct': round(change * 100, 2)
                }
                for ts, change in self.outliers[:10]  # Limit to first 10 for brevity
            ],
            'schema_valid': self.schema_valid,
            'passed': self.passed,
            'checks': self.checks
        }

    def __str__(self) -> str:
        """Human-readable summary."""
        status = "✅ PASSED" if self.passed else "❌ FAILED"
        return (
            f"{status} - {self.symbol}\n"
            f"  Total bars: {self.total_bars:,}\n"
            f"  Missing: {self.missing_bars:,} ({self.missing_percentage:.2%})\n"
            f"  Outliers: {len(self.outliers)}\n"
            f"  Schema valid: {self.schema_valid}"
        )


class QualityChecker:
    """Service for checking data quality of downloaded market data.

    Implements:
    - Missing data detection (FR-004)
    - Outlier detection (FR-006)
    - Schema validation (FR-010)
    - Quality check reports (FR-010)

    Example:
        >>> from src.lib.config_loader import load_config
        >>> from src.models.data_config import from_dict
        >>> config = from_dict(load_config())
        >>> checker = QualityChecker(config.quality_check)
        >>> result = checker.check_file('data/SPY_1Min.parquet')
        >>> print(result)
        ✅ PASSED - SPY
          Total bars: 489,600
          Missing: 0 (0.00%)
          Outliers: 0
          Schema valid: True
    """

    def __init__(self, config: QualityCheckConfig):
        """Initialize quality checker.

        Args:
            config: Quality check configuration with thresholds
        """
        self.config = config

    def check_file(self, file_path: str) -> QualityCheckResult:
        """Run quality checks on a single Parquet file.

        Implements T026-T031:
        - T026: Load Parquet file and validate schema
        - T027: Check for missing bars in expected trading hours
        - T028: Detect outliers (intrabar price changes > threshold)
        - T029: Compare against quality thresholds
        - T030: Generate pass/fail decision
        - T031: Return QualityCheckResult object

        Args:
            file_path: Path to Parquet file to check

        Returns:
            QualityCheckResult with detailed findings

        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file is corrupted or invalid

        Example:
            >>> result = checker.check_file('data/SPY_1Min.parquet')
            >>> if not result.passed:
            ...     print(f"Quality issues found: {result.checks}")
        """
        # T026: Validate schema
        schema_valid = validate_parquet_schema(file_path)

        # Load data
        df = read_parquet(file_path)

        if len(df) == 0:
            raise ValueError(f"Empty dataset in {file_path}")

        # Extract symbol from filename or data
        symbol = df['symbol'].iloc[0] if 'symbol' in df else Path(file_path).stem.split('_')[0]

        # T027: Check for missing bars
        missing_bars, missing_percentage = self._check_missing_bars(df)

        # T028: Detect outliers
        outliers = self._detect_outliers(df)

        # T029-T030: Compare against thresholds and determine pass/fail
        checks = {
            'schema_valid': schema_valid,
            'missing_data_acceptable': missing_percentage <= self.config.missing_data_threshold,
            'outliers_acceptable': len(outliers) == 0  # Any outlier is a concern
        }

        passed = all(checks.values())

        # T031: Return result object
        return QualityCheckResult(
            symbol=symbol,
            file_path=file_path,
            total_bars=len(df),
            missing_bars=missing_bars,
            missing_percentage=missing_percentage,
            outliers=outliers,
            schema_valid=schema_valid,
            passed=passed,
            checks=checks
        )

    def _check_missing_bars(self, df: pd.DataFrame) -> Tuple[int, float]:
        """Check for missing bars in the time series.

        Implements FR-004: Detect missing data during trading hours
        Uses pandas date_range to create complete expected timeline,
        then compares against actual data.

        Args:
            df: DataFrame with timestamp column

        Returns:
            Tuple of (missing_count, missing_percentage)

        Example:
            >>> df = pd.read_parquet('data/SPY_1Min.parquet')
            >>> missing, pct = self._check_missing_bars(df)
            >>> print(f"{missing} missing bars ({pct:.2%})")
            127 missing bars (0.03%)
        """
        if len(df) == 0:
            return 0, 0.0

        # Get timeframe from data
        timeframe = df['timeframe'].iloc[0]

        # Convert timeframe to pandas frequency
        freq = timeframe.replace('Min', 'T').replace('Hour', 'H').replace('Day', 'D')

        # Get actual time range
        start = df['timestamp'].min()
        end = df['timestamp'].max()

        # Generate expected complete timeline
        # Note: This includes all timestamps, not just market hours
        # For more accurate market hours checking, would need market calendar
        expected_range = pd.date_range(start=start, end=end, freq=freq)

        # Count missing bars
        actual_timestamps = set(df['timestamp'])
        expected_timestamps = set(expected_range)
        missing_timestamps = expected_timestamps - actual_timestamps

        missing_count = len(missing_timestamps)
        total_expected = len(expected_timestamps)

        missing_percentage = missing_count / total_expected if total_expected > 0 else 0.0

        return missing_count, missing_percentage

    def _detect_outliers(self, df: pd.DataFrame) -> List[Tuple[datetime, float]]:
        """Detect outliers based on intrabar price movements.

        Implements FR-006: Identify outliers (intrabar price change > threshold)
        Checks for abnormal price movements within a single bar (high-low range).

        Args:
            df: DataFrame with OHLCV data

        Returns:
            List of (timestamp, price_change_pct) tuples for outliers

        Example:
            >>> outliers = self._detect_outliers(df)
            >>> for ts, change in outliers:
            ...     print(f"{ts}: {change:.2%} intrabar move")
            2024-01-15 09:45:00: 25.3% intrabar move  # Flash crash detected
        """
        outliers = []

        for idx, row in df.iterrows():
            # Calculate intrabar price change percentage
            # (high - low) / close
            price_range = row['high'] - row['low']
            price_change_pct = price_range / row['close'] if row['close'] > 0 else 0.0

            # Check against threshold (FR-006)
            if price_change_pct > self.config.outlier_threshold:
                outliers.append((row['timestamp'], price_change_pct))

        return outliers

    def check_directory(self, directory: str) -> List[QualityCheckResult]:
        """Run quality checks on all Parquet files in a directory.

        Args:
            directory: Directory containing Parquet files

        Returns:
            List of QualityCheckResult for each file

        Example:
            >>> results = checker.check_directory('data/')
            >>> failed = [r for r in results if not r.passed]
            >>> print(f"{len(failed)} files failed quality checks")
        """
        results = []
        parquet_files = Path(directory).glob('*.parquet')

        for file_path in parquet_files:
            try:
                result = self.check_file(str(file_path))
                results.append(result)
            except Exception as e:
                print(f"ERROR: Failed to check {file_path}: {e}")
                continue

        return results

    def generate_report(
        self,
        results: List[QualityCheckResult],
        output_path: str
    ) -> None:
        """Generate quality check report in JSON format.

        Implements T032-T033: Generate structured QC report

        Args:
            results: List of QualityCheckResult objects
            output_path: Path to save JSON report

        Example:
            >>> results = checker.check_directory('data/')
            >>> checker.generate_report(results, 'reports/quality_check.json')
        """
        # Create report directory if needed
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        # Build report structure
        report = {
            'timestamp': datetime.now().isoformat(),
            'total_files': len(results),
            'passed': sum(1 for r in results if r.passed),
            'failed': sum(1 for r in results if not r.passed),
            'results': [r.to_dict() for r in results]
        }

        # Write JSON report
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2)

        print(f"Quality check report saved to {output_path}")

    def print_summary(self, results: List[QualityCheckResult]) -> None:
        """Print summary of quality check results to console.

        Implements T034: Console summary output

        Args:
            results: List of QualityCheckResult objects

        Example:
            >>> results = checker.check_directory('data/')
            >>> checker.print_summary(results)

            Quality Check Summary
            =====================
            Total files: 50
            Passed: 48 (96.0%)
            Failed: 2 (4.0%)

            Failed Files:
            ❌ FAILED - AAPL
              Total bars: 489,600
              Missing: 3,127 (0.64%)
              Outliers: 0
              Schema valid: True
        """
        print("\n" + "=" * 60)
        print("Quality Check Summary")
        print("=" * 60)

        total = len(results)
        passed = sum(1 for r in results if r.passed)
        failed = total - passed

        print(f"Total files: {total}")
        print(f"Passed: {passed} ({passed/total*100:.1f}%)" if total > 0 else "Passed: 0")
        print(f"Failed: {failed} ({failed/total*100:.1f}%)" if total > 0 else "Failed: 0")

        # Show failed files
        failed_results = [r for r in results if not r.passed]
        if failed_results:
            print("\nFailed Files:")
            for result in failed_results:
                print(result)

        # Show summary statistics
        if results:
            total_bars = sum(r.total_bars for r in results)
            total_missing = sum(r.missing_bars for r in results)
            total_outliers = sum(len(r.outliers) for r in results)

            print("\nOverall Statistics:")
            print(f"  Total bars: {total_bars:,}")
            print(f"  Total missing: {total_missing:,} ({total_missing/total_bars*100:.2f}%)" if total_bars > 0 else "  Total missing: 0")
            print(f"  Total outliers: {total_outliers}")

        print("=" * 60 + "\n")
