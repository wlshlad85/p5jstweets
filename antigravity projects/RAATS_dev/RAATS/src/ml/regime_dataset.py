import torch
from torch.utils.data import Dataset
import pandas as pd
import numpy as np
from sklearn.preprocessing import RobustScaler
import joblib

class RegimeDataset(Dataset):
    """Time-series dataset for regime classification"""
    
    def __init__(self, features_file: str, labels_file: str,
                 sequence_length: int = 50,
                 scaler: RobustScaler = None,
                 fit_scaler: bool = False):
        """
        Args:
            features_file: Path to HDF5 with features
            labels_file: Path to CSV with labels
            sequence_length: Number of bars in each sequence
            scaler: Pre-fitted scaler (for val/test sets)
            fit_scaler: If True, fit scaler on this data (train set only)
        """
        # Load features
        self.features = pd.read_hdf(features_file, key='features').values
        self.labels = pd.read_csv(labels_file)['regime'].values
        
        self.sequence_length = sequence_length
        self.n_features = self.features.shape[1]
        
        # Map string labels to integers if needed
        if isinstance(self.labels[0], str):
            label_map = {
                'QUIET_TREND': 0,
                'VOLATILE_TREND': 1,
                'QUIET_RANGE': 2,
                'NOISE': 3
            }
            self.labels = np.array([label_map[l] for l in self.labels])
        
        # Normalization
        # Note: In Phase 1 we already saved scaled features to HDF5
        # So we might not need to scale again if loading from splits/
        # But for flexibility, we keep this logic.
        
        # Check if data is already scaled (mean ~ 0, std ~ 1)
        # If loading from data/splits/*_features.h5, it IS already scaled.
        # We will assume input is ALREADY SCALED if fit_scaler is False and scaler is None
        
        if fit_scaler:
            self.scaler = RobustScaler()
            self.features = self.scaler.fit_transform(self.features)
        elif scaler is not None:
            self.scaler = scaler
            self.features = self.scaler.transform(self.features)
        else:
            # Assume already scaled or no scaling needed
            self.scaler = None
            
    def __len__(self):
        return len(self.features) - self.sequence_length
    
    def __getitem__(self, idx):
        # Extract sequence
        seq = self.features[idx:idx + self.sequence_length]
        label = self.labels[idx + self.sequence_length - 1]  # Label of last bar
        
        return {
            'features': torch.tensor(seq, dtype=torch.float32),
            'label': torch.tensor(label, dtype=torch.long)
        }
    
    def save_scaler(self, path: str):
        """Save scaler for inference"""
        if self.scaler:
            joblib.dump(self.scaler, path)
