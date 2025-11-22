"""RAATS Configuration Module

Loads parameters from YAML and sets up logging.
"""
import logging
import logging.config
from pathlib import Path
import yaml


# Load parameters from YAML
def load_parameters(config_path: str = "src/config/parameters.yaml") -> dict:
    """Load configuration parameters from YAML file.
    
    Args:
        config_path: Path to parameters.yaml
        
    Returns:
        Dict with all configuration parameters
    """
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)


# Logging configuration
LOGGING_CONFIG = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'json': {
            'class': 'pythonjsonlogger.jsonlogger.JsonFormatter',
            'format': '%(timestamp)s %(name)s %(levelname)s %(message)s'
        },
        'standard': {
            'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        }
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'level': 'INFO',
            'formatter': 'standard',
            'stream': 'ext://sys.stdout'
        },
        'file': {
            'class': 'logging.FileHandler',
            'level': 'DEBUG',
            'formatter': 'standard',
            'filename': 'logs/raats.log',
            'mode': 'a'
        }
    },
    'loggers': {
        'raats': {
            'level': 'DEBUG',
            'handlers': ['console', 'file'],
            'propagate': False
        },
        'src': {
            'level': 'DEBUG',
            'handlers': ['console', 'file'],
            'propagate': False
        }
    },
    'root': {
        'level': 'INFO',
        'handlers': ['console']
    }
}


def setup_logging(log_dir: str = "logs", use_json: bool = False) -> None:
    """Configure logging for RAATS.
    
    Args:
        log_dir: Directory for log files
        use_json: If True, use JSON formatter for production
    """
    # Create log directory
    Path(log_dir).mkdir(exist_ok=True)
    
    # Use JSON formatter if requested
    if use_json:
        LOGGING_CONFIG['handlers']['file']['formatter'] = 'json'
        LOGGING_CONFIG['handlers']['console']['formatter'] = 'json'
    
    # Apply configuration
    logging.config.dictConfig(LOGGING_CONFIG)
    
    logger = logging.getLogger(__name__)
    logger.info("RAATS logging configured")


# Initialize logging on import
setup_logging()

# Export parameters
PARAMS = load_parameters()
