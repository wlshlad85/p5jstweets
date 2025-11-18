"""Tests for QualityChecker service.

Tests missing data detection, outlier detection, and quality thresholds.
"""

import pytest
import pandas as pd
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import os

from src.services.quality_check import QualityChecker, QualityCheckResult
from src.models.data_config import QualityCheckConfig
from src.lib.parquet_io import write_parquet


@pytest.fixture
def quality_config():
    """Create standard quality check configuration."""
    return QualityCheckConfig(
        missing_data_threshold=0.05,  # 5% missing data allowed
        outlier_threshold=0.20,  # 20% intrabar movement triggers outlier
        auto_report=True
    )


@pytest.fixture
def sample_dataframe():
    """Create sample OHLCV DataFrame for testing."""
    timestamps = pd.date_range('2024-01-01 09:30', periods=10, freq='1min', tz='UTC')

    return pd.DataFrame({
        'timestamp': timestamps,
        'symbol': ['SPY'] * 10,
        'open': [475.0] * 10,
        'high': [476.0] * 10,
        'low': [474.0] * 10,
        'close': [475.5] * 10,
        'volume': [1000000] * 10,
        'timeframe': ['1Min'] * 10
    })


class TestQualityChecker:
    """Test QualityChecker service methods."""

    def test_checker_initialization(self, quality_config):
        """Test that QualityChecker initializes with config."""
        checker = QualityChecker(quality_config)
        assert checker.config.missing_data_threshold == 0.05
        assert checker.config.outlier_threshold == 0.20

    def test_check_missing_bars_none_missing(self, quality_config, sample_dataframe):
        """Test missing bar detection when no bars are missing."""
        checker = QualityChecker(quality_config)
        missing_count, missing_pct = checker._check_missing_bars(sample_dataframe)

        # With complete 1-minute data, should have no missing bars
        assert missing_count == 0
        assert missing_pct == 0.0

    def test_check_missing_bars_with_gap(self, quality_config):
        """Test missing bar detection when there's a gap in the data."""
        # Create data with a gap (skip timestamp at 09:35)
        timestamps = [
            datetime(2024, 1, 1, 9, 30, tzinfo=timezone.utc),
            datetime(2024, 1, 1, 9, 31, tzinfo=timezone.utc),
            datetime(2024, 1, 1, 9, 32, tzinfo=timezone.utc),
            # MISSING: 09:33
            datetime(2024, 1, 1, 9, 34, tzinfo=timezone.utc),
            datetime(2024, 1, 1, 9, 35, tzinfo=timezone.utc),
        ]

        df = pd.DataFrame({
            'timestamp': timestamps,
            'symbol': ['SPY'] * 5,
            'open': [475.0] * 5,
            'high': [476.0] * 5,
            'low': [474.0] * 5,
            'close': [475.5] * 5,
            'volume': [1000000] * 5,
            'timeframe': ['1Min'] * 5
        })

        checker = QualityChecker(quality_config)
        missing_count, missing_pct = checker._check_missing_bars(df)

        # Should detect 1 missing bar out of 6 expected (09:30-09:35 = 6 bars)
        assert missing_count == 1
        assert missing_pct > 0.0

    def test_detect_outliers_none(self, quality_config, sample_dataframe):
        """Test outlier detection when no outliers present."""
        checker = QualityChecker(quality_config)
        outliers = checker._detect_outliers(sample_dataframe)

        # With high=476, low=474, close=475.5:
        # intrabar change = (476-474)/475.5 = 0.0042 (0.42%) < 20% threshold
        assert len(outliers) == 0

    def test_detect_outliers_with_outlier(self, quality_config):
        """Test outlier detection when outlier is present."""
        # Create data with one outlier bar (flash crash)
        df = pd.DataFrame({
            'timestamp': pd.date_range('2024-01-01 09:30', periods=3, freq='1min', tz='UTC'),
            'symbol': ['SPY'] * 3,
            'open': [475.0, 475.0, 475.0],
            'high': [476.0, 570.0, 476.0],  # Huge spike at 09:31
            'low': [474.0, 380.0, 474.0],   # Huge drop at 09:31
            'close': [475.5, 475.5, 475.5],
            'volume': [1000000] * 3,
            'timeframe': ['1Min'] * 3
        })

        checker = QualityChecker(quality_config)
        outliers = checker._detect_outliers(df)

        # Should detect the 09:31 bar as outlier
        # intrabar change = (570-380)/475.5 = 0.3996 (39.96%) > 20% threshold
        assert len(outliers) == 1
        assert outliers[0][1] > quality_config.outlier_threshold

    def test_check_file_pass(self, quality_config, sample_dataframe):
        """Test check_file when all checks pass."""
        # Create temp Parquet file
        with tempfile.TemporaryDirectory() as tmpdir:
            file_path = os.path.join(tmpdir, 'SPY_1Min.parquet')
            write_parquet(sample_dataframe, file_path)

            checker = QualityChecker(quality_config)
            result = checker.check_file(file_path)

            assert isinstance(result, QualityCheckResult)
            assert result.symbol == 'SPY'
            assert result.passed is True
            assert result.total_bars == 10
            assert result.schema_valid is True

    def test_check_file_fail_outliers(self, quality_config):
        """Test check_file when outliers cause failure."""
        # Create data with outlier
        df = pd.DataFrame({
            'timestamp': pd.date_range('2024-01-01 09:30', periods=3, freq='1min', tz='UTC'),
            'symbol': ['SPY'] * 3,
            'open': [475.0, 475.0, 475.0],
            'high': [476.0, 600.0, 476.0],  # Flash crash
            'low': [474.0, 350.0, 474.0],
            'close': [475.5, 475.5, 475.5],
            'volume': [1000000] * 3,
            'timeframe': ['1Min'] * 3
        })

        with tempfile.TemporaryDirectory() as tmpdir:
            file_path = os.path.join(tmpdir, 'SPY_1Min.parquet')
            write_parquet(df, file_path)

            checker = QualityChecker(quality_config)
            result = checker.check_file(file_path)

            assert result.passed is False
            assert len(result.outliers) > 0
            assert result.checks['outliers_acceptable'] is False


class TestQualityCheckResult:
    """Test QualityCheckResult dataclass."""

    def test_result_to_dict(self, quality_config, sample_dataframe):
        """Test QualityCheckResult.to_dict() serialization."""
        with tempfile.TemporaryDirectory() as tmpdir:
            file_path = os.path.join(tmpdir, 'SPY_1Min.parquet')
            write_parquet(sample_dataframe, file_path)

            checker = QualityChecker(quality_config)
            result = checker.check_file(file_path)
            result_dict = result.to_dict()

            assert isinstance(result_dict, dict)
            assert 'symbol' in result_dict
            assert 'total_bars' in result_dict
            assert 'passed' in result_dict
            assert 'checks' in result_dict
            assert result_dict['symbol'] == 'SPY'
            assert result_dict['total_bars'] == 10

    def test_result_str_representation(self, quality_config, sample_dataframe):
        """Test QualityCheckResult.__str__() output."""
        with tempfile.TemporaryDirectory() as tmpdir:
            file_path = os.path.join(tmpdir, 'SPY_1Min.parquet')
            write_parquet(sample_dataframe, file_path)

            checker = QualityChecker(quality_config)
            result = checker.check_file(file_path)
            result_str = str(result)

            assert 'SPY' in result_str
            assert 'Total bars:' in result_str
            assert ('PASSED' in result_str) or ('FAILED' in result_str)
