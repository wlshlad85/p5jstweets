import sys
import os
from pathlib import Path

# Add src to python path
src_path = str(Path(__file__).parent / "src")
sys.path.insert(0, src_path)

print(f"sys.path: {sys.path}")

try:
    from src.data.loader import OHLCVLoader
    print("Import successful!")
except ImportError as e:
    print(f"Import failed: {e}")
except Exception as e:
    print(f"An error occurred: {e}")
