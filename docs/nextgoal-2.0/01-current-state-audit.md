# NextGoal 2.0 — Audit dello stato attuale

Data audit: 2026-08-08

## Sintesi esecutiva

La piattaforma ha già una buona base per ricevere dati proprietari: FastAPI,
PostgreSQL, Redis/RQ, MinIO, un contratto source-agnostic
`CanonicalSessionLoad`, mapping identità esterne e una tabella canonica
`training_load`. Non serve riscrivere il prodotto.

Il punto corretto di integrazione per NextGoal 2.0 è:

`raw tracker data -> processing versionato -> CanonicalSessionLoad -> training_load`

I campioni grezzi e le tracce posizionali richiedono invece un nuovo bounded
context `tracking`, perché `sensor_data` è troppo generico e non contiene
device identity, qualità GNSS, calibrazione, versioni algoritmo, chunk upload o
idempotenza.

Il rischio principale emerso è che nel repository convivono due pipeline
Playermaker non equivalenti. Quella source-agnostic funziona sul file reale;
quella Data Hub legacy non lo interpreta correttamente. Va consolidata prima di
aggiungere un nuovo ingresso hardware.

## Metodo e limiti dell'audit

- Repository ispezionato: `/DATA/progetti/football-club-platform`.
- Il tentativo SSH richiesto verso `Francesco@100.100.49.54:22` è andato in
  timeout. Il filesystem è però disponibile localmente sullo ZimaOS (`hostname:
  ZimaOS`) ed è stato auditato direttamente.
- La verifica Docker via socket non è consentita all'utente corrente; `sudo -n`
  richiede password. I servizi e le porte sotto sono quindi distinti tra
  configurazione dichiarata e sonde HTTP.
- Una prima sonda HTTP ha restituito `200` per frontend e backend sia in locale
  sia su `192.168.2.41`; una seconda sonda pochi minuti dopo non ha trovato le
  porte. Il runtime va considerato non verificato in modo stabile finché non si
  controllano container e health check sul device `192.168.2.41`.
- Worktree iniziale pulita salvo il file Excel Playermaker già presente e non
  modificato.

## 1. Stack e architettura attuale

### Componenti applicativi

| Area | Tecnologia | Evidenza attuale |
| --- | --- | --- |
| Backend | Python 3.11 target, FastAPI 0.115, SQLModel/SQLAlchemy async, Alembic | `backend/app/main.py`, `pyproject.toml` |
| Frontend | Next.js 14, React 18, TypeScript, Tailwind, Recharts | `frontend/package.json` |
| Mobile | Expo/React Native | `mobile/package.json`, route native players/teams/check-in |
| Database | PostgreSQL 16 | servizio `db` in Compose |
| Queue/cache | Redis 7 + RQ worker | code `default`, `video`, `ml`, `high`, `low` in dev |
| Raw/object storage | MinIO/S3 | già adatto a file grezzi e artefatti di tracking |
| ML | PyTorch, scikit-learn, LightGBM/XGBoost, MLflow | backend Docker è il runtime previsto per PyTorch |
| Osservabilità | Prometheus, Grafana, Tempo, OpenTelemetry | profilo opzionale in dev, servizi espliciti in prod |
| Deploy | Docker Compose dev/prod | `docker-compose.yml`, `docker-compose.prod.yml` |

### Servizi e porte dichiarate

| Servizio | Dev | Produzione |
| --- | ---: | ---: |
| Next.js | `3000` | dietro NGINX |
| FastAPI | `8000` | `8000`, NGINX su `80/443` |
| PostgreSQL | `5432` esposta | `127.0.0.1:5432` |
| Redis | `6379` esposta | `127.0.0.1:6379` |
| MinIO API/console | `9000/9001` | loopback |
| MLflow | `5000` | loopback |
| Grafana | `3003` | loopback |
| Prometheus | `9090` | loopback |
| OTLP | `4317/4318` | loopback |

Il Compose dev costruisce il frontend a ogni avvio e lancia il backend con
`--reload`; il Compose prod usa quattro worker Uvicorn e NGINX. Il nuovo tracking
deve essere sviluppato contro dev ma dimensionato per il percorso prod.

### Superficie API

L'app FastAPI registra 238 combinazioni metodo/route. I gruppi rilevanti sono:

- anagrafica e squadre: `/api/v1/players`, `/api/v1/teams`;
- sessioni e carico: `/api/v1/sessions`, `/api/v1/training`,
  `/api/v1/training-load`;
- import: `POST /api/v1/data-ingestion/csv`,
  `POST /api/v1/data-ingestion/playermaker`, job status;
- analytics: progress, readiness, wellness, alert, report e ML;
- video: upload, tracking, heatmap, eventi e clip;
- advanced tracking: snapshot, obiettivi, match stats, readiness e insight.

Non esiste un router operativo `/sensors`: in `main.py` è ancora commentato.
Il gruppo `/tracking` non è telemetria IoT; gestisce record applicativi di alto
livello.

## 2. Schema dati atleti, sessioni e metriche

### Atleti

`players` è il record canonico multi-tenant. Contiene:

- identità interna UUID, `external_id`/`external_ref`;
- nome, nascita, contatti, minore/tutore;
- ruolo, piede dominante, numero maglia;
- altezza, peso e composizione corporea;
- consenso, retention, idoneità medica;
- `organization_id` e `team_id`.

`player_source_keys` separa correttamente l'identità canonica dalle chiavi dei
fornitori tramite `(org_id, source, source_key)`.

### Sessioni

`training_sessions` descrive la sessione di squadra: data/ora, tipo, durata,
team, focus, intensità, video e alcuni aggregati GPS/HR. `player_session`
gestisce RPE e carico individuale legato a una sessione.

### Carico canonico individuale

`training_load` è oggi la tabella più adatta alla compatibilità cross-source:

- chiavi: `org_id`, `player_id`, `session_id`, `date`;
- carico interno: `duration_min`, `rpe`, `srpe_load`;
- carico esterno: `total_distance_m`, `work_rate_m_min`, `hid_m`,
  `sprint_distance_m`, `sprint_count`, `top_speed_ms`;
- accelerazioni: `intense_accel_count`, `high_accel_efforts`,
  `high_decel_efforts`;
- provenienza: `session_source`, `external_session_id`,
  `aggregated_from_phases`, `metrics_extra`;
- idempotenza: indice univoco parziale su
  `(player_id, date, external_session_id)`.

Le soglie source-specific sono già separate in `source_metric_definitions`.
Questo evita di trattare, per esempio, una HID Playermaker come perfettamente
equivalente a una HID calcolata da NextGoal.

### Sensori esistenti

`sensor_data` prevede GPS, IMU e HR in una singola tabella: timestamp, distanza,
velocità, sprint, accelerazioni, player load, zone HR e un JSON `raw_data`.
Attualmente:

- non ha endpoint di scrittura dedicato;
- non identifica device/firmware/calibrazione;
- non modella sequence number, chunk, clock drift o qualità GNSS;
- non versiona algoritmi e soglie;
- non è adatto a centinaia di milioni di campioni IMU.

Va mantenuto solo come compatibilità/summary legacy, non come raw store 2.0.

## 3. Import Playermaker oggi

### File reale verificato

- File: `imports/playermaker/Crema 1908 Playermaker Training summary file.xlsx`.
- Dimensione: 33,037,419 byte.
- Il foglio reale ha header alla riga 1 con 188 colonne dichiarate e righe dati
  con 175 valori popolati.
- Dry-run source-agnostic già presente: 31,056 righe lette, 7,271 record
  player-session selezionati, 23,648 sottofasi scartate, 58 righe invalide,
  intervallo 2025-10-01 -> 2026-06-24, 268 player potenzialmente creati.

Non è presente una schedulazione periodica Playermaker in APScheduler o Compose:
l'ingresso è manuale, via CLI o upload Data Hub. L'unico file osservato è quindi
una esportazione cumulativa, non un feed automatico con frequenza garantita.

### Pipeline A — source-agnostic, da preservare

`backend/app/importers/playermaker.py`:

1. trova dinamicamente l'header nelle prime 30 righe;
2. legge in streaming il foglio `Raw Data Dump`;
3. usa solo `Full Training`/`Full Match`, evitando doppio conteggio delle fasi;
4. aggrega i tempi di match come fallback;
5. produce `CanonicalSessionLoad`;
6. risolve il player tramite `player_source_keys` e fallback controllato per nome;
7. scrive idempotentemente in `training_load` con
   `session_source='playermaker'`.

Questa è la seam da riutilizzare per gli aggregati NextGoal.

### Pipeline B — Data Hub legacy, da consolidare

`POST /api/v1/data-ingestion/playermaker` salva il file in MinIO, crea un
`DataImportJob` e lo manda a RQ. Il worker usa
`playermaker_parser.py` + `playermaker_processor.py` e scrive in un secondo
sistema: `TrainingSession`, `Athlete`, `SessionParticipation` e metriche EAV
`WellnessReading`.

Il parser assume `_PM_HEADER_ROW = 8`. Sul file reale verificato restituisce
header vuoti e zero righe. La descrizione endpoint che parla di “175 colonne,
header a riga 7” non corrisponde all'export corrente.

### Pipeline C — script storico

`backend/scripts/import_playermaker.py` è una terza implementazione con indici
colonna fissi. Scrive sessioni, attendance e `TrainingMetric`. Non deve diventare
la base del tracking proprietario.

### Metriche Playermaker che contano per la parità

La pipeline legacy mappa 93 metriche, non solo GPS:

- fisiche: distanza, velocità, fasce di velocità, sprint, accelerazioni e
  decelerazioni;
- tecniche: tocchi, ricezioni, rilasci, possesso, passaggi, piede sinistro/destro,
  velocità di rilascio;
- biomeccaniche: tempi di contatto/volo, cadenza, passi, lunghezza falcata e
  simmetrie sinistra/destra.

Un pod GNSS/IMU dorsale sostituisce il primo gruppo, ma non può fornire in modo
affidabile gli ultimi due. Per “sostituzione completa” servono nodi ai piedi o
computer vision, oppure una decisione prodotto esplicita di ritirare quei KPI.

## 4. Punto esatto da sostituire

Il nuovo flusso deve terminare nello stesso contratto canonico, senza emulare il
formato Excel:

```text
NextGoal Core Pod / Foot Nodes
  -> tracking ingest (nuovo)
  -> raw immutable chunks in MinIO (nuovo)
  -> quality + metric processor versionato (nuovo)
  -> CanonicalSessionLoad (esistente, da estendere con adapter)
  -> training_load session_source='nextgoal_tracker' (esistente)
  -> feature store / readiness / report (esistenti)
```

Il vecchio import Playermaker resta attivo durante il parallel run, poi viene
portato in sola lettura e infine rimosso quando i gate della roadmap sono
superati.

## 5. Moduli esistenti e mancanti

| Capability | Stato | Azione 2.0 |
| --- | --- | --- |
| Player/team/session/tenant | Esistente | riuso |
| Canonical external load | Esistente | estendere senza romperlo |
| Source identity e metric semantics | Esistente | aggiungere source NextGoal e versioni |
| Upload file + MinIO + RQ | Esistente | riuso per chunk/raw processing |
| Dashboard load/readiness/report | Esistente | collegare nuove metriche |
| Video heatmap/tracking | Esistente ma separato | riuso UI/concetti, non tabelle raw |
| Device registry/provisioning | Mancante | nuovo modulo |
| Device-player assignment per sessione | Mancante | nuovo modulo |
| Session start/stop e manifest | Mancante | nuovo modulo |
| Chunked, resumable, idempotent upload | Mancante | nuovo modulo |
| Clock sync e sequence integrity | Mancante | nuovo modulo |
| Raw GNSS/IMU/HR schema | Mancante | nuovo contratto binario versionato |
| Quality control GNSS/IMU | Mancante | nuova pipeline |
| Metric engine riproducibile | Mancante | nuova libreria + algorithm version |
| Fleet/battery/firmware dashboard | Mancante | nuovo backend/UI |
| OTA firmata e rollback firmware | Mancante | fase produzione |
| Real-time field gateway | Mancante | opzionale dopo MVP |
| Parità tecnica/biomeccanica Playermaker | Mancante | Foot Nodes o video ML |

## Conclusione audit

La scelta a minor rischio è aggiungere un bounded context `tracking` e usare
`training_load` come anti-corruption layer verso il prodotto esistente. Non va
esteso il parser Excel per ricevere i tracker e non va riversato raw IMU nel JSON
di `sensor_data`.
