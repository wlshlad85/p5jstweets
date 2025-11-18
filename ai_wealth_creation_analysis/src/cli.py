"""Command-line interface for market data pipeline.

Provides commands for data ingestion, quality checking, and reporting.

Usage:
    python -m src.cli ingest                    # Use symbols from config
    python -m src.cli ingest --symbols SPY QQQ  # Override config symbols
    python -m src.cli ingest --parallel         # Parallel downloads (4 workers)
    python -m src.cli ingest --parallel --workers 8  # 8 parallel workers

Examples:
    # Download SPY using config settings
    python -m src.cli ingest --symbols SPY

    # Download 50 symbols in parallel (faster for large batches)
    python -m src.cli ingest --parallel --workers 8
"""

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from .lib.config_loader import load_config
from .lib.alpaca_client import validate_credentials
from .models.data_config import from_dict
from .services.data_ingestion import IngestionService


def validate_environment():
    """Validate that environment is properly configured.

    Implements T024: Add credential validation before download

    Raises:
        SystemExit: If Alpaca API credentials are missing
    """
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


def main():
    """Main CLI entry point with argparse command routing."""
    parser = argparse.ArgumentParser(
        description='Market Data Pipeline v0 - Command Line Interface',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Download symbols from config.yaml
  python -m src.cli ingest

  # Download specific symbols (override config)
  python -m src.cli ingest --symbols SPY QQQ IWM

  # Parallel download with 8 workers
  python -m src.cli ingest --parallel --workers 8

  # Use custom config file
  python -m src.cli ingest --config production.yaml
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

    # Parse command-line arguments
    args = parser.parse_args()

    # Route to appropriate command handler
    if args.command == 'ingest':
        ingest_command(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == '__main__':
    main()
