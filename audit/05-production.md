# Fase 5 - Production readiness

Data audit: 2026-07-05.

Verdetto: la piattaforma ha molti componenti "production-like" nel repository, ma non e production-ready per clienti paganti con dati wellness/sanitari. Le ragioni bloccanti sono: auth bypass abilitabile/abilitato di default in compose, secrets/default deboli, build/test non verificati, frontend/mobile non compilati localmente, multi-tenant non uniforme, GDPR incompleto e deployment prod ancora esposto come ambiente dev allargato.

## 1. Configurazione

Evidenze positive:

- Esistono template env: `.env.example:1`, `backend/.env.example:1`, `mobile/.env.example:1`.
- La configurazione backend usa `BaseSettings` e `.env`: `backend/app/config.py:14`-`backend/app/config.py:22`.
- `JWT_SECRET` e richiesto con lunghezza minima 32 in `backend/app/config.py:31`.
- Sono documentate molte env operative: DB in `.env.example:52`-`.env.example:62`, Redis in `.env.example:64`-`.env.example:69`, storage in `.env.example:72`-`.env.example:84`, GDPR in `.env.example:153`-`.env.example:160`, security in `.env.example:162`-`.env.example:170`, observability in `.env.example:173`-`.env.example:180`.

Finding bloccanti:

- CRITICAL - `docker-compose.yml` imposta `SKIP_AUTH: ${SKIP_AUTH:-true}` in `docker-compose.yml:146`-`docker-compose.yml:149`; `docker-compose.prod.yml` imposta `SKIP_AUTH: ${SKIP_AUTH:-true}` in `docker-compose.prod.yml:197`-`docker-compose.prod.yml:201`.
- CRITICAL - frontend prod forza auth bypass: `docker-compose.prod.yml:268`-`docker-compose.prod.yml:276` imposta `NEXT_PUBLIC_SKIP_AUTH: "true"` sia build arg sia env runtime.
- HIGH - default deboli nel compose prod: Postgres usa `${POSTGRES_PASSWORD:-changeme}` in `docker-compose.prod.yml:22`-`docker-compose.prod.yml:25`; MinIO usa `${S3_ACCESS_KEY:-minioadmin}` e `${S3_SECRET_KEY:-minioadmin123}` in `docker-compose.prod.yml:64`-`docker-compose.prod.yml:67`; Grafana usa `${GRAFANA_PASSWORD:-admin}` in `docker-compose.prod.yml:158`-`docker-compose.prod.yml:160`.
- HIGH - `.env.example` contiene default non accettabili per prod: `POSTGRES_PASSWORD=changeme` in `.env.example:58`, `S3_ACCESS_KEY=minioadmin` e `S3_SECRET_KEY=minioadmin123` in `.env.example:81`-`.env.example:82`, `GRAFANA_PASSWORD=admin` in `.env.example:221`-`.env.example:223`.
- MEDIUM - mobile env example punta a IP LAN specifico: `mobile/.env.example:1` usa `EXPO_PUBLIC_API_URL=http://192.168.2.161:8000`.

NON VERIFICABILE: non ho verificato un secrets manager reale. Nessun file locale dimostra uso di Vault, AWS Secrets Manager, Doppler, SOPS o sealed secrets.

## 2. Logging

Evidenze:

- Backend usa logging standard in molti servizi, es. `backend/app/observability.py:6`-`backend/app/observability.py:10`.
- Config espone `LOG_LEVEL` in `backend/app/config.py:177` e `.env.example:47`-`.env.example:49`.
- Handler globale logga eccezioni con `exc_info=True` in `backend/app/main.py:397`-`backend/app/main.py:404`.

Debiti:

- Non vedo logging JSON/strutturato configurato centralmente. `backend/app/observability.py:6`-`backend/app/observability.py:10` crea logger standard ma non configura formatter JSON, request id o redazione PII.
- Log rotation applicativa non verificata. Docker raccoglie stdout/stderr, ma nel repo non e presente una policy di log driver/retention nei compose rilevati; `docker-compose.prod.yml:15`-`docker-compose.prod.yml:349` non mostra `logging:` per i servizi.
- Debug print in path runtime gia documentati in `audit/04-quality.md`: `backend/app/routers/players.py:64`, `backend/app/routers/players.py:164`.

## 3. Observability

Evidenze positive:

- FastAPI chiama setup OpenTelemetry/Sentry se abilitati: `backend/app/main.py:85`-`backend/app/main.py:93`.
- OpenTelemetry e implementato come opzionale: import in `backend/app/observability.py:12`-`backend/app/observability.py:29`, setup in `backend/app/observability.py:32`-`backend/app/observability.py:97`.
- Sentry e previsto: `backend/app/observability.py:100`-`backend/app/observability.py:123`.
- Health endpoint esiste: `/healthz` in `backend/app/main.py:156`-`backend/app/main.py:159`.
- Readiness endpoint controlla DB, Redis e migrations: `backend/app/main.py:162`-`backend/app/main.py:237`.
- Metrics Prometheus endpoint esiste: `backend/app/main.py:240`-`backend/app/main.py:245`.
- Prometheus scrape backend `/metrics`: `infra/prometheus.yml:5`-`infra/prometheus.yml:11`.
- Compose prod include OTEL, Prometheus, Grafana, Tempo: `docker-compose.prod.yml:120`-`docker-compose.prod.yml:184`.

Debiti:

- HIGH - `SENTRY_DSN` e vuoto per default: `backend/app/config.py:174` e `.env.example:178`. Quindi error tracking e disabilitato se non configurato.
- MEDIUM - OTEL exporter usa `insecure=True`: traces in `backend/app/observability.py:55`-`backend/app/observability.py:60`, metrics in `backend/app/observability.py:63`-`backend/app/observability.py:70`.
- MEDIUM - `/metrics` e raggiungibile via nginx pubblico: `infra/nginx/default.conf:70`-`infra/nginx/default.conf:78` proxya `/(healthz|readyz|metrics)`.
- MEDIUM - docs OpenAPI pubbliche via nginx: `infra/nginx/default.conf:80`-`infra/nginx/default.conf:88` proxya `/docs`, `/redoc`, `/openapi.json`.

NON VERIFICABILE: non ho avviato Prometheus/Grafana/Tempo; quindi non posso confermare dashboard funzionanti o alert firing reali.

## 4. Migrations database

Evidenze positive:

- Alembic backend configurato in `backend/alembic/env.py:1`-`backend/alembic/env.py:113`.
- `backend/alembic/env.py:20`-`backend/alembic/env.py:22` importa i modelli per popolare metadata.
- `backend/alembic/env.py:64`-`backend/alembic/env.py:80` configura migration con `compare_type=True`.
- Presenti 12 migration in `backend/alembic/versions/*` e 1 migration separata in `alembic/versions/001_enable_rls_multi_tenant.py`.
- CI tenta `alembic upgrade head`: `.github/workflows/ci.yml:144`-`.github/workflows/ci.yml:150`.
- CI tenta `python scripts/check_schema.py`: `.github/workflows/ci.yml:151`-`.github/workflows/ci.yml:156`.
- CI tenta `alembic check` ma con `continue-on-error`: `.github/workflows/ci.yml:290`-`.github/workflows/ci.yml:294`.

Finding:

- HIGH - doppia struttura Alembic: `backend/alembic/versions/...` e `alembic/versions/001_enable_rls_multi_tenant.py`. Non ho evidenza che la migration RLS root sia inclusa dalla configurazione backend; `backend/alembic/env.py:24`-`backend/alembic/env.py:38` lavora sul config backend.
- HIGH - test/migration runtime non verificati localmente: `pytest` e fallito in fase 2 per errori di import/sintassi/permessi, quindi la riproducibilita su DB vuoto resta NON VERIFICABILE.
- MEDIUM - migration check CI non blocca: `.github/workflows/ci.yml:290`-`.github/workflows/ci.yml:301` usa `continue-on-error: true` per check e dry-run SQL.

## 5. Backup e restore

Evidenze positive:

- Script backup locale presente: `scripts/backup_db.sh:1`-`scripts/backup_db.sh:30`.
- Script restore locale presente: `scripts/restore_db.sh:1`-`scripts/restore_db.sh:35`.
- Container backup prod dichiarato: `docker-compose.prod.yml:303`-`docker-compose.prod.yml:335`.
- Dockerfile backup esiste: `docker/backup/Dockerfile:1`-`docker/backup/Dockerfile:26`.
- Cron backup giornaliero alle 03:00 nel Dockerfile: `docker/backup/Dockerfile:19`-`docker/backup/Dockerfile:20`.
- Backup container supporta S3/MinIO opzionale via env: `docker-compose.prod.yml:319`-`docker-compose.prod.yml:323`.

Finding:

- HIGH - backup copre Postgres ma non MinIO media/artifact. `docker-compose.prod.yml:303`-`docker-compose.prod.yml:335` riguarda DB; non ho trovato uno script equivalente per `minio_data` o bucket `football-media`.
- HIGH - restore test non verificato. `scripts/restore_db.sh:20`-`scripts/restore_db.sh:35` esiste, ma non ho eseguito restore su DB vuoto.
- MEDIUM - script `scripts/backup_db.sh:28`-`scripts/backup_db.sh:30` conserva solo 7 giorni in locale; il compose prod ha `RETENTION_DAYS` 30 in `docker-compose.prod.yml:317`-`docker-compose.prod.yml:318`, ma la policy non e legata a requisiti GDPR/contrattuali.

## 6. CI/CD

Evidenze:

- Workflow CI esiste: `.github/workflows/ci.yml:1`-`.github/workflows/ci.yml:13`.
- Lint backend: `.github/workflows/ci.yml:17`-`.github/workflows/ci.yml:45`.
- Test con Postgres/Redis: `.github/workflows/ci.yml:50`-`.github/workflows/ci.yml:100`.
- Schema validation: `.github/workflows/ci.yml:111`-`.github/workflows/ci.yml:157`.
- Trivy fs scan backend: `.github/workflows/ci.yml:161`-`.github/workflows/ci.yml:179`.
- Build/push immagini su main/develop: `.github/workflows/ci.yml:184`-`.github/workflows/ci.yml:233`.
- SBOM/cosign previsti: `.github/workflows/ci.yml:238`-`.github/workflows/ci.yml:268`.
- Weekly security scan esiste: `.github/workflows/security-scan.yml:1`-`.github/workflows/security-scan.yml:45`.

Finding:

- HIGH - CI non copre frontend build/test/lint. Nel workflow letto, i job installano e testano backend; non vedo `cd frontend && npm ci && npm run build`.
- HIGH - CI non copre mobile TypeScript. Non vedo `cd mobile && npx tsc --noEmit`; localmente mobile fallisce TypeScript in fase 2.
- HIGH - Security scan weekly non blocca: Snyk `continue-on-error: true` in `.github/workflows/security-scan.yml:15`-`.github/workflows/security-scan.yml:21`; Grype `fail-build: false` in `.github/workflows/security-scan.yml:32`-`.github/workflows/security-scan.yml:37`; Trivy `exit-code: '0'` in `.github/workflows/security-scan.yml:39`-`.github/workflows/security-scan.yml:45`.
- HIGH - mypy non blocca: `.github/workflows/ci.yml:43`-`.github/workflows/ci.yml:45` usa `continue-on-error: true`.
- MEDIUM - SBOM/cosign non bloccano firma: `.github/workflows/ci.yml:263`-`.github/workflows/ci.yml:268` ha `continue-on-error: true`.

## 7. Deploy oggi

Percorso tecnico dichiarato:

- `docker-compose.prod.yml` avvia DB, Redis, MinIO, MLflow, OTEL, Prometheus, Grafana, Tempo, backend, worker, frontend, nginx e backup: servizi definiti da `docker-compose.prod.yml:15` a `docker-compose.prod.yml:349`.
- Backend prod usa `uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4`: `docker-compose.prod.yml:225`.
- Nginx espone porte 80/443: `docker-compose.prod.yml:284`-`docker-compose.prod.yml:289`.

Blocchi per produzione vera:

- CRITICAL - TLS non configurato: nginx ascolta HTTP in `infra/nginx/default.conf:17`-`infra/nginx/default.conf:19`; blocco HTTPS e solo commentato in `infra/nginx/default.conf:126`-`infra/nginx/default.conf:148`.
- CRITICAL - auth bypass in prod compose: `docker-compose.prod.yml:197`-`docker-compose.prod.yml:201` e `docker-compose.prod.yml:268`-`docker-compose.prod.yml:276`.
- CRITICAL - DB/Redis/MinIO/MLflow/Prometheus/Grafana/Tempo esposti direttamente: DB `docker-compose.prod.yml:26`-`docker-compose.prod.yml:27`, Redis `docker-compose.prod.yml:43`-`docker-compose.prod.yml:44`, MinIO `docker-compose.prod.yml:61`-`docker-compose.prod.yml:63`, MLflow `docker-compose.prod.yml:100`-`docker-compose.prod.yml:101`, OTEL `docker-compose.prod.yml:130`-`docker-compose.prod.yml:134`, Prometheus `docker-compose.prod.yml:145`-`docker-compose.prod.yml:146`, Grafana `docker-compose.prod.yml:156`-`docker-compose.prod.yml:160`, Tempo `docker-compose.prod.yml:181`-`docker-compose.prod.yml:184`.
- HIGH - bind mount codice in prod: backend monta `./backend:/app` in `docker-compose.prod.yml:215`-`docker-compose.prod.yml:217`, worker monta `./backend:/app` in `docker-compose.prod.yml:252`-`docker-compose.prod.yml:253`.
- HIGH - frontend API default `http://localhost/api/v1`: `docker-compose.prod.yml:268`-`docker-compose.prod.yml:276`; per browser clienti questa URL dipende dal dominio/proxy e va fissata per ambiente.
- HIGH - CORS dinamico nginx riflette origin: `infra/nginx/default.conf:52`-`infra/nginx/default.conf:63`.

NON VERIFICABILE: dominio, DNS, certificati, registry access, secret store e runbook non sono dimostrati da file locali eseguiti.

## 8. Scalabilita: 50 club attivi

Rischi tecnici con 50 club:

- DB pool backend default 20 + overflow 10: `backend/app/config.py:67`-`backend/app/config.py:70`. Con 4 worker uvicorn in prod `docker-compose.prod.yml:225`, ogni processo puo creare pool propri; rischio saturazione Postgres se carico concorrente cresce.
- Redis max connections 50: `backend/app/config.py:72`-`backend/app/config.py:75`; 50 club con dashboard, worker e cache possono esaurire connessioni.
- Upload video fino a 500 MB: `backend/app/config.py:89`-`backend/app/config.py:92`; nginx permette 500M in `infra/nginx/default.conf:27`-`infra/nginx/default.conf:28`. Con piu club, storage e transcode diventano il collo di bottiglia.
- Worker singolo dichiarato: `docker-compose.prod.yml:236`-`docker-compose.prod.yml:259`. Code `default video ml` condivise in `docker-compose.prod.yml:258`; senza autoscaling o code per tenant, video/ML possono bloccare job rapidi.
- MinIO e Postgres sono single-instance nel compose prod: `docker-compose.prod.yml:19`-`docker-compose.prod.yml:35`, `docker-compose.prod.yml:58`-`docker-compose.prod.yml:75`. Non c'e replica/HA.
- Readiness interroga tabella `organizations`: `backend/app/main.py:168`-`backend/app/main.py:176`; utile, ma non basta come SLO o load protection.

## 9. Roadmap production readiness tecnica

P0 blockers:

- Disabilitare hard fail auth bypass in prod: `SKIP_AUTH` e `NEXT_PUBLIC_SKIP_AUTH` devono essere false/non ammessi in `docker-compose.prod.yml:197`-`docker-compose.prod.yml:201` e `docker-compose.prod.yml:268`-`docker-compose.prod.yml:276`.
- Rimuovere esposizione diretta di DB/Redis/MinIO/MLflow/observability: righe porte in `docker-compose.prod.yml:26`, `docker-compose.prod.yml:43`, `docker-compose.prod.yml:61`, `docker-compose.prod.yml:100`, `docker-compose.prod.yml:130`, `docker-compose.prod.yml:145`, `docker-compose.prod.yml:156`, `docker-compose.prod.yml:181`.
- Configurare TLS reale e redirect HTTPS: oggi HTTPS e commentato in `infra/nginx/default.conf:126`-`infra/nginx/default.conf:148`.
- Sistemare build/test locali e CI per frontend/mobile: fase 2 mostra `next: command not found` e mobile TypeScript rotto; CI non li copre.
- Completare GDPR export/delete/consensi e audit log come dettagliato in `audit/03-security.md` e `audit/04-quality.md`.

P1:

- Rendere migration check bloccante rimuovendo `continue-on-error` in `.github/workflows/ci.yml:290`-`.github/workflows/ci.yml:301`.
- Aggiungere frontend/mobile CI.
- Abilitare Sentry con DSN per ambiente e policy PII: `backend/app/observability.py:100`-`backend/app/observability.py:123`.
- Implementare backup MinIO e restore drill documentato.
- Separare compose dev/staging/prod senza bind mount codice: `docker-compose.prod.yml:215`-`docker-compose.prod.yml:217`, `docker-compose.prod.yml:252`-`docker-compose.prod.yml:253`.

P2:

- HA gestita per Postgres/Redis/S3-compatible storage o migrazione a servizi managed.
- Code worker separate e scalabili per video/ML/data import.
- Rate limits per tenant e quote enforcement oltre ai default in `backend/app/config.py:198`-`backend/app/config.py:201`.
- Alerting SLO reale su error rate, latency, queue depth, backup age e storage utilization.
