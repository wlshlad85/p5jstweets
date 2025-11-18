"""Command-line interface for market data pipeline.

Provides commands for data ingestion, quality checking, and workflow automation.

Commands:
    init            Initialize project configuration from templates
    validate-config Validate configuration file
    pipeline        Run full pipeline: ingest + verify (recommended)
    ingest          Download historical market data from Alpaca
    verify          Run quality checks on downloaded data

Usage:
    python -m src.cli init                      # First-time setup
    python -m src.cli pipeline                  # Run full workflow
    python -m src.cli ingest --symbols SPY QQQ  # Download specific symbols
    python -m src.cli verify --report           # Generate QC report

Examples:
    # First-time setup
    python -m src.cli init
    python -m src.cli validate-config

    # Run full pipeline (recommended for most users)
    python -m src.cli pipeline

    # Download 50 symbols in parallel
    python -m src.cli pipeline --parallel --workers 8

    # Individual commands for granular control
    python -m src.cli ingest --symbols SPY
    python -m src.cli verify --report --output reports/qc_2024.json
"""

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from .lib.config_loader import load_config
from .lib.alpaca_client import validate_credentials
from .models.data_config import from_dict
from .services.data_ingestion import IngestionService
from .services.quality_check import QualityChecker


def validate_environment():
    """Validate that environment is properly configured.

    Implements T024: Add credential validation before download

    Raises:
        SystemExit: If Alpaca API credentials are missing
    """
    # Load .env file first (same as done in load_config)
    from dotenv import load_dotenv
    load_dotenv()

    if not validate_credentials():
        print("ERROR: Alpaca API credentials not found.")
        print("Please set ALPACA_API_KEY and ALPACA_SECRET_KEY environment variables,")
        print("or create a .env file with these values.")
        print("\nExample .env file:")
        print("  ALPACA_API_KEY=PK...")
        print("  ALPACA_SECRET_KEY=...")
        sys.exit(1)


def ingest_command(args):
    """Execute data ingestion command.

    Implements:
    - T021: CLI ingest command with argparse
    - T022: Parallel download support with ThreadPoolExecutor
    - T023: Progress logging to console
    - T024: Credential validation before download
    - T025: Error handling for API errors (401, 429, 5xx)

    Args:
        args: Parsed command-line arguments from argparse

    Example:
        >>> args = argparse.Namespace(symbols=['SPY'], parallel=False, config='config.yaml')
        >>> ingest_command(args)
        Using symbols from command line: SPY
        Sequential download mode
        Downloading SPY...
          Downloaded 489,600 bars
          Saved to data/SPY_1Min.parquet
         Ingestion complete!
    """
    # T024: Validate credentials before starting any downloads
    validate_environment()

    # Load configuration from YAML
    try:
        config_path = args.config if hasattr(args, 'config') else 'config.yaml'
        config_dict = load_config(config_path)
        config = from_dict(config_dict)
    except FileNotFoundError as e:
        print(f"ERROR: {e}")
        sys.exit(1)
    except ValueError as e:
        print(f"ERROR: Invalid configuration: {e}")
        sys.exit(1)

    # Override symbols if provided via CLI (allows ad-hoc downloads)
    if args.symbols:
        config.ingestion.symbols = args.symbols
        print(f"Using symbols from command line: {', '.join(args.symbols)}")
    else:
        print(f"Using symbols from config: {', '.join(config.ingestion.symbols)}")

    # Display configuration summary
    print(f"Date range: {config.ingestion.start_date.date()} to {config.ingestion.end_date.date()}")
    print(f"Timeframe: {config.ingestion.timeframe}")
    print(f"Output directory: {config.ingestion.output_dir}")

    # Create output directory if it doesn't exist
    Path(config.ingestion.output_dir).mkdir(parents=True, exist_ok=True)

    # Initialize ingestion service
    service = IngestionService(config.ingestion, config.alpaca)

    # T022: Parallel or sequential download based on --parallel flag
    if args.parallel:
        print(f"\nParallel download enabled (max {args.workers} workers)")
        _parallel_download(service, config.ingestion.symbols, args.workers)
    else:
        print("\nSequential download mode")
        _sequential_download(service, config.ingestion.symbols)

    print("\n Ingestion complete!")


def _sequential_download(service: IngestionService, symbols: list):
    """Download symbols sequentially (one at a time).

    Args:
        service: Configured IngestionService instance
        symbols: List of ticker symbols to download
    """
    success_count = 0
    failed_symbols = []

    for symbol in symbols:
        try:
            service.download_symbol(symbol)
            success_count += 1
        except Exception as e:
            # T025: Error handling for API errors
            print(f"ERROR: Failed to download {symbol}: {e}")
            failed_symbols.append(symbol)

    # T023: Progress logging and summary
    print(f"\nSuccessfully downloaded: {success_count}/{len(symbols)} symbols")
    if failed_symbols:
        print(f"Failed symbols: {', '.join(failed_symbols)}")


def _parallel_download(service: IngestionService, symbols: list, max_workers: int):
    """Download symbols in parallel using ThreadPoolExecutor.

    Implements T022: Parallel download support
    Uses ThreadPoolExecutor to download multiple symbols concurrently,
    respecting Alpaca's rate limits (200 req/min shared across workers).

    Args:
        service: Configured IngestionService instance
        symbols: List of ticker symbols to download
        max_workers: Maximum number of concurrent downloads (default: 4)

    Example:
        >>> service = IngestionService(config.ingestion, config.alpaca)
        >>> _parallel_download(service, ['SPY', 'QQQ', 'IWM', 'AAPL'], max_workers=4)
        Downloading SPY...
        Downloading QQQ...
        Downloading IWM...
        Downloading AAPL...
        ...
        Successfully downloaded: 4/4 symbols
    """
    success_count = 0
    failed_symbols = []

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Submit all download tasks to thread pool
        future_to_symbol = {
            executor.submit(service.download_symbol, symbol): symbol
            for symbol in symbols
        }

        # Process completed downloads as they finish
        for future in as_completed(future_to_symbol):
            symbol = future_to_symbol[future]
            try:
                future.result()  # Raises exception if download failed
                success_count += 1
            except Exception as e:
                # T025: Error handling for API errors (401, 429, 5xx)
                print(f"ERROR: Failed to download {symbol}: {e}")
                failed_symbols.append(symbol)

    # T023: Progress logging and summary
    print(f"\nSuccessfully downloaded: {success_count}/{len(symbols)} symbols")
    if failed_symbols:
        print(f"Failed symbols: {', '.join(failed_symbols)}")


def pipeline_command(args):
    """Execute full pipeline: ingest + verify in one command.

    Implements T038-T041: Batch workflow automation
    - T038: Combined ingest + verify workflow
    - T039: Auto-verify after ingestion
    - T040: Progress tracking across both operations
    - T041: Failure recovery and partial completion handling

    Args:
        args: Parsed command-line arguments from argparse

    Example:
        >>> args = argparse.Namespace(symbols=['SPY', 'QQQ'], parallel=True, config='config.yaml')
        >>> pipeline_command(args)

        [INGESTION]
        Downloading SPY...
        Downloading QQQ...
        [SUCCESS] Ingestion complete!

        [QUALITY CHECK]
        [SUCCESS] All quality checks passed!
    """
    print("=" * 60)
    print("MARKET DATA PIPELINE - Full Workflow")
    print("=" * 60)

    # Step 1: Ingest data
    print("\n[STEP 1/2] DATA INGESTION")
    print("-" * 60)

    try:
        ingest_command(args)
    except SystemExit as e:
        if e.code != 0:
            print("\n[FAILED] Pipeline failed during ingestion")
            sys.exit(e.code)

    # Step 2: Verify quality
    print("\n[STEP 2/2] QUALITY VERIFICATION")
    print("-" * 60)

    # Load config to get output directory
    try:
        config_path = args.config if hasattr(args, 'config') else 'config.yaml'
        config_dict = load_config(config_path)
        config = from_dict(config_dict)
    except Exception as e:
        print(f"ERROR: Failed to load config for verification: {e}")
        sys.exit(1)

    # Create verify args
    class VerifyArgs:
        def __init__(self, directory, config_path, report):
            self.directory = directory
            self.config = config_path
            self.report = report
            self.output = None

    verify_args = VerifyArgs(
        directory=config.ingestion.output_dir,
        config_path=config_path,
        report=True  # Always generate report for pipeline
    )

    try:
        verify_command(verify_args)
    except SystemExit as e:
        if e.code != 0:
            print("\n[FAILED] Pipeline completed with quality check failures")
            sys.exit(e.code)

    print("\n" + "=" * 60)
    print("[SUCCESS] PIPELINE COMPLETE - All steps successful!")
    print("=" * 60)


def init_command(args):
    """Initialize project configuration from templates.

    Implements T042: Configuration initialization
    Creates config.yaml and .env from example templates.

    Args:
        args: Parsed command-line arguments from argparse

    Example:
        >>> args = argparse.Namespace(force=False)
        >>> init_command(args)
        Created config.yaml from template
        Created .env from template
        [SUCCESS] Project initialized!
    """
    import shutil

    # Check if config.yaml already exists
    if Path('config.yaml').exists() and not args.force:
        print("ERROR: config.yaml already exists. Use --force to overwrite.")
        sys.exit(1)

    # Check if .env already exists
    if Path('.env').exists() and not args.force:
        print("ERROR: .env already exists. Use --force to overwrite.")
        sys.exit(1)

    # Copy config.example.yaml to config.yaml
    if Path('config.example.yaml').exists():
        shutil.copy('config.example.yaml', 'config.yaml')
        print("[OK] Created config.yaml from template")
    else:
        print("ERROR: config.example.yaml not found")
        sys.exit(1)

    # Copy .env.example to .env
    if Path('.env.example').exists():
        shutil.copy('.env.example', '.env')
        print("[OK] Created .env from template")
        print("\n[!] IMPORTANT: Edit .env and add your Alpaca API credentials:")
        print("   ALPACA_API_KEY=your_key_here")
        print("   ALPACA_SECRET_KEY=your_secret_here")
    else:
        print("WARNING: .env.example not found - skipping .env creation")

    print("\n[OK] Project initialized! Next steps:")
    print("   1. Edit .env and add your Alpaca API credentials")
    print("   2. Edit config.yaml to customize symbols and date range")
    print("   3. Run: python -m src.cli pipeline")


def validate_config_command(args):
    """Validate configuration file structure and values.

    Implements T043: Configuration validation
    Checks config.yaml for structure, required fields, and value ranges.

    Args:
        args: Parsed command-line arguments from argparse

    Example:
        >>> args = argparse.Namespace(config='config.yaml')
        >>> validate_config_command(args)
        [SUCCESS] Configuration valid!
    """
    config_path = args.config if hasattr(args, 'config') else 'config.yaml'

    print(f"Validating configuration: {config_path}")

    try:
        # Load and validate config
        config_dict = load_config(config_path)
        config = from_dict(config_dict)

        # Additional validation checks
        print("\n[SUCCESS] Configuration structure valid")
        print(f"   Symbols: {len(config.ingestion.symbols)} configured")
        print(f"   Date range: {config.ingestion.start_date.date()} to {config.ingestion.end_date.date()}")
        print(f"   Timeframe: {config.ingestion.timeframe}")
        print(f"   Output directory: {config.ingestion.output_dir}")
        print(f"   Missing data threshold: {config.quality_check.missing_data_threshold:.1%}")
        print(f"   Outlier threshold: {config.quality_check.outlier_threshold:.1%}")

        # Check credentials
        if validate_credentials():
            print("\n[SUCCESS] Alpaca API credentials found")
        else:
            print("\n[WARNING]  Alpaca API credentials not found in environment")
            print("   Set ALPACA_API_KEY and ALPACA_SECRET_KEY in .env file")

        print("\n[SUCCESS] Configuration valid!")

    except FileNotFoundError as e:
        print(f"\n[FAILED] Configuration file not found: {e}")
        print("   Run: python -m src.cli init")
        sys.exit(1)
    except ValueError as e:
        print(f"\n[FAILED] Configuration invalid: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n[FAILED] Unexpected error: {e}")
        sys.exit(1)


def verify_command(args):
    """Execute data quality verification command.

    Implements T032-T037:
    - T032: CLI verify command with argparse
    - T033: Run QualityChecker on Parquet files
    - T034: Display results to console
    - T035: Generate JSON report if requested
    - T036: Handle auto-report config setting
    - T037: Exit with error code if any checks fail

    Args:
        args: Parsed command-line arguments from argparse

    Example:
        >>> args = argparse.Namespace(directory='data/', report=True, config='config.yaml')
        >>> verify_command(args)

        Quality Check Summary
        =====================
        Total files: 3
        Passed: 3 (100.0%)
        Failed: 0 (0.0%)

        Quality check report saved to reports/quality_check.json
    """
    # Load configuration
    try:
        config_path = args.config if hasattr(args, 'config') else 'config.yaml'
        config_dict = load_config(config_path)
        config = from_dict(config_dict)
    except FileNotFoundError as e:
        print(f"ERROR: {e}")
        sys.exit(1)
    except ValueError as e:
        print(f"ERROR: Invalid configuration: {e}")
        sys.exit(1)

    # Determine data directory
    data_dir = args.directory if args.directory else config.ingestion.output_dir

    if not Path(data_dir).exists():
        print(f"ERROR: Directory not found: {data_dir}")
        sys.exit(1)

    # Count Parquet files
    parquet_files = list(Path(data_dir).glob('*.parquet'))
    if len(parquet_files) == 0:
        print(f"ERROR: No Parquet files found in {data_dir}")
        sys.exit(1)

    print(f"Checking {len(parquet_files)} Parquet files in {data_dir}...")

    # T033: Run quality checker
    checker = QualityChecker(config.quality_check)
    results = checker.check_directory(data_dir)

    # T034: Display results to console
    checker.print_summary(results)

    # T035-T036: Generate report if requested or auto_report enabled
    should_generate_report = args.report if hasattr(args, 'report') else config.quality_check.auto_report

    if should_generate_report:
        report_path = args.output if hasattr(args, 'output') and args.output else 'reports/quality_check.json'
        checker.generate_report(results, report_path)

    # T037: Exit with error code if any checks failed
    failed_count = sum(1 for r in results if not r.passed)
    if failed_count > 0:
        print(f"\n[FAILED] Quality checks failed for {failed_count} files")
        sys.exit(1)
    else:
        print("\n[SUCCESS] All quality checks passed!")


def main():
    """Main CLI entry point with argparse command routing."""
    parser = argparse.ArgumentParser(
        description='Market Data Pipeline v0 - Command Line Interface',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # First-time setup
  python -m src.cli init
  python -m src.cli validate-config

  # Run full pipeline (recommended)
  python -m src.cli pipeline

  # Download symbols from config.yaml
  python -m src.cli ingest

  # Download specific symbols (override config)
  python -m src.cli ingest --symbols SPY QQQ IWM

  # Parallel download with 8 workers
  python -m src.cli ingest --parallel --workers 8

  # Verify data quality
  python -m src.cli verify

  # Verify and generate JSON report
  python -m src.cli verify --report --output reports/qc_2024.json

  # Use custom config file
  python -m src.cli pipeline --config production.yaml
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # Ingest command (T021)
    ingest_parser = subparsers.add_parser(
        'ingest',
        help='Download historical market data from Alpaca API'
    )
    ingest_parser.add_argument(
        '--symbols',
        nargs='+',
        metavar='SYMBOL',
        help='Ticker symbols to download (overrides config.yaml)'
    )
    ingest_parser.add_argument(
        '--config',
        default='config.yaml',
        metavar='PATH',
        help='Path to configuration file (default: config.yaml)'
    )
    ingest_parser.add_argument(
        '--parallel',
        action='store_true',
        help='Enable parallel downloads (faster for multiple symbols)'
    )
    ingest_parser.add_argument(
        '--workers',
        type=int,
        default=4,
        metavar='N',
        help='Number of parallel workers (default: 4, per FR-005 baseline)'
    )

    # Verify command (T032)
    verify_parser = subparsers.add_parser(
        'verify',
        help='Run quality checks on downloaded data'
    )
    verify_parser.add_argument(
        '--directory',
        metavar='PATH',
        help='Directory containing Parquet files (default: from config.yaml)'
    )
    verify_parser.add_argument(
        '--config',
        default='config.yaml',
        metavar='PATH',
        help='Path to configuration file (default: config.yaml)'
    )
    verify_parser.add_argument(
        '--report',
        action='store_true',
        help='Generate JSON quality check report (overrides config auto_report)'
    )
    verify_parser.add_argument(
        '--output',
        metavar='PATH',
        help='Output path for JSON report (default: reports/quality_check.json)'
    )

    # Pipeline command (T038-T041)
    pipeline_parser = subparsers.add_parser(
        'pipeline',
        help='Run full pipeline: ingest + verify (recommended)'
    )
    pipeline_parser.add_argument(
        '--symbols',
        nargs='+',
        metavar='SYMBOL',
        help='Ticker symbols to download (overrides config.yaml)'
    )
    pipeline_parser.add_argument(
        '--config',
        default='config.yaml',
        metavar='PATH',
        help='Path to configuration file (default: config.yaml)'
    )
    pipeline_parser.add_argument(
        '--parallel',
        action='store_true',
        help='Enable parallel downloads (faster for multiple symbols)'
    )
    pipeline_parser.add_argument(
        '--workers',
        type=int,
        default=4,
        metavar='N',
        help='Number of parallel workers (default: 4)'
    )

    # Init command (T042)
    init_parser = subparsers.add_parser(
        'init',
        help='Initialize project configuration from templates'
    )
    init_parser.add_argument(
        '--force',
        action='store_true',
        help='Overwrite existing config.yaml and .env files'
    )

    # Validate-config command (T043)
    validate_parser = subparsers.add_parser(
        'validate-config',
        help='Validate configuration file'
    )
    validate_parser.add_argument(
        '--config',
        default='config.yaml',
        metavar='PATH',
        help='Path to configuration file (default: config.yaml)'
    )

    # Parse command-line arguments
    args = parser.parse_args()

    # Route to appropriate command handler
    if args.command == 'ingest':
        ingest_command(args)
    elif args.command == 'verify':
        verify_command(args)
    elif args.command == 'pipeline':
        pipeline_command(args)
    elif args.command == 'init':
        init_command(args)
    elif args.command == 'validate-config':
        validate_config_command(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == '__main__':
    main()
