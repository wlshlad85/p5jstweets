#!/usr/bin/env python
"""Train LSTM with Optuna-optimized hyperparameters"""
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
import numpy as np
import json
from pathlib import Path
from sklearn.metrics import classification_report, f1_score, accuracy_score
import time

from src.ml.regime_dataset import RegimeDataset
from src.ml.regime_model import RegimeLSTM

def train_lstm_tuned():
    print("Phase 4: Training Tuned LSTM Model")
    print("-" * 60)
    
    # Load best hyperparameters
    with open("models/best_lstm_params.json", "r") as f:
        params = json.load(f)
    
    print("\nUsing optimized hyperparameters:")
    for k, v in params.items():
        print(f"  {k}: {v}")
    
    BATCH_SIZE = 64
    EPOCHS = 50
    DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    
    print(f"\nDevice: {DEVICE}")
    if DEVICE.type == 'cuda':
        print(f"GPU: {torch.cuda.get_device_name(0)}")
    
    # Load Data with tuned sequence length
    SEQ_LEN = params['sequence_length']
    print(f"\nLoading datasets (seq_len={SEQ_LEN})...")
    
    train_dataset = RegimeDataset(
        "data/splits/train_features.h5", 
        "data/splits/train_labels.csv", 
        sequence_length=SEQ_LEN
    )
    val_dataset = RegimeDataset(
        "data/splits/val_features.h5", 
        "data/splits/val_labels.csv", 
        sequence_length=SEQ_LEN
    )
    test_dataset = RegimeDataset(
        "data/splits/test_features.h5", 
        "data/splits/test_labels.csv", 
        sequence_length=SEQ_LEN
    )
    
    train_loader = DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_dataset, batch_size=BATCH_SIZE, shuffle=False, num_workers=0)
    test_loader = DataLoader(test_dataset, batch_size=BATCH_SIZE, shuffle=False, num_workers=0)
    
    print(f"Train samples: {len(train_dataset)}")
    print(f"Val samples:   {len(val_dataset)}")
    
    # Initialize Model with tuned params
    model = RegimeLSTM(
        input_size=train_dataset.n_features,
        hidden_size_1=params['hidden_size_1'],
        hidden_size_2=params['hidden_size_2'],
        num_classes=4,
        dropout=params['dropout']
    ).to(DEVICE)
    
    # Class weights from Optuna
    class_weights = torch.tensor([
        params['weight_quiet_trend'],
        params['weight_volatile_trend'],
        params['weight_quiet_range'],
        params['weight_noise']
    ], dtype=torch.float32).to(DEVICE)
    
    print(f"\nClass weights: {class_weights.cpu().numpy()}")
    
    # Loss & Optimizer
    criterion = nn.CrossEntropyLoss(weight=class_weights)
    optimizer = optim.AdamW(model.parameters(), lr=params['learning_rate'], weight_decay=1e-4)
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='max', factor=0.5, patience=5)
    
    # Training Loop
    best_val_f1 = 0.0
    models_dir = Path("models")
    models_dir.mkdir(exist_ok=True)
    
    print("\nStarting training...")
    start_time = time.time()
    
    for epoch in range(EPOCHS):
        model.train()
        train_loss = 0.0
        
        for batch in train_loader:
            features = batch['features'].to(DEVICE)
            labels = batch['label'].to(DEVICE)
            
            optimizer.zero_grad()
            outputs = model(features)
            loss = criterion(outputs, labels)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            train_loss += loss.item()
        
        avg_train_loss = train_loss / len(train_loader)
        
        # Validation
        model.eval()
        val_loss = 0.0
        all_preds = []
        all_labels = []
        
        with torch.no_grad():
            for batch in val_loader:
                features = batch['features'].to(DEVICE)
                labels = batch['label'].to(DEVICE)
                
                outputs = model(features)
                loss = criterion(outputs, labels)
                val_loss += loss.item()
                
                preds = torch.argmax(outputs, dim=1)
                all_preds.extend(preds.cpu().numpy())
                all_labels.extend(labels.cpu().numpy())
        
        avg_val_loss = val_loss / len(val_loader)
        val_f1 = f1_score(all_labels, all_preds, average='weighted')
        val_acc = accuracy_score(all_labels, all_preds)
        
        scheduler.step(val_f1)
        
        print(f"Epoch {epoch+1}/{EPOCHS} | "
              f"Train Loss: {avg_train_loss:.4f} | "
              f"Val Loss: {avg_val_loss:.4f} | "
              f"Val Acc: {val_acc:.4f} | "
              f"Val F1: {val_f1:.4f}")
        
        # Save best model
        if val_f1 > best_val_f1:
            best_val_f1 = val_f1
            torch.save(model.state_dict(), models_dir / "regime_lstm_tuned.pt")
            print("  --> Saved new best model")
            
    total_time = time.time() - start_time
    print(f"\nTraining complete in {total_time:.1f}s")
    
    # Final Evaluation on Test Set
    print("\nEvaluating on Test Set...")
    model.load_state_dict(torch.load(models_dir / "regime_lstm_tuned.pt"))
    model.eval()
    
    test_preds = []
    test_labels = []
    
    with torch.no_grad():
        for batch in test_loader:
            features = batch['features'].to(DEVICE)
            labels = batch['label'].to(DEVICE)
            
            outputs = model(features)
            preds = torch.argmax(outputs, dim=1)
            
            test_preds.extend(preds.cpu().numpy())
            test_labels.extend(labels.cpu().numpy())
            
    # Metrics
    target_names = ['QUIET_TREND', 'VOLATILE_TREND', 'QUIET_RANGE', 'NOISE']
    report = classification_report(test_labels, test_preds, target_names=target_names, digits=4)
    acc = accuracy_score(test_labels, test_preds)
    f1 = f1_score(test_labels, test_preds, average='weighted')
    
    print(f"\nTuned LSTM Results:")
    print(f"  Accuracy: {acc:.4f}")
    print(f"  F1 Score: {f1:.4f}")
    print("\nClassification Report:")
    print(report)
    
    # Save report
    with open("reports/lstm_tuned_metrics.txt", "w") as f:
        f.write(f"Accuracy: {acc:.4f}\n")
        f.write(f"F1 Score: {f1:.4f}\n")
        f.write("\nClassification Report:\n")
        f.write(report)
    
    print("\nSaved to models/regime_lstm_tuned.pt")

if __name__ == "__main__":
    train_lstm_tuned()

