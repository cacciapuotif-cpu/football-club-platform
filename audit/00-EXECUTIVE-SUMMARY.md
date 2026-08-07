# Executive Summary - NextGoal / Football Club Platform

Data audit: 2026-07-05.

## 1. Fotografia onesta in 10 righe

1. La piattaforma e un monorepo full-stack con backend FastAPI, frontend Next.js, mobile Expo, Docker, Alembic, CI e osservabilita dichiarata; la root contiene `docker-compose.yml:1` e `docker-compose.prod.yml:1`, il backend monta router in `backend/app/main.py:253`-`backend/app/main.py:371`, il frontend ha pagine App Router in `frontend/app`, il mobile ha API client in `mobile/src/lib/api.ts:1`.
2. Il backend ha molte API reali, ma alcune usano tenant/demo org hardcoded, es. players in `backend/app/routers/players.py:33` e questionnaires in `backend/app/routers/questionnaires.py:49`-`backend/app/routers/questionnaires.py:60`.
3. L'autenticazione esiste, ma puo essere bypassata: `.env:4` imposta `SKIP_AUTH=true` e `backend/app/dependencies.py:71`-`backend/app/dependencies.py:90` crea un admin demo quando il bypass e attivo.
4. La build frontend non e verificabile localmente per dipendenze mancanti: `npm run build` fallisce con `next: command not found`, registrato in `audit/02-funzionale.md`.
5. Il mobile Expo non compila TypeScript: `mobile/app/(tabs)/profile.tsx` produce errori TS registrati in `audit/02-funzionale.md`.
6. L'ML vendibile non e produzione: prediction hash/mock in `backend/app/routers/predictions.py:70`-`backend/app/routers/predictions.py:75`, SHAP mock in `backend/app/routers/predictions.py:102`-`backend/app/routers/predictions.py:127`, modello baseline sintetico in `backend/app/services/ml_predictor.py:39`-`backend/app/services/ml_predictor.py:67`.
7. La video analysis e in larga parte placeholder UI: `frontend/components/video-analysis/TrackingTab.tsx:89` dichiara player da implementare e `frontend/components/video-analysis/TrackingTab.tsx:101` dichiara tracking canvas da implementare.
8. I report dichiarano PDF ma generano HTML scritto come `.pdf`: `backend/app/routers/reports.py:656`-`backend/app/routers/reports.py:661`, poi scaricato con media type PDF in `backend/app/routers/reports.py:181`-`backend/app/routers/reports.py:187`.
9. La readiness GDPR e incompleta: `backend/app/services/gdpr.py:75` contiene TODO per includere sessions, wellness, injuries e dati collegati.
10. Il compose prod non e adatto a dati reali: `docker-compose.prod.yml:197`-`docker-compose.prod.yml:201` defaulta auth bypass, `docker-compose.prod.yml:268`-`docker-compose.prod.yml:276` forza bypass frontend, e `infra/nginx/default.conf:126`-`infra/nginx/default.conf:148` lascia HTTPS commentato.

## 2. Tabella feature: dichiarato vs reale

| Feature dichiarata | Stato reale | Evidenza |
|---|---:|---|
| Auth JWT login/refresh | ⚠️ PARZIALE | JWT create/decode in `backend/app/security.py:31`-`backend/app/security.py:66`; refresh stateless in `backend/app/routers/auth.py:122`-`backend/app/routers/auth.py:138`; bypass demo in `backend/app/dependencies.py:71`-`backend/app/dependencies.py:90`. |
| Ruoli admin/coach/player | ⚠️ PARZIALE | Role enum usato dal bypass come admin in `backend/app/dependencies.py:80`-`backend/app/dependencies.py:87`; enforcement endpoint-by-endpoint non uniforme, vedi players demo org in `backend/app/routers/players.py:33`. |
| Players CRUD | ⚠️ PARZIALE | Router reale, ma org demo/hardcoded in `backend/app/routers/players.py:33`, `backend/app/routers/players.py:49`, `backend/app/routers/players.py:82`, `backend/app/routers/players.py:107`. |
| Wellness check-in | ⚠️ PARZIALE | Backend salva fatigue/mood/stress/sleep in `backend/app/routers/mobile.py:957`-`backend/app/routers/mobile.py:969`; mobile invia anche pain fields ignorati in `mobile/app/(tabs)/check-in.tsx:156`-`mobile/app/(tabs)/check-in.tsx:164`; fallback mock success in `mobile/src/lib/api.ts:207`-`mobile/src/lib/api.ts:234`. |
| Questionari | ⚠️ PARZIALE | Service reale, ma org demo in `backend/app/routers/questionnaires.py:49`-`backend/app/routers/questionnaires.py:60`; TODO sync in `backend/app/routers/questionnaires.py:310`. |
| Alerts | ❌ MOCK frontend / ⚠️ backend | Frontend usa `mockAlerts` in `frontend/app/alerts/page.tsx:20`-`frontend/app/alerts/page.tsx:52`; API alerts esiste ma non copre quella pagina. |
| ML injury/readiness | ❌ MOCK | Hash prediction in `backend/app/routers/predictions.py:70`-`backend/app/routers/predictions.py:75`; SHAP mock in `backend/app/routers/predictions.py:102`-`backend/app/routers/predictions.py:127`; readiness TODO ML in `backend/app/services/readiness_calculator.py:323`-`backend/app/services/readiness_calculator.py:324`. |
| Video analysis | ❌ MOCK/PARZIALE | UI hardcoded in `frontend/components/video-analysis/TrackingTab.tsx:30`-`frontend/components/video-analysis/TrackingTab.tsx:45`; metriche statiche in `frontend/components/video-analysis/TrackingTab.tsx:60`-`frontend/components/video-analysis/TrackingTab.tsx:78`; player/tracking da implementare in `frontend/components/video-analysis/TrackingTab.tsx:89`-`frontend/components/video-analysis/TrackingTab.tsx:101`. |
| Report PDF | ⚠️ PARZIALE / finto PDF | `_generate_report_file` scrive HTML in file `.pdf` in `backend/app/routers/reports.py:656`-`backend/app/routers/reports.py:661`. |
| Worker RQ | 💀 ROTTO probabile | RQ lancia task async in `backend/app/worker/tasks.py:130`-`backend/app/worker/tasks.py:134`; task usa `select` non importato globalmente in `backend/app/worker/tasks.py:51`-`backend/app/worker/tasks.py:53` mentre import locale e piu sotto in `backend/app/worker/tasks.py:106`-`backend/app/worker/tasks.py:109`. |
| WhatsApp | ❌ ASSENTE | Solo screen mobile placeholder in `mobile/src/screens/WhatsAppScreen.tsx:4`-`mobile/src/screens/WhatsAppScreen.tsx:36`; nessun provider/API WhatsApp verificato. |
| Wearable Zepp/Polar/Garmin | ❌ ASSENTE | Data Hub parla di sensori/webhook come guida in `frontend/components/data-hub/DataHubGuideModal.tsx:60`-`frontend/components/data-hub/DataHubGuideModal.tsx:64`; non ho trovato integrazione vendor reale. |
| Docker/observability | ⚠️ PARZIALE | Health/metrics esistono in `backend/app/main.py:156`-`backend/app/main.py:245`; compose prod espone troppe porte in `docker-compose.prod.yml:26`-`docker-compose.prod.yml:184`. |
| CI/CD | ⚠️ PARZIALE | Backend CI in `.github/workflows/ci.yml:17`-`.github/workflows/ci.yml:157`; frontend/mobile assenti; security scan non blocca in `.github/workflows/security-scan.yml:15`-`.github/workflows/security-scan.yml:45`. |

## 3. Top 10 rischi ordinati per gravita

1. CRITICAL - Auth bypass in ambienti reali: `.env:4`, `docker-compose.yml:146`-`docker-compose.yml:149`, `docker-compose.prod.yml:197`-`docker-compose.prod.yml:201`, `docker-compose.prod.yml:268`-`docker-compose.prod.yml:276`. Scenario: chiunque accede come admin/demo se il bypass resta attivo.
2. CRITICAL - JWT secret committato: `.env:22`, `backend/.env:22`, `backend/.env.save:23`; firma HS256 in `backend/app/security.py:40` e decode in `backend/app/security.py:59`. Scenario: token admin forgiabili.
3. CRITICAL - Deploy prod espone servizi interni: Postgres `docker-compose.prod.yml:26`-`docker-compose.prod.yml:27`, Redis `docker-compose.prod.yml:43`-`docker-compose.prod.yml:44`, MinIO `docker-compose.prod.yml:61`-`docker-compose.prod.yml:63`, MLflow `docker-compose.prod.yml:100`-`docker-compose.prod.yml:101`, Prometheus/Grafana/Tempo `docker-compose.prod.yml:145`-`docker-compose.prod.yml:184`.
4. CRITICAL - Nessun TLS reale configurato: nginx serve HTTP in `infra/nginx/default.conf:17`-`infra/nginx/default.conf:19`; HTTPS e redirect sono commentati in `infra/nginx/default.conf:126`-`infra/nginx/default.conf:148`.
5. HIGH - Isolamento multi-tenant incompleto/IDOR: players usa demo org in `backend/app/routers/players.py:33`; predictions recupera player senza org scope in `backend/app/routers/predictions.py:60`; reports lookup per solo id in `backend/app/routers/reports.py:128`, `backend/app/routers/reports.py:163`, `backend/app/routers/reports.py:214`.
6. HIGH - GDPR incompleto per dati sanitari/minori: export TODO in `backend/app/services/gdpr.py:75`; config dichiara consensi/minori in `backend/app/config.py:157`-`backend/app/config.py:162`, ma check-in salva wellness direttamente in `backend/app/routers/mobile.py:957`-`backend/app/routers/mobile.py:969`.
7. HIGH - Dati mock spacciabili per feature vendibili: ML mock in `backend/app/routers/predictions.py:70`-`backend/app/routers/predictions.py:127`; alerts mock in `frontend/app/alerts/page.tsx:20`-`frontend/app/alerts/page.tsx:52`; video statico in `frontend/components/video-analysis/TrackingTab.tsx:30`-`frontend/components/video-analysis/TrackingTab.tsx:110`.
8. HIGH - Dipendenze vulnerabili non bloccate: `frontend/package.json:14` usa Next 14.0.4; audit frontend ha 1 critical/9 high in `audit/03-security.md`; weekly security scan usa `continue-on-error`/`exit-code: '0'` in `.github/workflows/security-scan.yml:15`-`.github/workflows/security-scan.yml:45`.
9. HIGH - Build/test non affidabili: frontend fallisce `next: command not found`; mobile fallisce TypeScript; pytest fallisce su import/sintassi/permessi, tutto registrato in `audit/02-funzionale.md`.
10. MEDIUM - PDF/report e worker non production-grade: report scrive HTML come `.pdf` in `backend/app/routers/reports.py:656`-`backend/app/routers/reports.py:661`; worker RQ async mismatch in `backend/app/worker/tasks.py:130`-`backend/app/worker/tasks.py:134`.

## 4. Roadmap production-ready

### P0 BLOCKERS - prima di qualunque cliente

| Item | Effort | Dipendenze |
|---|---:|---|
| Spegnere e rendere impossibile auth bypass in prod (`SKIP_AUTH`, `NEXT_PUBLIC_SKIP_AUTH`) | S | `backend/app/dependencies.py:71`-`backend/app/dependencies.py:90`, `docker-compose.prod.yml:197`-`docker-compose.prod.yml:201`, `docker-compose.prod.yml:268`-`docker-compose.prod.yml:276`. |
| Ruotare JWT/secrets e rimuovere `.env` committati | M | `.env:22`, `backend/.env:22`, `backend/.env.save:23`, `backend/app/security.py:40`. |
| Chiudere porte interne e mettere reverse proxy TLS reale | M | `docker-compose.prod.yml:26`-`docker-compose.prod.yml:184`, `infra/nginx/default.conf:126`-`infra/nginx/default.conf:148`. |
| Sistemare multi-tenancy/IDOR su endpoint core | L | `backend/app/routers/players.py:33`, `backend/app/routers/predictions.py:60`, `backend/app/routers/reports.py:128`. |
| GDPR minimo: consensi, minori, export/delete completo, audit accessi | L/XL | `backend/app/services/gdpr.py:75`, `backend/app/config.py:157`-`backend/app/config.py:162`, `backend/app/routers/mobile.py:957`-`backend/app/routers/mobile.py:969`. |
| Far passare build/test frontend/backend/mobile in CI bloccante | M | `.github/workflows/ci.yml:17`-`.github/workflows/ci.yml:157`, aggiunta frontend/mobile; errori fase 2 in `audit/02-funzionale.md`. |
| Rimuovere o marcare chiaramente mock vendibili | M | `backend/app/routers/predictions.py:70`-`backend/app/routers/predictions.py:127`, `frontend/app/alerts/page.tsx:20`-`frontend/app/alerts/page.tsx:52`, `frontend/components/video-analysis/TrackingTab.tsx:89`-`frontend/components/video-analysis/TrackingTab.tsx:101`. |

### P1 - prime 4 settimane

| Item | Effort | Dipendenze |
|---|---:|---|
| Implementare report PDF reale con WeasyPrint/ReportLab e test download | M | `backend/app/routers/reports.py:656`-`backend/app/routers/reports.py:661`, `backend/app/config.py:125`-`backend/app/config.py:132`. |
| Rendere worker affidabile con task sync wrapper o Celery/RQ corretto | M | `backend/app/worker/tasks.py:130`-`backend/app/worker/tasks.py:134`. |
| Completare CI security bloccante e frontend/mobile build | M | `.github/workflows/security-scan.yml:15`-`.github/workflows/security-scan.yml:45`. |
| Backup MinIO + restore drill documentato | M | DB backup esiste in `docker/backup/Dockerfile:19`-`docker/backup/Dockerfile:24`; manca backup media/artifact. |
| Migrazione design system su detail views legacy | M | 2.528 occorrenze legacy in `audit/04-quality.md`; esempi in `frontend/app/sessions/[id]/page.tsx:180`, `frontend/app/alerts/page.tsx:54`-`frontend/app/alerts/page.tsx:58`. |
| Logging strutturato e Sentry attivo | S/M | `backend/app/observability.py:100`-`backend/app/observability.py:123`, `backend/app/config.py:174`. |

### P2 - entro 3 mesi

| Item | Effort | Dipendenze |
|---|---:|---|
| ML reale: dataset, training, model registry, explainability vera, monitor drift | XL | Mock attuali in `backend/app/routers/predictions.py:70`-`backend/app/routers/predictions.py:127`; MLflow config in `backend/app/config.py:187`-`backend/app/config.py:190`. |
| Video analysis reale: upload sicuro, transcoding, CV pipeline, job progress | XL | Placeholder in `frontend/components/video-analysis/TrackingTab.tsx:89`-`frontend/components/video-analysis/TrackingTab.tsx:110`; video config in `backend/app/config.py:101`-`backend/app/config.py:108`. |
| WhatsApp integration opt-in e auditabile | L | Oggi solo placeholder mobile in `mobile/src/screens/WhatsAppScreen.tsx:4`-`mobile/src/screens/WhatsAppScreen.tsx:36`. |
| Wearable integrations Zepp/Polar/Garmin con consenso e data mapping | XL | Oggi non verificata integrazione vendor; Data Hub guida sensori in `frontend/components/data-hub/DataHubGuideModal.tsx:60`-`frontend/components/data-hub/DataHubGuideModal.tsx:64`. |
| Scalabilita 50 club: queue autoscaling, DB managed/HA, object storage managed, quote tenant | L/XL | Pool DB in `backend/app/config.py:67`-`backend/app/config.py:70`, Redis max connections in `backend/app/config.py:72`-`backend/app/config.py:75`, worker singolo in `docker-compose.prod.yml:236`-`docker-compose.prod.yml:259`. |

## 5. Verdetto finale

Distanza realistica dalla produzione: 10-16 settimane-uomo per una beta privata con pochi club e feature limitate; 24-40 settimane-uomo per una produzione pagante credibile con dati wellness/sanitari di minorenni, GDPR completo, hardening, CI affidabile, backup/restore e zero mock vendibili.

Tre decisioni founder da prendere subito:

1. Vendere "gestionale wellness/team" prima dell'ML/video, oppure rinviare il go-live finche ML/video sono reali: oggi ML/video hanno mock in `backend/app/routers/predictions.py:70`-`backend/app/routers/predictions.py:127` e `frontend/components/video-analysis/TrackingTab.tsx:89`-`frontend/components/video-analysis/TrackingTab.tsx:101`.
2. Scegliere provider privacy/security: hosting UE, DB managed, object storage, secrets manager, Sentry/monitoring e DPO/processo GDPR; l'attuale compose prod espone servizi e default deboli in `docker-compose.prod.yml:22`-`docker-compose.prod.yml:184`.
3. Bloccare scope P0: nessun cliente reale finche auth bypass, secrets, multi-tenant, GDPR, CI/build e TLS non sono chiusi; le righe bloccanti principali sono `backend/app/dependencies.py:71`-`backend/app/dependencies.py:90`, `backend/app/services/gdpr.py:75`, `infra/nginx/default.conf:126`-`infra/nginx/default.conf:148`.
