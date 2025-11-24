import numpy as np, pandas as pd
from src.features.hurst import calculate_hurst_exponent

np.random.seed(42)
series = np.cumsum(np.random.randn(1000))
print('Hurst:', calculate_hurst_exponent(series, window=300))
