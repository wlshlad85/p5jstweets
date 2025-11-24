# GPU Workflow Visual for RAATS

This diagram outlines the typical GPU‑accelerated workflow used in the RAATS project, from environment setup through model training and deployment.

```mermaid
flowchart TD
    A[Setup GPU Environment] --> B[Install CUDA & Drivers]
    B --> C[Create Conda/Virtual Env]
    C --> D[Install Dependencies (PyTorch, etc.)]
    D --> E[Load Data (OHLCV, Features)]
    E --> F[Prepare Datasets (train/val/test)]
    F --> G[Model Definition (LSTM, LightGBM, etc.)]
    G --> H[Training on GPU]
    H --> I[Validate & Evaluate]
    I --> J[Save Model Artifacts]
    J --> K[Deploy (Docker, Kubernetes)]
    K --> L[Monitoring & Inference]
```

**Key Points**:

- All steps are scripted in the RAATS repo (e.g., `src/ml/training/train.py`).
- GPU resources are managed via Docker images with CUDA base.
- Monitoring uses Prometheus metrics defined in `src/monitoring/`.
