# Fase 7 - Verifica funzionale motore PyTorch

Data audit: 2026-07-05.

Scope: verifica reale di import, pesi, training, MLflow, inferenza API e SHAP. Ho eseguito comandi Docker, curl, query Postgres e probe di forward pass. Script di probe usato: `audit/probe_ml_engine.py`.

## 1. IMPORT & AMBIENTE

### Requirements

PyTorch e dichiarato nei requirements backend:

- `backend/requirements.txt:48` contiene `shap>=0.45,<1.0`.
- `backend/requirements.txt:49` contiene `torch>=2.1.0,<2.2.0`.
- `backend/requirements.txt:50` contiene `torchvision>=0.16.0,<0.17.0`.
- `backend/requirements.txt:102` contiene `mlflow>=2.15,<3`.

Comando:

```bash
grep -nE "torch|pytorch|shap|mlflow" backend/requirements.txt backend/requirements-prod.txt backend/pyproject.toml 2>/dev/null
```

Output:

```text
backend/requirements.txt:48:shap>=0.45,<1.0
backend/requirements.txt:49:torch>=2.1.0,<2.2.0
backend/requirements.txt:50:torchvision>=0.16.0,<0.17.0
backend/requirements.txt:102:mlflow>=2.15,<3
```

### Container backend/worker

Stato iniziale container:

```bash
docker ps -a --filter name=football_club_platform_backend --filter name=football_club_platform_worker --format '{{.Names}}\t{{.Status}}\t{{.Image}}'
```

Output:

```text
football_club_platform_backend	Exited (128) 13 days ago	football-club-platform-backend:latest
football_club_platform_worker	Exited (1) 13 days ago	football-club-platform-worker:latest
```

Comando richiesto sul backend:

```bash
docker exec football_club_platform_backend python -c "import torch; print(torch.__version__)"
```

Output:

```text
Error response from daemon: container ... is not running
```

Tentativo di avvio backend:

```bash
docker start football_club_platform_backend
```

Output:

```text
failed to bind port 0.0.0.0:8000/tcp: ... bind: address already in use
```

Quindi: NON VERIFICABILE via `docker exec` sul container backend storico, perche il container non e in esecuzione e non parte su porta 8000.

Verifica equivalente sull'immagine backend:

```bash
docker run --rm --entrypoint python football-club-platform-backend:latest -c "import torch; print(torch.__version__)"
```

Output:

```text
2.1.2+cu121
```

Comando richiesto sul worker, dopo avvio temporaneo del worker:

```bash
docker exec football_club_platform_worker python -c "import torch; print(torch.__version__)"
```

Output:

```text
2.1.2+cu121
```

Nota operativa: ho fermato il worker dopo il test, per ripristinare lo stato precedente.

### Ambiente locale

Il virtualenv locale backend non ha PyTorch installato:

```bash
backend/.venv/bin/python backend/scripts/verify_pytorch.py
```

Output:

```text
VERIFICA PYTORCH
...
3. Modelli sono validi PyTorch?
   ERRORE: No module named 'torch'
```

Verdetto ambiente: Docker image backend/worker contiene PyTorch funzionante (`2.1.2+cu121`); venv locale no; container backend storico non parte.

## 2. ARCHITETTURA

Classi `nn.Module` reali trovate:

| Classe | File:riga | Descrizione |
|---|---|---|
| `ReadinessNet` | `backend/app/ml/models/readiness_pytorch.py:25` | Rete multi-task a 4 feature: performance, uncertainty, overload probability, risk logits. |
| `WellnessNet` | `backend/app/ml/models/wellness_pytorch_model.py:39` | Rete multi-task a 10 feature wellness: performance, uncertainty, overload probability, risk logits, attention. |
| `PerformanceNet` | `backend/app/ml/models/performance_pytorch.py:31` | Rete youth performance/growth/injury risk a 8 feature. |
| `PlayerMultiTaskNet` | `backend/app/ml/player_progress/model.py:16` | Rete multi-task semplice a 18 feature: injury logit, technical/tactical/psych logits. |

Evidenza architecture Readiness:

- Feature fisse: `backend/app/ml/models/readiness_pytorch.py:20` usa `["age_years", "position_code", "session_load", "wellness_score"]`.
- Layer: `backend/app/ml/models/readiness_pytorch.py:40`-`backend/app/ml/models/readiness_pytorch.py:55`.
- Forward pass reale: `backend/app/ml/models/readiness_pytorch.py:57`-`backend/app/ml/models/readiness_pytorch.py:80`.

Evidenza architecture Wellness:

- Feature wellness: `backend/app/ml/core/wellness_feature_engine.py:22`-`backend/app/ml/core/wellness_feature_engine.py:33`.
- Layer: `backend/app/ml/models/wellness_pytorch_model.py:52`-`backend/app/ml/models/wellness_pytorch_model.py:71`.
- Forward pass reale: `backend/app/ml/models/wellness_pytorch_model.py:73`-`backend/app/ml/models/wellness_pytorch_model.py:90`.

Valutazione tecnica: non e un guscio vuoto a livello PyTorch. Ci sono `nn.Module`, forward pass, checkpoint caricabili e inferenza deterministica. Pero per "injury prediction su dati wellness" l'architettura non e sufficiente: il modello wellness predice uno score di performance derivato da formula, non eventi injury reali; `compute_performance_score` e una formula manuale in `backend/app/ml/core/wellness_feature_engine.py:41`-`backend/app/ml/core/wellness_feature_engine.py:83`.

## 3. PESI

File `.pt` applicativi trovati:

```bash
find backend/app backend/scripts backend/models scripts -type f \( -name '*.pt' -o -name '*.pth' -o -name '*.ckpt' \) -print
```

Output:

```text
backend/app/ml/models/readiness_pytorch.pt
backend/app/ml/models/performance_pytorch.pt
backend/app/ml/models/wellness_pytorch.pt
backend/models/player_multi_task_net.pt
```

Probe reale dentro immagine backend:

```bash
docker run --rm -v /DATA/progetti/football-club-platform:/workspace -w /workspace football-club-platform-backend:latest python audit/probe_ml_engine.py
```

Output rilevante:

```json
{
  "torch_version": "2.1.2+cu121",
  "checkpoints": [
    {
      "path": "backend/app/ml/models/readiness_pytorch.pt",
      "bytes": 29990,
      "keys": ["feature_mean", "feature_names", "feature_std", "model_state_dict", "model_version"],
      "model_version": "pytorch-readiness-2.0.0",
      "param_count": 5404
    },
    {
      "path": "backend/app/ml/models/performance_pytorch.pt",
      "bytes": 156709,
      "keys": ["feature_mean", "feature_std", "is_trained", "last_training_date", "model_state_dict", "model_version"],
      "model_version": "pytorch-performance-2.0.0",
      "is_trained": true,
      "last_training_date": "2025-11-16T06:11:22.058414",
      "param_count": 35727
    },
    {
      "path": "backend/app/ml/models/wellness_pytorch.pt",
      "bytes": 31946,
      "model_version": "wellness-pytorch-1.0.0",
      "param_count": 5878
    },
    {
      "path": "backend/models/player_multi_task_net.pt",
      "bytes": 28626,
      "type": "OrderedDict",
      "param_count": 6026
    }
  ]
}
```

Script di verifica esistente:

```bash
docker run --rm -v /DATA/progetti/football-club-platform:/workspace -w /workspace football-club-platform-backend:latest python backend/scripts/verify_pytorch.py
```

Output:

```text
OK readiness_pytorch.pt (29 KB)
OK performance_pytorch.pt (153 KB)
OK inference_service.py usa ReadinessPyTorchService
OK performance_predictor.py usa YouthPerformancePyTorchPredictor
OK Readiness: pytorch-readiness-2.0.0
OK Performance: pytorch-performance-2.0.0
   Trained: True
   Last training: 2025-11-16T06:11:22.058414
```

### Pesi addestrati o random?

Risposta differenziata:

- `performance_pytorch.pt`: ha metadati `is_trained=true` e `last_training_date`; pero lo script di training principale genera dati sintetici in `backend/scripts/train_pytorch_models.py:81`-`backend/scripts/train_pytorch_models.py:123`.
- `readiness_pytorch.pt`: contiene `feature_mean/std` e `model_state_dict`; lo script di training genera dati sintetici in `backend/scripts/train_pytorch_models.py:54`-`backend/scripts/train_pytorch_models.py:78`; non ha metadato `is_trained`.
- `wellness_pytorch.pt`: risulta registrato nel DB con 4.790 sample e metriche, ma il target e calcolato da formula manuale, non da infortuni reali. Vedi query DB sotto.
- `player_multi_task_net.pt`: e solo `OrderedDict` senza metadati di training; non posso dimostrare se sia training reale o inizializzazione salvata.

Query DB:

```bash
docker exec football_club_platform_db psql -U app -d football_club_platform -c "select version, training_samples, mae, rmse, r2, is_active, is_production, trained_at from ml_model_versions order by trained_at desc limit 10;"
```

Output:

```text
version                | training_samples | mae                | rmse               | r2                 | is_active | is_production | trained_at
wellness-pytorch-1.0.0 | 4790             | 1.4828099012374878 | 2.2911007404327393 | 0.9194733574986458 | t         | t             | 2026-02-26 16:20:31.80591
```

Ma:

```bash
docker exec football_club_platform_db psql -U app -d football_club_platform -c "select count(*) as injuries from injuries; select count(*) filter (where injury_concern = true) as injury_concern_true, count(*) as training_stats_rows from player_training_stats;"
```

Output:

```text
injuries
0

injury_concern_true | training_stats_rows
0                   | 0
```

Conclusione pesi: ci sono pesi caricabili e non sono assenza totale/random puro. Pero non sono un modello injury prediction addestrato su eventi injury reali: il DB ha zero infortuni e zero training stats con injury concern.

## 4. TRAINING

### Training loop vero

Esistono training loop reali:

- Readiness: optimizer/loss/backward in `backend/app/ml/models/readiness_pytorch.py:211`-`backend/app/ml/models/readiness_pytorch.py:245`; save in `backend/app/ml/models/readiness_pytorch.py:276`-`backend/app/ml/models/readiness_pytorch.py:288`.
- Wellness: optimizer/loss setup in `backend/app/ml/models/wellness_pytorch_model.py:175`-`backend/app/ml/models/wellness_pytorch_model.py:183`; backward/step in `backend/app/ml/models/wellness_pytorch_model.py:196`-`backend/app/ml/models/wellness_pytorch_model.py:207`; save/load in `backend/app/ml/models/wellness_pytorch_model.py:299`-`backend/app/ml/models/wellness_pytorch_model.py:309`.
- Player progress: optimizer/loss/backward in `backend/app/ml/player_progress/train.py:272`-`backend/app/ml/player_progress/train.py:308`; save in `backend/app/ml/player_progress/train.py:317`-`backend/app/ml/player_progress/train.py:319`.

### Dati training

Wellness DB training:

- Script dice di usare `wellness_data + players` in `backend/scripts/train_from_db.py:1`-`backend/scripts/train_from_db.py:8`.
- Estrae dataset in `backend/scripts/train_from_db.py:71`-`backend/scripts/train_from_db.py:77`.
- Split/train/val/salvataggio in `backend/scripts/train_from_db.py:79`-`backend/scripts/train_from_db.py:115`.
- Registra modello in `ml_model_versions` in `backend/scripts/train_from_db.py:116`-`backend/scripts/train_from_db.py:165`.
- Feature engine costruisce dataset da `players` join `wellness_data` in `backend/app/ml/core/wellness_feature_engine.py:192`-`backend/app/ml/core/wellness_feature_engine.py:202`.
- Target `y` e `compute_performance_score(feats)` in `backend/app/ml/core/wellness_feature_engine.py:247`-`backend/app/ml/core/wellness_feature_engine.py:253`, non injury outcome reale.

Query dati disponibili:

```bash
docker exec football_club_platform_db psql -U app -d football_club_platform -c "select count(*) as players from players; select count(*) as wellness_rows from wellness_data; select count(*) as ml_model_versions from ml_model_versions;"
```

Output:

```text
players: 236
wellness_rows: 21242
ml_model_versions: 1
```

### MLflow

Comando richiesto:

```bash
curl -s http://localhost:5000/api/2.0/mlflow/experiments/search -X POST -d '{"max_results":10}' -H "Content-Type: application/json"
```

Output:

```json
{
  "experiments": [
    {
      "experiment_id": "0",
      "name": "Default",
      "artifact_location": "s3://football-media/mlflow/0",
      "lifecycle_stage": "active"
    }
  ]
}
```

Search run:

```bash
curl -s http://localhost:5000/api/2.0/mlflow/runs/search -X POST -d '{"experiment_ids":["0"],"max_results":10}' -H "Content-Type: application/json"
```

Output:

```json
{}
```

Verdetto MLflow: server raggiungibile, esperimento default presente, ma nessuna run reale con metriche visibile. Quindi lo storico training non e tracciato in MLflow, nonostante `backend/app/services/mlflow_service.py:26`-`backend/app/services/mlflow_service.py:33` supporti log metriche/parametri.

## 5. INFERENZA END-TO-END

### Percorso API readiness

Router montato:

- `backend/app/main.py:316` include `ml_readiness.router` con prefix `/api/v1/ml`.

Endpoint:

- `POST /api/v1/ml/readiness/predict` in `backend/app/routers/ml_readiness.py:47`-`backend/app/routers/ml_readiness.py:63`.
- L'endpoint chiama `ensure_model_ready()` e `service.predict(...)` in `backend/app/routers/ml_readiness.py:52`-`backend/app/routers/ml_readiness.py:53`.
- `ensure_model_ready` restituisce singleton in `backend/app/ml/inference_service.py:130`-`backend/app/ml/inference_service.py:132`.
- Il service carica `readiness_pytorch.pt` in `backend/app/ml/inference_service.py:42`-`backend/app/ml/inference_service.py:55`.
- La predizione chiama `self.pytorch_service.predict(feature_map)` in `backend/app/ml/inference_service.py:97`-`backend/app/ml/inference_service.py:123`.
- Il forward PyTorch avviene in `backend/app/ml/models/readiness_pytorch.py:121`-`backend/app/ml/models/readiness_pytorch.py:138`, che chiama `self.model(x)` in `backend/app/ml/models/readiness_pytorch.py:131`-`backend/app/ml/models/readiness_pytorch.py:132`.

### Avvio backend temporaneo

Il container backend storico non parteva. Ho avviato un backend temporaneo su `localhost:8019`, con `SKIP_AUTH=true`, `STORAGE_BACKEND=local`, network Docker corretta, e l'ho rimosso a fine test.

Logs:

```text
INFO:app.services.storage:Storage initialized: backend=local
INFO:app.ml.models.performance_pytorch:PyTorch model loaded from /app/app/ml/models/performance_pytorch.pt
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:app.ml.models.readiness_pytorch:Model loaded from /app/app/ml/models/readiness_pytorch.pt
INFO:app.ml.inference_service:ReadinessInferenceService initialized with PyTorch backend
INFO: ... "POST /api/v1/ml/readiness/predict HTTP/1.1" 200 OK
```

Health:

```bash
curl -s http://localhost:8019/healthz
```

Output:

```json
{"status":"ok","service":"Football Club Platform API","version":"1.0.0"}
```

### Chiamate reali

Payload A:

```bash
curl -s http://localhost:8019/api/v1/ml/readiness/predict -H 'Content-Type: application/json' -d '{"age_years":22,"position_code":2,"session_load":650,"wellness_score":75}'
```

Output 1:

```json
{"expected_performance":99.880859375,"confidence_lower":90.18692348480225,"confidence_upper":100.0,"overload_probability":0.000001306245508203574,"overload_risk_level":"low","threshold":"in_crescita","feature_importances":{"age_years":0.15880098938941956,"position_code":0.5831831693649292,"session_load":0.08089473098516464,"wellness_score":0.1771211475133896},"model_version":"pytorch-readiness-2.0.0"}
```

Output 2 con payload identico:

```json
{"expected_performance":99.880859375,"confidence_lower":90.18692348480225,"confidence_upper":100.0,"overload_probability":0.000001306245508203574,"overload_risk_level":"low","threshold":"in_crescita","feature_importances":{"age_years":0.15880098938941956,"position_code":0.5831831693649292,"session_load":0.08089473098516464,"wellness_score":0.1771211475133896},"model_version":"pytorch-readiness-2.0.0"}
```

Payload B pessimo:

```bash
curl -s http://localhost:8019/api/v1/ml/readiness/predict -H 'Content-Type: application/json' -d '{"age_years":34,"position_code":4,"session_load":900,"wellness_score":40}'
```

Output:

```json
{"expected_performance":99.921142578125,"confidence_lower":90.21815414428711,"confidence_upper":100.0,"overload_probability":0.9993411898612976,"overload_risk_level":"low","threshold":"in_crescita","feature_importances":{"age_years":0.028842680156230927,"position_code":0.011279936879873276,"session_load":0.7076072692871094,"wellness_score":0.2522701323032379},"model_version":"pytorch-readiness-2.0.0"}
```

Interpretazione:

- Non e random: input identico produce output identico.
- Non e hardcoded puro: input diverso modifica overload e feature importances.
- E un forward pass PyTorch reale: codice path sopra + log `Model loaded`.
- Pero e semanticamente rotto per decisione sportiva/sanitaria: payload pessimo produce comunque `expected_performance` ~99.9 e `risk low`. Questo rende il modello non affidabile per readiness/injury risk reale.

### Forward pass offline

Dal probe:

```json
"player_progress_forward": {
  "loaded": true,
  "zeros_1": {"injury_logit": [[-0.09305500239133835]], "...": "..."},
  "zeros_2": {"injury_logit": [[-0.09305500239133835]], "...": "..."},
  "ones": {"injury_logit": [[0.0013340000296011567]], "...": "..."}
}
```

Anche `PlayerMultiTaskNet` fa forward reale e deterministico, ma senza metadati non posso dimostrare training reale.

## 6. SHAP

SHAP non e calcolato davvero.

Evidenze:

- `shap` e nei requirements (`backend/requirements.txt:48`), ma il grep applicativo non trova `DeepExplainer`, `KernelExplainer`, `GradientExplainer`, `TreeExplainer` o `shap_values` nel codice runtime.
- `backend/app/routers/progress_ml.py:1`-`backend/app/routers/progress_ml.py:4` dichiara "mock SHAP explanations".
- `backend/app/routers/progress_ml.py:102`-`backend/app/routers/progress_ml.py:107` dice esplicitamente "Mock SHAP values".
- `backend/app/routers/progress_ml.py:118`-`backend/app/routers/progress_ml.py:127` ritorna importances statiche: `acwr=0.32`, `sleep_quality=0.18`, ecc.
- `backend/app/routers/ml_progress.py:24`-`backend/app/routers/ml_progress.py:29` definisce solo path JSON `SHAP_PATH = MODELS_DIR / "shap_progress.json"`, non un calcolo SHAP.
- `backend/app/routers/predictions.py:102`-`backend/app/routers/predictions.py:127` era gia evidenziato nell'audit precedente come SHAP-like fisso.

Le `feature_importances` dei modelli PyTorch sono attention/softmax interne:

- Readiness attention in `backend/app/ml/models/readiness_pytorch.py:54`-`backend/app/ml/models/readiness_pytorch.py:60`.
- Wellness attention in `backend/app/ml/models/wellness_pytorch_model.py:55`-`backend/app/ml/models/wellness_pytorch_model.py:76`.

Queste non sono SHAP.

## 7. VERDETTO

Classificazione: **C) Guscio PyTorch presente ma inferenza fake — serve rifare la pipeline**.

Motivazione precisa:

- PyTorch non e assente: `torch 2.1.2+cu121` importa in immagine backend e worker.
- Le reti sono reali: `ReadinessNet`, `WellnessNet`, `PerformanceNet`, `PlayerMultiTaskNet`.
- I pesi esistono e si caricano.
- L'endpoint `/api/v1/ml/readiness/predict` esegue un forward pass reale.
- Pero il valore ML di injury prediction non e reale:
  - readiness/performance hanno training sintetico in `backend/scripts/train_pytorch_models.py:54`-`backend/scripts/train_pytorch_models.py:123`;
  - wellness ha training su DB, ma target formula in `backend/app/ml/core/wellness_feature_engine.py:41`-`backend/app/ml/core/wellness_feature_engine.py:83`, non outcome injury;
  - Postgres ha `injuries = 0` e `player_training_stats = 0`;
  - MLflow non ha run reali (`runs/search` ritorna `{}`);
  - SHAP e mock/statico;
  - l'endpoint reale produce output clinicamente/sportivamente incoerente: input pessimo => performance ~99.9 e risk low.

Quindi: infrastruttura PyTorch parziale presente, ma pipeline injury prediction production-grade da rifare.

### Effort per arrivare ad A

Stima realistica:

- Se il dataset storico reale e gia disponibile fuori repo: **8-12 settimane-uomo** per data contract, labeling, training, validazione, calibration, SHAP reale, model registry, CI ML e monitoraggio.
- Se il dataset va raccolto da zero presso club amatoriali: **4-9 mesi calendario** prima di un primo modello credibile, perche servono eventi injury osservati e follow-up.

### Dataset minimo credibile per primo training

Minimo assoluto per un primo modello non ingannevole:

- **10-15 squadre**.
- **250-400 atleti**.
- **180-270 giorni** di dati wellness/training load quasi giornalieri.
- **>=100 eventi injury time-loss verificati**, con data insorgenza, tipo, severita, giorni di assenza, return-to-play.
- Completezza wellness/training load **>=70%** per atleta.
- Dati da includere: sleep hours/quality, fatigue, soreness/DOMS, stress, mood, training load sRPE/minuti, match minutes, ACWR, ruolo, eta, storico infortuni, calendario, superficie/campo se disponibile.

Sotto questi numeri, meglio vendere il modulo come **readiness euristica/monitoraggio wellness**, non come injury prediction ML.
