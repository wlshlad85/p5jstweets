#!/usr/bin/env python
"""Ensemble Model: Combine LightGBM + Tuned LSTM - Phase 4"""
import torch
import numpy as np
import pandas as pd
import lightgbm as lgb
from torch.utils.data import DataLoader
from sklearn.metrics import classification_report, accuracy_score, f1_score
from pathlib import Path

from src.ml.regime_dataset import RegimeDataset
from src.ml.regime_model import RegimeLSTM

class EnsembleRegimeClassifier:
    """Ensemble model combining LightGBM and LSTM strengths"""
    
    def __init__(self, lgbm_model_path, lstm_model_path, lstm_params):
        """
        Args:
            lgbm_model_path: Path to LightGBM model
            lstm_model_path: Path to LSTM model
            lstm_params: Dict with LSTM hyperparameters
        """
        # Load LightGBM
        self.lgbm_model = lgb.Booster(model_file=lgbm_model_path)
        
        # Load LSTM
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Need to know input size - we'll load from dataset
        # For now, hardcode to 20 (our feature count)
        self.lstm_model = RegimeLSTM(
            input_size=20,
            hidden_size_1=lstm_params.get('hidden_size_1', 128),
            hidden_size_2=lstm_params.get('hidden_size_2', 64),
            num_classes=4,
            dropout=lstm_params.get('dropout', 0.3)
        ).to(self.device)
        
        self.lstm_model.load_state_dict(torch.load(lstm_model_path))
        self.lstm_model.eval()
        
        # Class mapping
        self.class_names = ['QUIET_TREND', 'VOLATILE_TREND', 'QUIET_RANGE', 'NOISE']
        self.QUIET_RANGE = 2
        self.VOLATILE_TREND = 1
        
    def predict_lightgbm(self, features):
        """Get LightGBM predictions and confidence"""
        # features: (batch, n_features) numpy array
        probs = self.lgbm_model.predict(features)  # (batch, 4)
        preds = np.argmax(probs, axis=1)
        conf = np.max(probs, axis=1)
        return preds, conf
    
    def predict_lstm(self, features_seq):
        """Get LSTM predictions and confidence"""
        # features_seq: (batch, seq_len, n_features) torch tensor
        with torch.no_grad():
            features_seq = features_seq.to(self.device)
            logits = self.lstm_model(features_seq)
            probs = torch.softmax(logits, dim=1)
            preds = torch.argmax(probs, dim=1).cpu().numpy()
            conf = torch.max(probs, dim=1).values.cpu().numpy()
        return preds, conf
    
    def ensemble_predict(self, lgbm_pred, lgbm_conf, lstm_pred, lstm_conf, threshold=0.7):
        """
        Ensemble decision logic:
        - Use LightGBM if it predicts QUIET_RANGE with high confidence
        - Use LSTM if it predicts VOLATILE_TREND with high confidence
        - Otherwise, use the prediction with higher confidence
        """
        # Class-specific routing
        if lgbm_pred == self.QUIET_RANGE and lgbm_conf > threshold:
            return lgbm_pred
        elif lstm_pred == self.VOLATILE_TREND and lstm_conf > threshold:
            return lstm_pred
        else:
            # Highest confidence wins
            return lgbm_pred if lgbm_conf > lstm_conf else lstm_pred

def evaluate_ensemble():
    """Evaluate ensemble model on test set"""
    print("Phase 4: Ensemble Model Evaluation")
    print("-" * 60)
    
    # Load best LSTM params
    import json
    with open("models/best_lstm_params.json", "r") as f:
        lstm_params = json.load(f)
    
    # Initialize ensemble
    ensemble = EnsembleRegimeClassifier(
        lgbm_model_path="models/baseline_lgbm.txt",
        lstm_model_path="models/regime_lstm_tuned.pt",
        lstm_params=lstm_params
    )
    
    print("Loaded models:")
    print("  - LightGBM: models/baseline_lgbm.txt")
    print("  - LSTM: models/regime_lstm_tuned.pt")
    
    # Load test data
    SEQ_LEN = lstm_params['sequence_length']
    test_dataset = RegimeDataset(
        "data/splits/test_features.h5",
        "data/splits/test_labels.csv",
        sequence_length=SEQ_LEN
    )
    test_loader = DataLoader(test_dataset, batch_size=64, shuffle=False, num_workers=0)
    
    # Also need flat features for LightGBM
    test_features_flat = pd.read_hdf("data/splits/test_features.h5", key='features').values
    
    # Get predictions from both models
    print("\nRunning inference...")
    
    all_labels = []
    all_lgbm_preds = []
    all_lstm_preds = []
    all_ensemble_preds = []
    
    batch_idx = 0
    for batch in test_loader:
        features_seq = batch['features']  # (batch, seq_len, features)
        labels = batch['label'].numpy()
        
        # Get last timestep features for LightGBM (flat)
        batch_size = features_seq.shape[0]
        start_idx = batch_idx
        end_idx = batch_idx + batch_size
        
        # Skip if we're in the warm-up period for sequences
        if start_idx < SEQ_LEN:
            batch_idx += batch_size
            continue
            
        features_flat_batch = test_features_flat[end_idx + SEQ_LEN - 1:end_idx + SEQ_LEN + batch_size - 1]
        
        if len(features_flat_batch) != batch_size:
            # Edge case at dataset boundaries
            batch_idx += batch_size
            continue
        
        # LightGBM predictions
        lgbm_preds, lgbm_conf = ensemble.predict_lightgbm(features_flat_batch)
        
        # LSTM predictions
        lstm_preds, lstm_conf = ensemble.predict_lstm(features_seq)
        
        # Ensemble predictions
        ensemble_preds = np.array([
            ensemble.ensemble_predict(lgbm_preds[i], lgbm_conf[i], lstm_preds[i], lstm_conf[i])
            for i in range(len(lgbm_preds))
        ])
        
        all_labels.extend(labels)
        all_lgbm_preds.extend(lgbm_preds)
        all_lstm_preds.extend(lstm_preds)
        all_ensemble_preds.extend(ensemble_preds)
        
        batch_idx += batch_size
    
    # Evaluation
    target_names = ['QUIET_TREND', 'VOLATILE_TREND', 'QUIET_RANGE', 'NOISE']
    
    print("\n" + "=" * 60)
    print("LIGHT GBM BASELINE")
    print("=" * 60)
    lgbm_report = classification_report(all_labels, all_lgbm_preds, target_names=target_names, digits=4)
    print(lgbm_report)
    print(f"Accuracy: {accuracy_score(all_labels, all_lgbm_preds):.4f}")
    print(f"F1 Score: {f1_score(all_labels, all_lgbm_preds, average='weighted'):.4f}")
    
    print("\n" + "=" * 60)
    print("LSTM (TUNED)")
    print("=" * 60)
    lstm_report = classification_report(all_labels, all_lstm_preds, target_names=target_names, digits=4)
    print(lstm_report)
    print(f"Accuracy: {accuracy_score(all_labels, all_lstm_preds):.4f}")
    print(f"F1 Score: {f1_score(all_labels, all_lstm_preds, average='weighted'):.4f}")
    
    print("\n" + "=" * 60)
    print("ENSEMBLE")
    print("=" * 60)
    ensemble_report = classification_report(all_labels, all_ensemble_preds, target_names=target_names, digits=4)
    print(ensemble_report)
    ensemble_acc = accuracy_score(all_labels, all_ensemble_preds)
    ensemble_f1 = f1_score(all_labels, all_ensemble_preds, average='weighted')
    print(f"Accuracy: {ensemble_acc:.4f}")
    print(f"F1 Score: {ensemble_f1:.4f}")
    
    # Save results
    with open("reports/ensemble_metrics.txt", "w") as f:
        f.write("ENSEMBLE MODEL RESULTS\n")
        f.write("=" * 60 + "\n")
        f.write(f"Accuracy: {ensemble_acc:.4f}\n")
        f.write(f"F1 Score: {ensemble_f1:.4f}\n\n")
        f.write("Classification Report:\n")
        f.write(ensemble_report)
        f.write("\n\nCOMPARISON:\n")
        f.write(f"LightGBM: {accuracy_score(all_labels, all_lgbm_preds):.4f}\n")
        f.write(f"LSTM:     {accuracy_score(all_labels, all_lstm_preds):.4f}\n")
        f.write(f"Ensemble: {ensemble_acc:.4f}\n")
    
    print("\nSaved to reports/ensemble_metrics.txt")

if __name__ == "__main__":
    evaluate_ensemble()
