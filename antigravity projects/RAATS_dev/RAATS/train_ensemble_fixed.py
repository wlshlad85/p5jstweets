#!/usr/bin/env python
"""Ensemble Model (FIXED): Combine LightGBM + LSTM - Phase 4"""
import torch
import numpy as np
import pandas as pd
import lightgbm as lgb
from torch.utils.data import DataLoader
from sklearn.metrics import classification_report, accuracy_score, f1_score
from pathlib import Path
import json

from src.ml.regime_dataset import RegimeDataset
from src.ml.regime_model import RegimeLSTM

class EnsembleRegimeClassifier:
    """Ensemble model combining LightGBM and LSTM strengths"""
    
    def __init__(self, lgbm_model_path, lstm_model_path, lstm_params):
        # Load LightGBM
        self.lgbm_model = lgb.Booster(model_file=lgbm_model_path)
        
        # Load LSTM
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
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
        self.QUIET_RANGE = 2
        self.VOLATILE_TREND = 1
        
    def predict_lightgbm(self, features):
        """Get LightGBM predictions and confidence"""
        probs = self.lgbm_model.predict(features)  # (batch, 4)
        preds = np.argmax(probs, axis=1)
        conf = np.max(probs, axis=1)
        return preds, conf
    
    def predict_lstm(self, features_seq):
        """Get LSTM predictions and confidence"""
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
        if lgbm_pred == self.QUIET_RANGE and lgbm_conf > threshold:
            return lgbm_pred
        elif lstm_pred == self.VOLATILE_TREND and lstm_conf > threshold:
            return lstm_pred
        else:
            return lgbm_pred if lgbm_conf > lstm_conf else lstm_pred

def evaluate_ensemble_fixed():
    """Evaluate ensemble model with FIXED index alignment"""
    print("Phase 4: Ensemble Model Evaluation (FIXED)")
    print("-" * 60)
    
    # Load LSTM params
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
    print("  - LSTM (tuned): models/regime_lstm_tuned.pt")
    
    # FIX: Use LSTM on same data it was trained on (sequenced)
    # But extract the LAST features for LightGBM
    SEQ_LEN = lstm_params['sequence_length']
    
    # Load raw test features and labels
    test_features_all = pd.read_hdf("data/splits/test_features.h5", key='features').values
    test_labels_all = pd.read_csv("data/splits/test_labels.csv")['regime'].values
    
    # Map labels to integers
    label_map = {'QUIET_TREND': 0, 'VOLATILE_TREND': 1, 'QUIET_RANGE': 2, 'NOISE': 3}
    if isinstance(test_labels_all[0], str):
        test_labels_all = np.array([label_map[l] for l in test_labels_all])
    
    print(f"\\nTest set: {len(test_features_all)} samples")
    print(f"Sequence length: {SEQ_LEN}")
    
    # Create sequences manually (same logic as RegimeDataset)
    # The label for each sequence is the label of the LAST timestep
    all_labels = []
    all_lgbm_preds = []
    all_lstm_preds = []
    all_ensemble_preds = []
    
    print("\\nRunning inference...")
    
    # Process in batches
    batch_size = 64
    num_sequences = len(test_features_all) - SEQ_LEN
    
    for start_idx in range(0, num_sequences, batch_size):
        end_idx = min(start_idx + batch_size, num_sequences)
        actual_batch_size = end_idx - start_idx
        
        # Build batch of sequences for LSTM
        sequences = []
        flat_features = []
        labels = []
        
        for i in range(start_idx, end_idx):
            # Sequence from i to i+SEQ_LEN
            seq = test_features_all[i:i+SEQ_LEN]
            sequences.append(seq)
            
            # Last timestep features for LightGBM
            flat_features.append(test_features_all[i+SEQ_LEN-1])
            
            # Label is for the last timestep (i+SEQ_LEN-1)
            labels.append(test_labels_all[i+SEQ_LEN-1])
        
        sequences = np.array(sequences)
        flat_features = np.array(flat_features)
        labels = np.array(labels)
        
        # Convert sequences to torch tensor
        sequences_tensor = torch.tensor(sequences, dtype=torch.float32)
        
        # Get predictions from both models
        lgbm_preds, lgbm_conf = ensemble.predict_lightgbm(flat_features)
        lstm_preds, lstm_conf = ensemble.predict_lstm(sequences_tensor)
        
        # Ensemble predictions
        ensemble_preds = np.array([
            ensemble.ensemble_predict(lgbm_preds[i], lgbm_conf[i], lstm_preds[i], lstm_conf[i])
            for i in range(actual_batch_size)
        ])
        
        all_labels.extend(labels)
        all_lgbm_preds.extend(lgbm_preds)
        all_lstm_preds.extend(lstm_preds)
        all_ensemble_preds.extend(ensemble_preds)
    
    # Convert to arrays
    all_labels = np.array(all_labels)
    all_lgbm_preds = np.array(all_lgbm_preds)
    all_lstm_preds = np.array(all_lstm_preds)
    all_ensemble_preds = np.array(all_ensemble_preds)
    
    print(f"Total predictions: {len(all_labels)}")
    
    # Evaluation
    target_names = ['QUIET_TREND', 'VOLATILE_TREND', 'QUIET_RANGE', 'NOISE']
    
    print("\\n" + "=" * 60)
    print("LIGHTGBM BASELINE")
    print("=" * 60)
    lgbm_report = classification_report(all_labels, all_lgbm_preds, target_names=target_names, digits=4)
    print(lgbm_report)
    lgbm_acc = accuracy_score(all_labels, all_lgbm_preds)
    lgbm_f1 = f1_score(all_labels, all_lgbm_preds, average='weighted')
    print(f"Accuracy: {lgbm_acc:.4f}")
    print(f"F1 Score: {lgbm_f1:.4f}")
    
    print("\\n" + "=" * 60)
    print("LSTM (TUNED)")
    print("=" * 60)
    lstm_report = classification_report(all_labels, all_lstm_preds, target_names=target_names, digits=4)
    print(lstm_report)
    lstm_acc = accuracy_score(all_labels, all_lstm_preds)
    lstm_f1 = f1_score(all_labels, all_lstm_preds, average='weighted')
    print(f"Accuracy: {lstm_acc:.4f}")
    print(f"F1 Score: {lstm_f1:.4f}")
    
    print("\\n" + "=" * 60)
    print("ENSEMBLE (FIXED)")
    print("=" * 60)
    ensemble_report = classification_report(all_labels, all_ensemble_preds, target_names=target_names, digits=4)
    print(ensemble_report)
    ensemble_acc = accuracy_score(all_labels, all_ensemble_preds)
    ensemble_f1 = f1_score(all_labels, all_ensemble_preds, average='weighted')
    print(f"Accuracy: {ensemble_acc:.4f}")
    print(f"F1 Score: {ensemble_f1:.4f}")
    
    # Summary
    print("\\n" + "=" * 60)
    print("COMPARISON SUMMARY")
    print("=" * 60)
    print(f"LightGBM:  Accuracy={lgbm_acc:.4f}, F1={lgbm_f1:.4f}")
    print(f"LSTM:      Accuracy={lstm_acc:.4f}, F1={lstm_f1:.4f}")
    print(f"Ensemble:  Accuracy={ensemble_acc:.4f}, F1={ensemble_f1:.4f}")
    
    if ensemble_acc > max(lgbm_acc, lstm_acc):
        print("\\n✅ Ensemble WINS!")
    elif ensemble_acc >= min(lgbm_acc, lstm_acc):
        print("\\n⚠️ Ensemble is between individual models")
    else:
        print("\\n❌ Ensemble underperforms both models")
    
    # Save results
    with open("reports/ensemble_fixed_metrics.txt", "w") as f:
        f.write("ENSEMBLE MODEL RESULTS (FIXED)\\n")
        f.write("=" * 60 + "\\n")
        f.write(f"Accuracy: {ensemble_acc:.4f}\\n")
        f.write(f"F1 Score: {ensemble_f1:.4f}\\n\\n")
        f.write("Classification Report:\\n")
        f.write(ensemble_report)
        f.write("\\n\\nCOMPARISON:\\n")
        f.write(f"LightGBM: {lgbm_acc:.4f}\\n")
        f.write(f"LSTM:     {lstm_acc:.4f}\\n")
        f.write(f"Ensemble: {ensemble_acc:.4f}\\n")
    
    print("\\nSaved to reports/ensemble_fixed_metrics.txt")

if __name__ == "__main__":
    evaluate_ensemble_fixed()
