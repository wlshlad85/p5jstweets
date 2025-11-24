#!/usr/bin/env python
"""Hyperparameter search using Optuna - Phase 4"""
import optuna
from optuna.pruners import MedianPruner
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
from sklearn.metrics import f1_score
import json
from pathlib import Path

from src.ml.regime_dataset import RegimeDataset
from src.ml.regime_model import RegimeLSTM

def objective(trial):
    """Optuna objective function"""
    # Suggest hyperparameters
    hidden_size_1 = trial.suggest_categorical('hidden_size_1', [64, 128, 256])
    hidden_size_2 = trial.suggest_categorical('hidden_size_2', [32, 64, 128])
    dropout = trial.suggest_float('dropout', 0.2, 0.5)
    learning_rate = trial.suggest_float('learning_rate', 1e-4, 1e-3, log=True)
    sequence_length = trial.suggest_categorical('sequence_length', [30, 50, 70])
    
    # Class weights (focusing on minority classes)
    weight_quiet_trend = trial.suggest_float('weight_quiet_trend', 1.0, 2.0)
    weight_volatile_trend = trial.suggest_float('weight_volatile_trend', 1.0, 2.0)
    weight_quiet_range = trial.suggest_float('weight_quiet_range', 1.0, 2.0)
    weight_noise = trial.suggest_float('weight_noise', 0.5, 1.0)
    
    class_weights = torch.tensor([
        weight_quiet_trend,
        weight_volatile_trend,
        weight_quiet_range,
        weight_noise
    ], dtype=torch.float32).cuda()
    
    # Device
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    
    # Load data with trial-specific sequence length
    train_dataset = RegimeDataset(
        "data/splits/train_features.h5",
        "data/splits/train_labels.csv",
        sequence_length=sequence_length
    )
    val_dataset = RegimeDataset(
        "data/splits/val_features.h5",
        "data/splits/val_labels.csv",
        sequence_length=sequence_length
    )
    
    train_loader = DataLoader(train_dataset, batch_size=64, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_dataset, batch_size=64, shuffle=False, num_workers=0)
    
    # Build model
    model = RegimeLSTM(
        input_size=train_dataset.n_features,
        hidden_size_1=hidden_size_1,
        hidden_size_2=hidden_size_2,
        num_classes=4,
        dropout=dropout
    ).to(device)
    
    # Loss & Optimizer
    criterion = nn.CrossEntropyLoss(weight=class_weights)
    optimizer = optim.AdamW(model.parameters(), lr=learning_rate, weight_decay=1e-4)
    
    # Training loop (max 20 epochs for search)
    best_val_f1 = 0.0
    patience = 5
    patience_counter = 0
    
    for epoch in range(20):
        # Train
        model.train()
        train_loss = 0.0
        for batch in train_loader:
            features = batch['features'].to(device)
            labels = batch['label'].to(device)
            
            optimizer.zero_grad()
            outputs = model(features)
            loss = criterion(outputs, labels)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            train_loss += loss.item()
        
        # Validate
        model.eval()
        all_preds = []
        all_labels = []
        
        with torch.no_grad():
            for batch in val_loader:
                features = batch['features'].to(device)
                labels = batch['label'].to(device)
                
                outputs = model(features)
                preds = torch.argmax(outputs, dim=1)
                
                all_preds.extend(preds.cpu().numpy())
                all_labels.extend(labels.cpu().numpy())
        
        val_f1 = f1_score(all_labels, all_preds, average='weighted')
        
        # Report to Optuna
        trial.report(val_f1, epoch)
        
        # Pruning
        if trial.should_prune():
            raise optuna.TrialPruned()
        
        # Early stopping
        if val_f1 > best_val_f1:
            best_val_f1 = val_f1
            patience_counter = 0
        else:
            patience_counter += 1
            if patience_counter >= patience:
                break
    
    return best_val_f1

def main():
    print("Phase 4: Hyperparameter Search (Optuna)")
    print("-" * 60)
    
    # Create study
    study = optuna.create_study(
        direction='maximize',
        pruner=MedianPruner(n_startup_trials=3, n_warmup_steps=3),
        study_name='regime_lstm_tuning'
    )
    
    # Run optimization (10 trials for practicality, can increase to 20)
    n_trials = 10
    print(f"Running {n_trials} trials...")
    study.optimize(objective, n_trials=n_trials, timeout=None)
    
    # Results
    print("\n" + "=" * 60)
    print("Optimization Complete")
    print("=" * 60)
    print(f"Best F1 Score: {study.best_value:.4f}")
    print("\nBest Hyperparameters:")
    for key, value in study.best_params.items():
        print(f"  {key}: {value}")
    
    # Save best params
    models_dir = Path("models")
    models_dir.mkdir(exist_ok=True)
    
    with open(models_dir / "best_lstm_params.json", "w") as f:
        json.dump(study.best_params, f, indent=2)
    
    print(f"\nSaved best parameters to models/best_lstm_params.json")
    print("\nNext step: Run train_lstm.py with these parameters")

if __name__ == "__main__":
    main()
