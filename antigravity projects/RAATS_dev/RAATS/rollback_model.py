#!/usr/bin/env python
"""Rollback/Switch Model Version Script

Allows switching the active model version by updating the current_version.txt pointer.
Validates that the target version exists before switching.
"""
import sys
import argparse
from pathlib import Path
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("ModelManager")

def list_versions(models_dir: Path):
    """List available model versions."""
    versions = [d.name for d in models_dir.iterdir() if d.is_dir() and not d.name.startswith('.')]
    return sorted(versions)

def switch_version(target_version: str, models_dir: str = "models"):
    """
    Switch active model version.
    
    Args:
        target_version: Version string to switch to (e.g., "v1.0.0")
        models_dir: Directory containing models
    """
    models_path = Path(models_dir)
    target_path = models_path / target_version
    version_file = models_path / "current_version.txt"
    
    # Validate target exists
    if not target_path.exists():
        logger.error(f"Target version '{target_version}' not found in {models_path}")
        logger.info(f"Available versions: {list_versions(models_path)}")
        return False
        
    # Validate metadata exists
    if not (target_path / "metadata.json").exists():
        logger.warning(f"Target version '{target_version}' missing metadata.json (might be incomplete)")
        
    # Update pointer
    try:
        with open(version_file, "w") as f:
            f.write(target_version)
        logger.info(f"✅ Successfully switched to version: {target_version}")
        return True
    except Exception as e:
        logger.error(f"Failed to update version pointer: {e}")
        return False

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Switch RAATS Model Version")
    parser.add_argument("version", help="Target version (e.g., v1.0.0)")
    parser.add_argument("--models-dir", default="models", help="Models directory path")
    
    args = parser.parse_args()
    
    success = switch_version(args.version, args.models_dir)
    sys.exit(0 if success else 1)
