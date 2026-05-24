# ML Route Matrix

_Aggiornato: 2026-04-30_

## Keep

- `/api/v1/ml/wellness/*`
  - Stato: `keep`
  - Runtime: `PyTorch`
  - Note: flusso moderno wellness, model-driven
- `/api/v1/ml/readiness/predict`
  - Stato: `keep`
  - Runtime: `PyTorch`
  - Note: inferenza diretta readiness
- `/api/v1/ml/player-progress/{player_id}`
  - Stato: `keep`
  - Runtime: `PyTorch` con fallback se mancano pesi/torch
  - Note: tenere ma rendere esplicito il fallback
- `/api/v1/youth-ml/*`
  - Stato: `keep-with-hardening`
  - Runtime: `PyTorch`
  - Note: estrazione feature ancora parzialmente demo/TODO

## Transitional

- `/api/v1/ml/readiness/{player_id}`
  - Stato: `transitional`
  - Runtime: legge `MLPrediction` da DB
  - Note: la provenance del record non e' garantita PyTorch
- `/api/v1/players/{player_id}/progress`
- `/api/v1/players/{player_id}/overview`
- `/api/v1/players/{player_id}/training-load`
- `/api/v1/players/{player_id}/readiness`
  - Stato: `transitional`
  - Runtime: aggregazioni e scoring backend, non ML
  - Note: tenere come operational analytics, non vendere come ML

## Legacy

- `/api/v1/analytics/player/{player_id}/predictions`
- `/api/v1/analytics/retrain`
  - Stato: `legacy`
  - Runtime: `sklearn`
  - Note: compatibilita' storica, non stack target
- `/api/v1/ml/predict/performance/{player_id}`
- `/api/v1/ml/predict/injury-risk/{player_id}`
  - Stato: `legacy`
  - Runtime: `LightGBM` baseline sintetico / opzionale
  - Note: non allineato al target PyTorch
- `/api/v1/progress-ml/*`
  - Stato: `legacy`
  - Runtime: euristico / placeholder
  - Note: commenti interni parlano di XGBoost futuro, non implementato

## Stub Or Disabled

- `/api/v1/ml/predict_frame`
  - Stato: `stub`
  - Runtime: mock response
- `backend/app/routers/ml_progress.py`
  - Stato: `disabled-by-default`
  - Runtime: demo/euristico
  - Note: non montato con `ENABLE_LEGACY_ML_DEMO_ROUTES=False`

## Decision

- Stack target da comunicare nel prodotto: `PyTorch`
- `sklearn` deve restare confinato ai flussi legacy fino a rimozione
- readiness/progress rule-based devono essere etichettati come analytics/scoring, non come ML
