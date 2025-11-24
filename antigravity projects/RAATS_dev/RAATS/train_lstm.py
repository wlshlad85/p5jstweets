#!/usr/bin/env python
"""Train LSTM model - Phase 3"""
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
import numpy as np
from pathlib import Path
from sklearn.metrics import classification_report, f1_score, accuracy_score
import time

from src.ml.regime_dataset import RegimeDataset
from src.ml.regime_model import RegimeLSTM

def train_lstm():
    print("Phase 3: Training LSTM Model")
    print("-" * 60)
    
    # Configuration
    BATCH_SIZE = 64
    EPOCHS = 50
    LR = 0.0005
    SEQ_LEN = 50
    DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    
    print(f"Device: {DEVICE}")
    if DEVICE.type == 'cuda':
        print(f"GPU: {torch.cuda.get_device_name(0)}")
    
    # Load Data
    print("\nLoading datasets...")
    # Note: Features in splits/ are already scaled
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
    
    # Initialize Model
    model = RegimeLSTM(
        input_size=train_dataset.n_features,
        num_classes=4,
        dropout=0.3
    ).to(DEVICE)
    
    # Loss & Optimizer
    # Class weights to handle imbalance (optional, but good practice)
    # Weights: Inverse frequency or custom
    # NOISE is dominant class, so we might want to downweight it slightly or upweight others
    # For now, using equal weights as baseline did well
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.AdamW(model.parameters(), lr=LR, weight_decay=1e-4)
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
            
            # Gradient clipping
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
        
        # Scheduler step
        scheduler.step(val_f1)
        
        print(f"Epoch {epoch+1}/{EPOCHS} | "
              f"Train Loss: {avg_train_loss:.4f} | "
              f"Val Loss: {avg_val_loss:.4f} | "
              f"Val Acc: {val_acc:.4f} | "
              f"Val F1: {val_f1:.4f}")
        
        # Save best model
        if val_f1 > best_val_f1:
            best_val_f1 = val_f1
            torch.save(model.state_dict(), models_dir / "regime_lstm_best.pt")
            print("  --> Saved new best model")
            
    total_time = time.time() - start_time
    print(f"\nTraining complete in {total_time:.1f}s")
    
    # Final Evaluation on Test Set
    print("\nEvaluating on Test Set...")
    model.load_state_dict(torch.load(models_dir / "regime_lstm_best.pt"))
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
    
    print(f"\nLSTM Results:")
    print(f"  Accuracy: {acc:.4f}")
    print(f"  F1 Score: {f1:.4f}")
    print("\nClassification Report:")
    print(report)
    
    # Save report
    with open("reports/lstm_metrics.txt", "w") as f:
        f.write(f"Accuracy: {acc:.4f}\n")
        f.write(f"F1 Score: {f1:.4f}\n")
        f.write("\nClassification Report:\n")
        f.write(report)

if __name__ == "__main__":
    train_lstm()
