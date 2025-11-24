"""Logging Configuration

Sets up logging for the RAATS system.
"""
import logging
import sys
from pathlib import Path

def setup_logging(log_level=logging.INFO, log_file="raats_debug.log"):
    """Configure logging to console and file."""
    
    # Create logger
    logger = logging.getLogger("RAATS")
    logger.setLevel(log_level)
    
    # Formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Console Handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File Handler
    file_handler = logging.FileHandler(log_file, mode='w')
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    return logger
