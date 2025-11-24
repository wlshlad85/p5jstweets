"""Logging Configuration for ML Components

Standardizes logging setup for ML regime detector and related components.
Configures both console and file logging.
"""
import logging
import sys
from pathlib import Path
from typing import Optional

def setup_logging(
    name: str = "RAATS.ML", 
    log_level: int = logging.INFO, 
    log_file: str = "logs/regime_ml.log"
) -> logging.Logger:
    """
    Configure logging for ML components.
    
    Args:
        name: Logger name
        log_level: Logging level (default: INFO)
        log_file: Path to log file
        
    Returns:
        Configured logger
    """
    # Create logs directory if needed
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)
    
    logger = logging.getLogger(name)
    logger.setLevel(log_level)
    
    # Clear existing handlers to avoid duplicates
    if logger.hasHandlers():
        logger.handlers.clear()
    
    # Console handler
    console = logging.StreamHandler(sys.stdout)
    console.setLevel(log_level)
    console_fmt = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console.setFormatter(console_fmt)
    logger.addHandler(console)
    
    # File handler
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(logging.DEBUG)  # Always log debug to file
    file_fmt = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s'
    )
    file_handler.setFormatter(file_fmt)
    logger.addHandler(file_handler)
    
    return logger
