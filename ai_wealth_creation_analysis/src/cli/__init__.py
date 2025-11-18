"""Command-line interface for market data pipeline.

This module contains CLI commands:
- ingest: Download market data
- qc: Run quality checks
"""

import logging
import sys

# Configure logging (will be enhanced in T048)
def setup_logging(verbose: bool = False, quiet: bool = False) -> None:
    """Configure logging based on verbosity flags.

    Args:
        verbose: Enable DEBUG level logging
        quiet: Suppress INFO, show only WARN/ERROR
    """
    if quiet:
        level = logging.WARNING
    elif verbose:
        level = logging.DEBUG
    else:
        level = logging.INFO

    logging.basicConfig(
        level=level,
        format='[%(asctime)s] %(levelname)s: %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
        stream=sys.stdout
    )

__all__ = [
    'setup_logging',
]
