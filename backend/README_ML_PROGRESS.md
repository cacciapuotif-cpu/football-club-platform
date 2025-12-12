# ML Progress - Guida Rapida

## 🚀 Avvio in 60 Secondi

### 1. Setup Backend (30s)

```bash
cd backend

# Installa dipendenze (se necessario)
pip install -r requirements.txt

# Crea seed data con giocatori e 60-90 giorni di dati wellness
python scripts/seed_demo_data.py

# Avvia server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 2. Setup Frontend (30s)

```bash
cd frontend

# Installa dipendenze
npm ci

# Avvia dev server
npm run dev
```

### 3. Verifica

Apri `http://localhost:3000/ml-predictive` nel browser.

Dovresti vedere:
- ✅ Model Info card con framework, version, metrics
- ✅ Selector giocatori
- ✅ Dopo selezione: Progress scores 30/60/90 giorni
- ✅ Radar chart con metriche
- ✅ Sparkline con trend ultimi 30 giorni
- ✅ Injury risk (se disponibile)
- ✅ Explainability factors

## 📡 Endpoint API

### GET /ml/model-card
Informazioni sul modello ML.

**Response:**
```json
{
  "framework": "sklearn",
  "version": "1.0.0",
  "trained_at": "2025-01-15T10:00:00Z",
  "features_count": 12,
  "metrics": {
    "mae": 0.15,
    "rmse": 0.22,
    "r2": 0.68
  }
}
```

### GET /ml/progress?playerId={uuid}&windows=30,60,90
Progress scores per finestre temporali multiple.

**Response:**
```json
{
  "player_id": "uuid",
  "windows": [
    {
      "window_days": 30,
      "score": 72.5,
      "trend": 5.2,
      "metrics": {...}
    }
  ],
  "radar_data": [...],
  "sparkline_data": [...]
}
```

### GET /ml/predict?playerId={uuid}
Predizioni ML complete con injury risk.

**Response:**
```json
{
  "player_id": "uuid",
  "prediction_date": "2025-01-15",
  "progress_score_30d": 72.5,
  "progress_score_60d": 70.1,
  "progress_score_90d": 68.3,
  "injury_risk": 0.15,
  "injury_risk_level": "Low",
  "explainability": {...}
}
```

## 🧪 Test

### E2E Playwright
```bash
cd frontend
npx playwright test ml-predictive.spec.ts --trace=on
```

### k6 Smoke Test
```bash
cd tests/k6
k6 run ml_smoke.js --env BASE_URL=http://localhost:8000 --env PLAYER_ID=<player-uuid>
```

### Build Produzione
```bash
cd frontend
npm run build
npm run start
# Apri http://localhost:3000/ml-predictive
```

## 📊 Componenti Frontend

- `components/ml/ProgressRadar.tsx` - Radar chart per metriche
- `components/ml/ProgressSparkline.tsx` - Sparkline per trend
- `components/ml/ModelInfo.tsx` - Card informazioni modello
- `app/ml-predictive/page.tsx` - Pagina principale

## 🔧 Configurazione

### Backend
- Router: `backend/app/routers/ml_progress.py`
- Model card: `backend/models/model_card.json`
- Seed script: `backend/scripts/seed_demo_data.py`

### Frontend
- API URL: `frontend/.env.local` → `NEXT_PUBLIC_API_URL=http://localhost:8000`
- Pagina: `frontend/app/ml-predictive/page.tsx`

## 🐛 Troubleshooting

### "Nessun modello ML caricato"
- Verifica che `backend/models/model_card.json` esista
- Il router ritorna un default se il file non esiste

### "Dati insufficienti (min 30 giorni)"
- Esegui `python scripts/seed_demo_data.py` per creare dati demo
- Verifica che il giocatore abbia almeno 30 giorni di dati wellness

### CORS Errors
- Verifica che il backend abbia CORS configurato per `http://localhost:3000`
- Controlla `backend/app/main.py` → `CORSMiddleware`

### 401 Unauthorized
- In dev, imposta `SKIP_AUTH=True` in `.env` del backend
- Oppure fornisci token JWT valido nell'header

## 📝 Note

- I progress scores sono calcolati usando pesi per normalizzare metriche diverse
- Injury risk è una euristica basata su progress scores e trend
- Le metriche wellness devono avere `validity='valid'` per essere incluse

