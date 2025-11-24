"""Unit tests for data preprocessor (T013)

Tests forward-fill, gap validation, and quality reporting per FR-013.
"""
import pytest
import pandas as pd
import numpy as np

from src.data.preprocessor import DataPreprocessor

