# 02 - Cosa Funziona Davvero

Audit basato su esecuzione comandi locali e lettura sorgente. Stato: **non production-ready**; molte feature dichiarate sono parziali, mock o non verificabili senza correggere dipendenze/test suite.

## Comandi eseguiti

### Frontend build

Comando: `npm run build` in `frontend/`.

Output integrale rilevante:

```text
> football-club-platform-frontend@1.0.0 build
> next build

sh: line 1: next: command not found
```

Esito: **ROTTO / NON VERIFICABILE**. `frontend/node_modules/.bin` non esiste (`ls -la frontend/node_modules/.bin` -> `No such file or directory`), quindi `next` non è installato localmente. Lo script build esiste in `frontend/package.json:7-12`.

### Frontend lint

Comando: `npm run lint` in `frontend/`.

Output integrale rilevante:

```text
> football-club-platform-frontend@1.0.0 lint
> next lint

sh: line 1: next: command not found
```

Esito: **ROTTO / NON VERIFICABILE** per stesso motivo della build. Script in `frontend/package.json:9`.

### Mobile typecheck

Comando: `npx tsc --noEmit` in `mobile/`.

Output integrale:

```text
app/(tabs)/profile.tsx(47,22): error TS2339: Property 'permissions' does not exist on type 'never'.
app/(tabs)/profile.tsx(67,35): error TS7006: Parameter 'permission' implicitly has an 'any' type.
```

Esito: **ROTTO**. Il typecheck mobile fallisce. Il file usa `me?.permissions ?? meMock.permissions` in `mobile/app/(tabs)/profile.tsx:47` e mappa `permissions.map((permission)` senza tipo in `mobile/app/(tabs)/profile.tsx:67`.

### Backend pytest

Comando 1: `pytest` in `backend/`.

Output rilevante:

```text
collected 122 items / 2 errors
INTERNALERROR> PermissionError: [Errno 13] Permission denied: 'htmlcov/style_cb_9ff733b0.css'
======================== 92 warnings, 2 errors in 2.18s ========================
```

Root cause ambientale: `backend/htmlcov` è proprietà `root root`, quindi pytest-cov non riesce a scrivere (`backend/htmlcov` permessi rilevati da `ls -ld`: `drwxr-xr-x 2 root root ...`). Config coverage HTML in `backend/pytest.ini:8-11`.

Comando 2: `pytest -o addopts=--verbose --tb=short --asyncio-mode=auto` in `backend/` per bypassare coverage.

Output integrale dei failure:

```text
collected 122 items / 2 errors

ERROR collecting tests/test_cors.py
tests/test_cors.py:12: in <module>
    from backend.app.config import settings
E   ModuleNotFoundError: No module named 'backend'

ERROR collecting tests/test_seeds_players.py
E     File "/DATA/progetti/football-club-platform/backend/tests/test_seeds_players.py", line 27
E       from seeds.steps.05_players import seed as seed_players, _resolve_org, _resolve_team
E                          ^
E   SyntaxError: invalid decimal literal

=========================== short test summary info ============================
ERROR tests/test_cors.py
ERROR tests/test_seeds_players.py
!!!!!!!!!!!!!!!!!!! Interrupted: 2 errors during collection !!!!!!!!!!!!!!!!!!!!
======================== 92 warnings, 2 errors in 0.59s ========================
```

Esito: **ROTTO**. Nessun test reale eseguito; raccolta interrotta. Coverage reale: **NON VERIFICABILE: la suite non arriva alla fase di esecuzione**.

## Classificazione feature dichiarate

| Feature | Stato | Evidenza |
| --- | --- | --- |
| Auth web/backend | ⚠️ PARZIALE | Login e signup esistono (`backend/app/routers/auth.py:54`, `backend/app/routers/auth.py:93`), bcrypt è usato (`backend/app/security.py:17-28`), JWT access/refresh sono generati (`backend/app/security.py:31-50`). Non verificato runtime perché test falliscono. Manca rate limiting esplicito su login; il rate limiter globale è configurato in `backend/app/main.py:49-50`. |
| Mobile auth | ⚠️ PARZIALE | Login mobile chiama API vera (`mobile/src/lib/api.ts:122-132`) e token store usa SecureStore su native (`mobile/src/lib/token-store.ts:32-52`), ma usa localStorage su web (`mobile/src/lib/token-store.ts:16-29`, `mobile/src/lib/token-store.ts:44-47`). |
| Players CRUD | ⚠️ PARZIALE / rischio demo | Endpoint esistono (`backend/app/routers/players.py:42`, `backend/app/routers/players.py:71`, `backend/app/routers/players.py:100`), ma usano `get_demo_org_id` e non `current_user.organization_id` nel file (`backend/app/routers/players.py:33-49`, `backend/app/routers/players.py:80-82`). |
| Teams/Squadre | ✅ REALE, con test non verificato | Router scopa per organizzazione (`backend/app/routers/teams.py:49-55`, `backend/app/routers/teams.py:88-110`); mobile ha endpoint team (`backend/app/routers/mobile.py:847-915`) e schermate native (`mobile/app/teams/index.tsx:1`, `mobile/app/teams/[id].tsx:1`). Runtime non verificato per test/build rotti. |
| Sessions | ⚠️ PARZIALE | Endpoint esistono e filtrano tenant (`backend/app/routers/sessions.py:79`, `backend/app/routers/sessions.py:146`, `backend/app/routers/sessions.py:201-215`); frontend detail resta legacy Tailwind (`frontend/app/sessions/[id]/page.tsx:199-236`). |
| Wellness backend | ✅ REALE base | Mobile check-in salva `WellnessData` reale (`backend/app/routers/mobile.py:939-969`) e calcola readiness (`backend/app/routers/mobile.py:972-988`). |
| Wellness mobile | ⚠️ PARZIALE / mock fallback | UI chiede fatigue, mood, stress, sleep, pain, notes (`mobile/app/(tabs)/check-in.tsx:51-57`, `mobile/app/(tabs)/check-in.tsx:80-142`), ma backend schema accetta solo fatigue/mood/stress/sleep/notes (`backend/app/schemas/mobile.py:165-172`). Il client manda anche pain fields (`mobile/app/(tabs)/check-in.tsx:156-164`) ma Pydantic li ignora di default. Se API fallisce, ritorna successo mock (`mobile/src/lib/api.ts:207-234`). Domande reali minime backend: **4** campi obbligatori, non 3 (`backend/app/schemas/mobile.py:168-171`). |
| Questionari | ⚠️ PARZIALE | CRUD e public submit esistono (`backend/app/routers/questionnaires.py:49`, `backend/app/routers/questionnaires.py:259`, `backend/app/routers/questionnaires.py:295`), ma CRUD usa ancora demo organization (`backend/app/routers/questionnaires.py:32-33`, `backend/app/routers/questionnaires.py:60`, `backend/app/routers/questionnaires.py:93`). |
| Alerts | ⚠️ PARZIALE | Endpoint reali esistono (`backend/app/routers/alerts.py:125`, `backend/app/routers/alerts.py:189`, `backend/app/routers/alerts.py:262`) ma frontend principale usa mock statico (`frontend/app/alerts/page.tsx:20`, `frontend/app/alerts/page.tsx:61`). |
| Report | ⚠️ PARZIALE / PDF finto | Metadata e file vengono generati (`backend/app/routers/reports.py:253-322`, `backend/app/routers/reports.py:634-666`), ma PDF è HTML salvato con estensione `.pdf` e warning esplicito (`backend/app/routers/reports.py:656-661`). Il media type download dichiara PDF se formato PDF (`backend/app/routers/reports.py:181-187`), quindi può servire HTML come PDF. |
| Video analysis | ⚠️ PARZIALE | API video registra asset e legge tracking/heatmap/eventi da DB (`backend/app/routers/video_analysis.py:40-60`, `backend/app/routers/video_analysis.py:140-188`, `backend/app/routers/video_analysis.py:191-220`), ma non c'è upload/ffmpeg/CV pipeline in questo router; è metadata + query DB. |
| Video frame ML | ❌ MOCK | Il router si dichiara mock (`backend/app/routers/ml_predict.py:1-3`, `backend/app/routers/ml_predict.py:35-45`) e ritorna bounding boxes hardcoded con `model_version="mock-1.0.0"` (`backend/app/routers/ml_predict.py:87-119`). |
| Injury predictions wrapper | ❌ MOCK | Docstring dice stub (`backend/app/routers/predictions.py:41-45`), rischio è hash deterministico del player id (`backend/app/routers/predictions.py:70-75`), model version `stub-v0.1.0-team2` (`backend/app/routers/predictions.py:86-92`). |
| SHAP/explainability | ❌ MOCK | Feature importance è lista fissa (`backend/app/routers/predictions.py:102-106`, `backend/app/routers/predictions.py:118-127`); `progress_ml` dichiara mock SHAP nel modulo (`backend/app/routers/progress_ml.py:1-3`). |
| Prescriptions | ❌ MOCK | Router dichiara stub (`backend/app/routers/prescriptions.py:37-41`), prescrizioni generate da hash del player id (`backend/app/routers/prescriptions.py:61-65`). |
| ML predictor principale | ❌ MOCK/SINTETICO | `MLPredictor` addestra LightGBM su dati sintetici generati in memoria (`backend/app/services/ml_predictor.py:39-67`, `backend/app/services/ml_predictor.py:69-115`). Commento esplicito: in produzione dovrebbe caricare da MLflow (`backend/app/services/ml_predictor.py:40`, `backend/app/services/ml_predictor.py:47`). |
| Readiness ML pipeline | ❌ SINTETICO | Training genera dati sintetici (`backend/app/ml/pipelines/train_readiness.py:50-52`, `backend/app/ml/pipelines/train_readiness.py:95-113`) e solo poi logga su MLflow (`backend/app/ml/pipelines/train_readiness.py:134-142`). |
| MLflow service | ⚠️ PARZIALE | Wrapper esiste (`backend/app/services/mlflow_service.py:21-45`) ma molte pipeline principali usano synthetic data; esperimenti veri su dati club non verificati. |
| Worker RQ ML | 💀 ROTTO probabile | `backend/app/worker/tasks.py` usa `select(Player)` a `backend/app/worker/tasks.py:51-53` ma `select` non è importato nel top del file; import locale di `select` è dentro `train_models_for_team` (`backend/app/worker/tasks.py:106-109`), quindi `train_performance_model_for_player` può fallire a runtime. Usa RQ per funzioni `async def`, non verificato che worker le awaiti correttamente (`backend/app/worker/tasks.py:31`, `backend/app/worker/tasks.py:130-134`). |
| Sync worker | ⚠️ PARZIALE | Esiste queue in-process `asyncio.Queue` (`backend/app/workers/sync_worker.py:35-46`) con enqueue methods (`backend/app/workers/sync_worker.py:48-134`), ma non è prova di worker esterno persistente. |
| Data Hub CSV/PlayerMaker | ⚠️ PARZIALE | Endpoint upload esistono (`backend/app/routers/data_ingestion.py:34`, `backend/app/routers/data_ingestion.py:190`), ma usa demo org (`backend/app/routers/data_ingestion.py:22-23`, `backend/app/routers/data_ingestion.py:78-89`, `backend/app/routers/data_ingestion.py:229`). |
| WhatsApp | ❌ ASSENTE | Solo schermata mobile statica `mobile/src/screens/WhatsAppScreen.tsx:4-36`; nessun router/backend WhatsApp trovato nei sorgenti applicativi. |
| Wearable Zepp/Polar/Garmin | ❌ ASSENTE | Design/documentazione parla di “prossimamente” per sensori esterni (`frontend/components/data-hub/DataHubGuideModal.tsx:60-64`) e docs indicano integrazione wearables non completata (`docs/api/ADVANCED_TRACKING_IMPLEMENTATION.md:666-673`). |

## Mock da rendere reali

- `backend/app/routers/ml_predict.py:87-119`: sostituire bounding boxes hardcoded con inference modello reale, validazione dimensione file, storage temporaneo sicuro e metriche qualità.
- `backend/app/routers/predictions.py:70-75`: sostituire hash player id con modello addestrato su dati storici tenant-safe; salvare versione modello e feature set.
- `backend/app/routers/predictions.py:118-127`: calcolare SHAP/Permutation importance reale dal modello caricato, non lista fissa.
- `backend/app/routers/prescriptions.py:61-65`: generare prescrizioni da risk score reale + regole clinico/sportive versionate e approvazione staff.
- `backend/app/services/ml_predictor.py:69-115`: rimuovere training sintetico on-startup; caricare artifact versionati da MLflow/model registry o addestrare offline con dataset auditabile.
- `backend/app/ml/pipelines/train_readiness.py:50-113`: sostituire dataset sintetico con estrazione feature da DB e split temporale; loggare dataset hash, metriche e artifact su MLflow.
- `mobile/src/lib/api.ts:107-115`: disabilitare fallback mock in build production o renderlo visibilmente “demo”; oggi un errore server può diventare risposta apparentemente valida.

## Verdetto fase 2

La piattaforma ha molte superfici API reali e alcune feature CRUD funzionano a livello sorgente, ma la validazione automatica è rotta. Le feature ML/predittive/prescrittive sono in larga parte demo/sintetiche; report PDF è finto; mobile usa fallback mock. Non esiste evidenza eseguibile sufficiente per dichiarare la piattaforma pronta a clienti paganti.
