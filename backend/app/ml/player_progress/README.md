# Player Progress Multi-Task ML Framework

## Overview

This module implements a PyTorch-based multi-task learning framework for predicting player progress across four dimensions:

1. **Injury Risk** (binary classification)
2. **Technical Progress** (3-class: worsening/stable/improving)
3. **Tactical Progress** (3-class: worsening/stable/improving)  
4. **Psychological Progress** (3-class: worsening/stable/improving)

## Architecture

### Model: PlayerMultiTaskNet

- **Input**: 18 features derived from player data
- **Architecture**: Shared trunk (2 fully-connected layers) + 4 task-specific heads
- **Outputs**:
  - `injury_logit`: 1 logit (binary)
  - `technical_logits`: 3 logits (3-class)
  - `tactical_logits`: 3 logits (3-class)
  - `psych_logits`: 3 logits (3-class)

### Features (18 total)

Built from real database data:

1-3. **Load metrics**: ACWR, acute load (7d), chronic load (28d)
4-6. **Sleep**: short-term avg (7d), medium-term avg (28d), quality
7-11. **Wellness**: soreness, fatigue, stress, mood, motivation
12-16. **Coach ratings**: technical, tactical, psychological, attitude, teamwork
17-18. **Match performance**: coach rating, performance index

## Files

- `model.py`: PyTorch model architecture
- `config.py`: Configuration (INPUT_DIM, MODEL_PATH, PROGRESS_LABELS, etc.)
- `features.py`: Feature engineering from DB (TrainingSession, WellnessData, PlayerTrainingStats, Match, etc.)
- `inference.py`: Model loading and prediction (with graceful fallback if PyTorch unavailable)
- `train.py`: Training pipeline (Dataset, DataLoader, training loop)
- `seed_demo.py`: Demo data generator for testing

## API Endpoints

### 1. Get Player Progress Snapshot
```
GET /api/v1/ml/player-progress/{player_id}
```

**Response:**
```json
{
  "player_id": "uuid",
  "injury": {
    "probability": 0.23,
    "level": "green"
  },
  "technical": {
    "class": "improving",
    "probabilities": [0.1, 0.3, 0.6]
  },
  "tactical": { ... },
  "psychological": { ... }
}
```

### 2. Get Player Progress History
```
GET /api/v1/ml/player-progress/history/{player_id}?days=60
```

**Response:**
```json
{
  "player_id": "uuid",
  "days": 60,
  "history": [
    {
      "date": "2025-01-01",
      "injury_probability": 0.20,
      "technical_index": 0.55,
      "tactical_index": 0.48,
      "psychological_index": 0.60
    },
    ...
  ]
}
```

### 3. Health Check
```
GET /api/v1/ml/player-progress/health
```

**Response:**
```json
{
  "status": "ok",
  "torch_available": true,
  "torch_version": "2.1.0",
  "cuda_available": false,
  "model_architecture_ok": true,
  "model_file_exists": true,
  "model_path": "models/player_multi_task_net.pt",
  "config": {
    "INPUT_DIM": 18,
    "HIDDEN_DIM": 64,
    "PROGRESS_LABELS": {...}
  },
  "inference_mode": "pytorch",
  "message": "PyTorch model ready"
}
```

### 4. Seed Demo Data
```
POST /api/v1/ml/seed-demo-data
```

Generates 70-95 days of realistic demo data for all players.

## Usage

### 1. Seed Demo Data

```bash
# Via CLI
python -m backend.app.ml.player_progress.seed_demo

# Via API
curl -X POST http://localhost:8000/api/v1/ml/seed-demo-data
```

### 2. Train the Model

```bash
python -m backend.app.ml.player_progress.train
```

This will:
- Load players from DB
- Build features for each player
- Derive labels from historical data
- Train PlayerMultiTaskNet
- Save model weights to `models/player_multi_task_net.pt`

### 3. Run Inference

```bash
# Via API
curl http://localhost:8000/api/v1/ml/player-progress/{player_id}
```

The inference automatically:
- Loads the trained model (if available)
- Falls back to deterministic heuristics if PyTorch unavailable or model not trained
- Builds feature vector from DB
- Returns predictions

## Fallback Behavior

If PyTorch is not installed or the model file is missing, the framework gracefully falls back to deterministic heuristics based on feature values. This ensures the API remains functional even without trained weights.

## Frontend Integration

A dashboard page is available at:
```
/players/[id]/progress
```

It displays:
- Current snapshot with traffic lights (injury risk)
- Trend badges (technical/tactical/psychological)
- Historical line charts for all indices

## Configuration

All configuration in `config.py`:

```python
MODEL_PATH = "models/player_multi_task_net.pt"
INPUT_DIM = 18  # Must match feature vector length
HIDDEN_DIM = 64
PROGRESS_LABELS = {0: "worsening", 1: "stable", 2: "improving"}
LOSS_WEIGHTS = {"injury_risk": 1.0, ...}
WINDOWS = {"short_term": 7, "medium_term": 28}
```

## Requirements

- PyTorch (optional, graceful fallback if unavailable)
- SQLAlchemy (async)
- NumPy
- FastAPI

## Development

To add new features:
1. Update `features.py` to compute the new feature
2. Update `INPUT_DIM` in `config.py`
3. Retrain the model

To modify the model architecture:
1. Update `model.py`
2. Ensure `forward()` returns the expected dict keys
3. Update `inference.py` if output processing changes
4. Retrain the model

