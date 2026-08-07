# 03 - Security Audit

Contesto rischio: piattaforma per club italiani con dati wellness/sanitari e potenziali minorenni. Questo porta GDPR pieno e dati categoria particolare ex art. 9 quando wellness/infortuni/readiness sono associati ad atleta identificabile.

## Executive security verdict

**BLOCKER**: non portare clienti paganti in produzione. Ci sono segreti reali committati, auth bypass attivato in `.env` root, credenziali di default in compose/prod, dipendenze con critical/high, tenant isolation incoerente su router importanti, report/upload/storage non sufficientemente hardenizzati e GDPR solo abbozzato.

## Secrets scan

Comando eseguito:

```text
grep -R -nI --exclude-dir=node_modules --exclude-dir=.venv --exclude-dir=.next --exclude-dir=htmlcov --exclude-dir=__pycache__ --exclude-dir=.pytest_cache --exclude-dir=.expo --exclude='poetry.lock' --exclude='package-lock.json' --exclude='*.md' --exclude-dir=audit -E "(JWT_SECRET=|POSTGRES_PASSWORD=|S3_ACCESS_KEY=|S3_SECRET_KEY=|GRAFANA_PASSWORD=|DATABASE_URL=|NEXT_PUBLIC_SKIP_AUTH=|SKIP_AUTH=|minioadmin|changeme|supersecret|password\s*=|secret\s*=|api_key\s*=|token-[0-9a-f-]{36})" .
```

Occorrenze critiche:

- `CRITICAL` `.env:4`: `SKIP_AUTH=true`. Scenario: deploy dalla root `.env` crea admin demo senza token reale.
- `CRITICAL` `.env:22`: `JWT_SECRET=supersecretkey123football2026fcXX`. Scenario: chi legge repo firma JWT validi.
- `HIGH` `.env:9`, `backend/.env:9`: password Postgres `changeme`.
- `HIGH` `.env:17-18`, `backend/.env:17-18`: credenziali MinIO/S3 `minioadmin` / `minioadmin123`.
- `HIGH` `.env:35`, `backend/.env:35`: `GRAFANA_PASSWORD=admin`.
- `HIGH` `backend/.env:37`: `DATABASE_URL=postgresql+psycopg://app:changeme@localhost:5432/football_club_platform`.
- `HIGH` `backend/.env.save:4-28`: backup env con auth bypass e stessi secret.
- `HIGH` `db_migration/football_club_platform.sql:2681-2744`: dump contiene token questionari in chiaro tipo `token-fa171135-...`.
- `MEDIUM` script seed con password demo hardcoded: `scripts/seed.py:63`, `scripts/seed.py:75`, `scripts/seed.py:128`, `backend/seed_final.py:40`.

Git history:

- Comando eseguito: `git -C /DATA/progetti/football-club-platform log -p --all -- .env backend/.env .env.example backend/.env.example`.
- History contiene default deboli e secret placeholders: `backend/.env.example` introdotto con `JWT_SECRET=your-secret-key-change-in-production`, `S3_ACCESS_KEY=minioadmin`, `S3_SECRET_KEY=minioadmin123` nel commit `b26ca139...`.
- History root `.env.example` contiene `S3_SECRET_KEY=minioadmin123`, `DATABASE_URL=...:changeme@...`, `GRAFANA_PASSWORD=admin` nel commit `fe91e74...`.
- NON VERIFICABILE: non ho trovato in history token cloud reali tipo `sk-` o `AKIA`, ma l’output completo è ampio; serve secret scanner dedicato tipo gitleaks/trufflehog in CI.

## Auth e sessioni

### Finding A1 - Auth bypass configurabile e attivo in root `.env`

Severity: `CRITICAL`

Evidenza:

- `.env:4` imposta `SKIP_AUTH=true`.
- `.env:27` imposta `NEXT_PUBLIC_SKIP_AUTH=true`.
- `backend/app/dependencies.py:71-90` quando `SKIP_AUTH` è true ritorna un utente admin demo (`UserRole.ADMIN`) e setta tenant demo.
- `backend/app/config.py:40` espone `SKIP_AUTH` come setting.

Exploit scenario: un deploy che carica `.env` root accetta richieste protette come admin demo senza bearer token, su tenant hardcoded. Con dati sanitari/minori è un blocco assoluto.

### Finding A2 - JWT secret statico e committato

Severity: `CRITICAL`

Evidenza:

- `.env:22`, `backend/.env:22`, `backend/.env.save:23` contengono lo stesso `JWT_SECRET`.
- JWT HS256 usa direttamente `settings.JWT_SECRET` in `backend/app/security.py:31-50` e decode in `backend/app/security.py:53-66`.

Exploit scenario: chiunque abbia accesso repo/log backup firma token con `org_id` e `role` arbitrari.

### Finding A3 - Refresh token stateless senza revoca/rotazione

Severity: `HIGH`

Evidenza:

- Refresh token è solo JWT con expiry a giorni (`backend/app/security.py:44-50`).
- `/auth/refresh` accetta refresh token valido e rilascia nuovi token senza lookup di token id/revoca (`backend/app/routers/auth.py:122-138`).

Exploit scenario: refresh token rubato resta valido fino a scadenza anche dopo logout o sospetto compromesso.

### Finding A4 - Token web in localStorage

Severity: `HIGH`

Evidenza:

- Frontend web legge e scrive token in `localStorage`: `frontend/lib/http.ts:26-28`, `frontend/lib/http.ts:52-64`.
- Mobile web fallback usa localStorage per sessione intera: `mobile/src/lib/token-store.ts:16-29`, `mobile/src/lib/token-store.ts:44-47`.

Exploit scenario: XSS su frontend esfiltra access e refresh token.

### Finding A5 - Password policy assente

Severity: `HIGH`

Evidenza:

- Signup schema accetta `password: str` senza min length/complexity (`backend/app/routers/auth.py:23-29`).
- Hashing bcrypt presente (`backend/app/security.py:17-28`) ma nessuna policy visibile.

Exploit scenario: utenti possono creare password banali; rate limit globale non sostituisce policy o lockout.

## OWASP / multi-tenant / IDOR

### Finding T1 - Router `players.py` usa demo org invece del tenant utente

Severity: `CRITICAL`

Evidenza:

- `get_demo_org_id` in `backend/app/routers/players.py:33`.
- Create/list/get/update/delete e sottorisorse richiamano demo org: `backend/app/routers/players.py:49`, `backend/app/routers/players.py:82`, `backend/app/routers/players.py:107`, `backend/app/routers/players.py:133`, `backend/app/routers/players.py:178`, `backend/app/routers/players.py:207`, `backend/app/routers/players.py:245`, `backend/app/routers/players.py:305`, `backend/app/routers/players.py:374`, `backend/app/routers/players.py:438`, `backend/app/routers/players.py:493`, `backend/app/routers/players.py:605`, `backend/app/routers/players.py:675`.

Exploit scenario: tutti i tenant autenticati possono operare sul dataset demo comune o non vedere il proprio tenant; se RLS non intercetta ogni query, IDOR/cross-tenant è concreto.

### Finding T2 - Router predictions/prescriptions verifica player per id senza organization scope

Severity: `HIGH`

Evidenza:

- `backend/app/routers/predictions.py:60` e `backend/app/routers/predictions.py:112` fanno `select(Player).where(Player.id == player_id)`.
- `backend/app/routers/prescriptions.py:55` fa `select(Player).where(Player.id == player_id)`.

Exploit scenario: coach tenant A prova UUID player tenant B e ottiene risk/prescription mock/metadata invece di 404 tenant-safe.

### Finding T3 - Reports accetta `organization_id` dal client

Severity: `HIGH`

Evidenza:

- Request schema richiede `organization_id` client-side: `backend/app/schemas/report.py:72`, `backend/app/schemas/report.py:87`, `backend/app/schemas/report.py:102`.
- Report generation salva `organization_id=request.organization_id`: `backend/app/routers/reports.py:309-312`, `backend/app/routers/reports.py:392-395`, `backend/app/routers/reports.py:462-465`.
- Report lookup/download/delete usa solo report id, senza tenant filter: `backend/app/routers/reports.py:128`, `backend/app/routers/reports.py:163`, `backend/app/routers/reports.py:214`.

Exploit scenario: utente crea o scarica report di altro tenant conoscendo UUID report, oppure assegna report a organization arbitraria.

### Finding T4 - RLS context set via f-string SQL

Severity: `MEDIUM`

Evidenza:

- `backend/app/database.py:97`, `backend/app/database.py:99`, `backend/app/database.py:103` interpolano valori in `text(f"SET ... '{value}'")`.

Nota: oggi `tenant_id/user_id` arrivano da UUID parsing nella dependency (`backend/app/dependencies.py:101-103`), quindi rischio injection diretto è mitigato, ma questa funzione è helper pubblico e andrebbe parametrizzata come già fatto in `backend/app/core/rls_middleware.py:162-177`.

## Input validation, upload, file storage

### Finding U1 - Upload CSV/PlayerMaker senza evidenza di size enforcement in endpoint

Severity: `HIGH`

Evidenza:

- Upload CSV usa `UploadFile = File(...)` in `backend/app/routers/data_ingestion.py:34-36`.
- PlayerMaker upload usa `UploadFile = File(...)` in `backend/app/routers/data_ingestion.py:190-204`.
- `UPLOAD_MAX_SIZE_MB` è configurato (`backend/app/config.py:89-92`), ma NON VERIFICABILE che venga applicato in questi endpoint: non ho trovato controllo dimensione nei riferimenti endpoint.

Exploit scenario: upload grande esaurisce RAM/disco o blocca worker.

### Finding U2 - Local storage path traversal possibile se `key` non normalizzata

Severity: `HIGH`

Evidenza:

- `StorageService.upload_file` in local mode scrive `dest_path = self.local_path / key` senza normalizzare o verificare che resti sotto root (`backend/app/services/storage.py:87-94`).
- `download_file` legge `self.local_path / key` senza check (`backend/app/services/storage.py:96-108`).

Exploit scenario: se un endpoint passa key controllabile (`../../...`), può scrivere/leggere fuori da storage root.

### Finding U3 - Report download usa path da DB senza tenant e senza storage root check

Severity: `HIGH`

Evidenza:

- `Path(report.storage_path)` e `FileResponse(path=file_path)` in `backend/app/routers/reports.py:172-188`.
- Nessun check tenant sul report id (`backend/app/routers/reports.py:163`).

Exploit scenario: record DB manipolato o creato con path locale sensibile permette download arbitrary file.

## CORS e security headers

### Finding C1 - CORS non wildcard, ma include LAN/Tailscale e credentials

Severity: `MEDIUM`

Evidenza:

- Origins default: `backend/app/config.py:42`.
- `allow_credentials=True`, methods/headers wildcard: `backend/app/main.py:99-107`.
- `.env:30` e `backend/.env:30` includono localhost, Tailscale e LAN.

Exploit scenario: se un origin in LAN/Tailscale viene compromesso, può inviare richieste credentialed. Non è `*`, ma produzione deve restringere a domini HTTPS reali.

### Finding C2 - CSP permette inline script/style

Severity: `MEDIUM`

Evidenza:

- CSP in produzione contiene `script-src 'self' 'unsafe-inline'` e `style-src 'self' 'unsafe-inline'`: `backend/app/main.py:123-132`.

Exploit scenario: una injection HTML/JS ha meno barriere; combinato con localStorage token è grave.

## Porte esposte

Severity: `HIGH`

Evidenza:

- `docker-compose.yml` espone Postgres `5432:5432`, Redis `6379:6379`, MinIO `9000:9000`, console `9001:9001`, MLflow `5000:5000`, backend `8000:8000`, frontend `3000:3000`, OTEL/Prometheus/Tempo/Grafana (`audit/01-inventario.md` sezione Docker generata da `docker-compose.yml:1`).
- `docker-compose.prod.yml` espone anche `5432:5432`, `6379:6379`, `9000:9000`, `9001:9001`, `5000:5000`, `9090:9090`, `3003:3000`, `3200:3200`, `8000:8000`, `80:80`, `443:443` (`audit/01-inventario.md` sezione Docker, `docker-compose.prod.yml:1`).

Exploit scenario: DB/cache/object storage/MLflow/Grafana raggiungibili da host esterno con password deboli o default.

## Dependency vulnerability audit

### Frontend `npm audit --audit-level=low`

Esito: `15 vulnerabilities (5 moderate, 9 high, 1 critical)`.

Critical/high principali:

- `next` critical, molte CVE/advisory, fix suggerito a `next@14.2.35`, attuale `next: 14.0.4` in `frontend/package.json:14`.
- `axios` high, molte advisory SSRF/prototype pollution/DoS, dipendenza in `frontend/package.json:23`.
- `lodash`, `glob`, `minimatch`, `picomatch`, `form-data`, `flatted` high.

### Mobile `npm audit --audit-level=low`

Esito: `19 vulnerabilities (1 low, 15 moderate, 2 high, 1 critical)`.

Critical/high principali:

- `shell-quote` critical.
- `undici` high.
- `ws` high.
- Fix completo richiede breaking change Expo (`expo@57.0.2`), mentre `mobile/package.json:11-17` usa Expo 54 stack.

### Python `pip-audit`

NON VERIFICABILE:

- `pip-audit -r backend/requirements.txt` -> `/bin/bash: pip-audit: command not found`.
- `python3 -m pip_audit -r backend/requirements.txt` -> `/usr/bin/python3: No module named pip_audit`.

Serve installare il tool in CI o usare `safety`/scanner equivalente.

## GDPR readiness

### Finding G1 - GDPR service incompleto per dati wellness/sanitari

Severity: `CRITICAL`

Evidenza:

- Export include solo user e parte player (`backend/app/services/gdpr.py:37-73`).
- TODO esplicito per dati correlati, inclusi wellness/infortuni: `backend/app/services/gdpr.py:75`.
- Anonymize pseudonimizza user/player base ma non wellness, sessions, injuries, reports, audit logs (`backend/app/services/gdpr.py:80-110`).

Exploit/compliance scenario: richiesta di accesso/cancellazione GDPR produce export incompleto; per minori e wellness è non accettabile.

### Finding G2 - Consent model non verificato end-to-end

Severity: `HIGH`

Evidenza:

- Config dichiara `CONSENT_REQUIRED=True` e minor threshold 18 (`backend/app/config.py:157-162`).
- Export legge `player.consent_given` e `consent_date` (`backend/app/services/gdpr.py:65-73`).
- NON VERIFICABILE: non ho trovato enforcement sistematico prima di inserire wellness/check-in; mobile check-in salva direttamente `WellnessData` (`backend/app/routers/mobile.py:957-969`).

### Finding G3 - Access logs ai dati sensibili non dimostrati

Severity: `HIGH`

Evidenza:

- Esiste modello audit (`backend/app/models/audit.py:1`) ma NON VERIFICABILE che ogni accesso a wellness/player/report venga loggato; grep router non mostra audit write sistematico.

## Finding summary

| ID | Severity | Finding |
| --- | --- | --- |
| A1 | CRITICAL | Auth bypass attivo in `.env` root e admin demo automatico |
| A2 | CRITICAL | JWT secret committato e statico |
| T1 | CRITICAL | `players.py` usa demo org invece del tenant utente |
| G1 | CRITICAL | GDPR export/erasure incompleto per dati wellness/minori |
| A3 | HIGH | Refresh token stateless senza revoca |
| A4 | HIGH | Token in localStorage |
| A5 | HIGH | Password policy assente |
| T2 | HIGH | Predictions/prescriptions senza tenant scope |
| T3 | HIGH | Reports accetta organization_id client-side e lookup per id puro |
| U1 | HIGH | Upload senza size enforcement verificabile |
| U2 | HIGH | Storage locale vulnerabile a path traversal se key controllabile |
| U3 | HIGH | Report download da path DB senza tenant/root check |
| D1 | HIGH | Docker/prod espone DB/Redis/MinIO/MLflow/observability |
| N1 | HIGH | npm audit frontend/mobile con critical/high |
| C1 | MEDIUM | CORS credentialed su LAN/Tailscale |
| C2 | MEDIUM | CSP con unsafe-inline |
| T4 | MEDIUM | RLS helper con f-string SQL |
