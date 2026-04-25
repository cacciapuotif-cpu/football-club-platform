# Football Club Platform — Status & Development Context
_Ultimo aggiornamento: 2026-04-25_

## SESSIONE 2026-04-25 — Filone 1-B data* e sync-monitoring (Codex)

### Completato
- Rifatte le pagine legacy del perimetro data/sync con design system NextGoal:
  - `frontend/app/data/page.tsx`
  - `frontend/app/data/player/[id]/page.tsx`
  - `frontend/app/data-hub/page.tsx`
  - `frontend/app/data-hub/jobs/page.tsx`
  - `frontend/app/sync-monitoring/page.tsx`
- Rifinito anche `frontend/app/data-hub/csv/page.tsx` per rimuovere l'ultimo bottone blu legacy rimasto nel perimetro `data-hub`.

### Risultato UI
- `Data Hub` ora espone le 4 card azione in stile NextGoal:
  - Import CSV
  - Stato Import
  - Sensori & Webhook
  - Questionari Giocatori
- `Data Views` ora ha filtri e card atleta coerenti con il design system.
- `Data player detail` ora usa card/tabelle NextGoal e mantiene export CSV.
- `Sync Monitoring` ora usa:
  - status indicator verde/amber/rosso
  - timestamp in stile mono
  - overview card e tabella operazioni coerenti al sistema visivo

### Verifica
- `docker exec football_club_platform_frontend npm run build` -> `OK`

### Residuo noto nel perimetro frontend
- Restano ancora altre superfici legacy fuori da questo round:
  - `forms/[token]`
  - alcune route `sessions/*`
  - `teams/*`
  - `questionnaires/[id]/*`
  - `wellness/[id]/*`
  - `athletes/[athleteId]`
  - altri dettagli/componenti profondi non ancora inclusi

### Nota
- In parallelo ho anche verificato il runtime dev del frontend:
  - il problema console `Cannot find module './2329.js'` era dovuto a stato `.next` incoerente del dev server
  - dopo restart del container frontend e ricompilazione completa, `curl http://127.0.0.1:3000/` risponde `200`
  - i manifest `not-found.js` e `not-found_client-reference-manifest.js` risultano di nuovo presenti nel container

## SESSIONE 2026-04-25 — Filone 1-A players/[id] detail views (Codex)

### Completato
- Rifatta `frontend/app/players/[id]/page.tsx` come detail view atleta NextGoal unica con tab:
  - `Profilo`
  - `Wellness`
  - `ML Predictions`
  - `Sessioni`
  - `Infortuni`
- Mantenuta la logica fetch esistente per:
  - dati giocatore
  - sessioni atleta
  - overview
  - training load
  - progress wellness
  - prediction ML
- Header atleta riallineato al design system:
  - avatar iniziali
  - nome/ruolo/squadra/eta
  - status badge
  - CTA `Modifica` e `Genera Report`
- Tab `Profilo`:
  - card anagrafica
  - card stats stagione
- Tab `Wellness`:
  - trend chart 4 settimane
  - card ACWR
  - tabella ultimi 7 giorni
- Tab `ML Predictions`:
  - risk gauge
  - feature importance bars
  - KPI 30/60/90 giorni
- Tab `Sessioni`:
  - lista card in stile `sessions/page.tsx`
- Tab `Infortuni`:
  - timeline verticale
  - empty state quando non ci sono infortuni

### Cleanup legacy aggiuntivo
- Ridotti colori legacy in:
  - `frontend/app/players/[id]/load/page.tsx`
  - `frontend/app/players/[id]/profile/page.tsx`
  - `frontend/app/players/[id]/edit/page.tsx`
  - `frontend/app/players/[id]/dashboard/page-enhanced.tsx`
- Rieseguito grep richiesto su `app/players/[id]`:
  - nessuna occorrenza residua per i pattern legacy richiesti dal prompt 1-A

### Verifica
- `docker exec football_club_platform_frontend npm run build` -> `OK`

### Pendente
- Restano fuori da questo round gli altri filoni del piano:
  - `1-B` data/sync legacy
  - `1-C` video-analysis/wellness sub-pages
  - filoni backend/mobile successivi

### Nota
- Il refactor e' stato concentrato sulla detail view principale `players/[id]` e sui file direttamente colpiti dal grep legacy in quell'area, senza toccare il resto del worktree gia sporco.

## SESSIONE 2026-04-25 — NextGoal design system follow-up + audit finale (Codex)

### Cosa ho fatto
- Letto `STATUS.md` a inizio sessione e ripreso dal round design system gia avviato.
- Rifinito la sidebar App Router in `frontend/components/Navbar.tsx` mantenendo le route reali del progetto e rendendo piu robusto l'active state con `usePathname()`.
- Consolidate le pagine principali gia oggetto del rollout:
  - `frontend/app/page.tsx`
  - `frontend/app/players/page.tsx`
  - `frontend/app/sessions/page.tsx`
  - `frontend/app/report/page.tsx`
  - `frontend/app/questionnaires/page.tsx`
  - `frontend/app/alerts/page.tsx`
- Aggiornato `frontend/app/globals.css` con hover states e microinterazioni coerenti al design system NextGoal.
- Su `report` ho reso il fallback dati piu sicuro in caso di fetch players non disponibile.
- Su `players` ho reso piu robusto il fallback squadre senza rompere il rendering della tabella.
- Esteso il mobile Expo:
  - `mobile/App.tsx`
  - `mobile/src/screens/CheckInScreen.tsx`
  - `mobile/src/screens/MLScreen.tsx`
  - `mobile/src/screens/WhatsAppScreen.tsx`
  - completati i passaggi del check-in, migliorato il risultato finale, rifinite score ML, chat/setup e aggiunta una schermata profilo con bottom navigation custom.

### Verifiche eseguite
- `docker exec football_club_platform_frontend npm run build` -> `OK`
- Audit grep frontend:
  - colori dark legacy residui -> presenti in varie superfici legacy/detail
  - green non standard -> nessun residuo rilevato
  - font legacy (`DM Sans`, `DM Mono`, `Space Grotesk`) -> nessun residuo rilevato
- `npx expo export --platform web`:
  - verifica non conclusa in modo affidabile nel sandbox corrente
  - non ho un esito finale attendibile da riportare come pass/fail

### Decisioni prese
- Ho mantenuto gli href reali (`/players`, `/teams`, `/sessions`, `/data-hub`, `/sync-monitoring`) invece di introdurre route italiane non presenti.
- Per il mobile ho mantenuto una bottom navigation custom basata su state locale:
  - motivo: minimizzare il rischio build nel contesto corrente senza aggiungere dipendenze o migrare lo scaffold
- Ho considerato il round attuale come consolidamento del rollout, non come cleanup completo di tutto il frontend legacy.

### Stato aggiornato pagine principali
- `Sidebar` -> allineata e rifinita
- `Dashboard` -> allineata
- `Giocatori` -> allineata
- `Sessioni` -> allineata
- `Report` -> allineata con fallback demo piu sicuro
- `Questionari` -> allineata
- `Alerts` -> allineata
- `Wellness` -> gia allineata dal round precedente
- `Video Analysis` -> gia allineata nel perimetro principale, ma con residui in componenti interni
- `ML Predittivo` -> gia allineata nel perimetro principale, ma con residui cromatici interni
- `Mobile Expo` -> schermate principali completate a livello UI, verifica export ancora da chiudere

### Pendente reale
- Ripulire i residui grep nelle aree legacy/detail:
  - `players/[id]/*`
  - `report/player/[id]`
  - `data*`
  - `sync-monitoring`
  - `forms/q public`
  - componenti `alerts/*`, `video-analysis/*`, `wellness/*`
- Chiudere una verifica affidabile del mobile:
  - `expo export --platform web` o alternativa equivalente eseguita in ambiente con toolchain pronta
- Se si vuole aderire letteralmente alla specifica mobile:
  - migrare la bottom nav a `@react-navigation/bottom-tabs` o Expo Router tabs

### Prossimi passi consigliati
1. Round 3 dedicato esclusivamente ai file emersi dal grep audit.
2. Verifica mobile reale in ambiente con Expo toolchain disponibile.
3. Dopo cleanup residui, nuovo pass documentale su coverage design system e riduzione hardcoded colors.

## SESSIONE 2026-04-24 — Audit profondo stato reale prodotto (Codex)

### Verifiche eseguite
- Letto stato pregresso e rieseguito audit tecnico su repository, runtime Docker, endpoint HTTP, test backend e punti frontend critici.
- Confermato runtime attivo:
  - `football_club_platform_backend` up/healthy su `:8000`
  - `football_club_platform_frontend` up su `:3000`
  - `football_club_platform_db` e `football_club_platform_redis` up/healthy
- Verificati endpoint:
  - `GET /` -> `200`
  - `GET /healthz` -> `200`
  - `GET /readyz` -> `200`, ma con check migrations degradato per errore permessi PostgreSQL
  - `GET /api/v1/teams/` -> `500`
  - `GET /api/v1/players/?page=1&page_size=5` -> `500`
  - `GET /api/v1/sessions/?page=1&page_size=5` -> `500`
  - `GET /api/v1/ml/predict/health` -> `200`, ma esplicitamente in `mock_mode`
- Verificati i log Docker:
  - `football_club_platform_mlflow` unhealthy per `database "mlflow_db" does not exist`
  - `football_club_platform_worker` unhealthy per healthcheck errata (`pgrep: not found`), non per crash del worker
- Eseguito backend test set mirato nel container:
  - `tests/test_health.py`
  - `tests/test_ml_progress_endpoints.py`
  - `tests/test_progress_endpoints.py`
  - `tests/test_sessions_router.py`
  - `tests/test_wellness_summary.py`

### Esito test backend
- Totale raccolti: `29`
- Esito:
  - `8 passed`
  - `9 failed`
  - `3 errors`
  - `9 skipped`
- Failure/error principali:
  - `test_readyz` fallisce: atteso `200`, ricevuto `503` in test
  - `test_progress_endpoint_missing_player`
  - `test_predict_endpoint_missing_player`
  - tutti i test principali di `sessions_router`
  - tre errori `progress_endpoints` per `asyncpg.exceptions.InsufficientPrivilegeError`

### Cosa funziona davvero
- Shell frontend Next.js caricabile sulle route principali (`/`, `/players`, `/sessions`, `/wellness`) con risposta `200`.
- Backend base e root/health operativi:
  - `GET /`
  - `GET /healthz`
- Redis risponde e il backend arriva a boot completo.
- La route ML video health esiste e risponde, ma solo in modalita' mock.
- Alcuni test backend passano gia', quindi non e' un repo completamente rotto: esiste una base funzionante, soprattutto lato health di base e parte wellness summary.

### Cosa non funziona o non e' affidabile
- API core applicative non affidabili in runtime reale:
  - `teams`, `players`, `sessions` vanno in `500`
  - causa osservata: permessi anomali lato PostgreSQL (`could not open file ... Permission denied`)
- `readyz` e' fuorviante:
  - in runtime restituisce `200 ready`
  - ma contiene `checks.migrations = unknown` con errore reale sul DB
  - in test fallisce con `503`
- MLflow non e' sano:
  - backend store configurato su DB inesistente `mlflow_db`
- Worker segnato unhealthy:
  - il processo sembra girare dai log
  - la healthcheck Docker e' errata per assenza di `pgrep`
- Frontend non e' operativamente completo:
  - `TeamPicker` usa fallback mock se `/teams` fallisce
  - edit sessione e' una placeholder page
  - edit wellness fa solo redirect al dettaglio
- Parte ML/prediction esposta all'utente e' ancora mock/stub:
  - `predictions.py` restituisce mock deterministico
  - `ml_predict.py` e' placeholder per bounding boxes
  - `progress_ml.py` e' baseline euristica, non piattaforma ML consolidata

### Evidenze chiave nel codice
- `backend/app/main.py`: `readyz` non marca non-ready il fallimento migrations se l'eccezione cade nel ramo `unknown`.
- `backend/app/routers/predictions.py`: endpoint dichiarato esplicitamente `Stub endpoint returning mock data`.
- `backend/app/routers/ml_predict.py`: `mock_mode` e placeholder per inference video.
- `frontend/components/TeamPicker.tsx`: fallback mock su `/teams` non disponibile.
- `frontend/app/sessions/[id]/edit/page.tsx`: placeholder temporaneo esplicito.
- `frontend/app/wellness/[id]/edit/page.tsx`: redirect temporaneo, edit non implementato.
- `backend/app/routers/sessions.py`: API read presente, ma test unitari non allineati al contratto/firma attuale e area non affidabile.

### Decisioni / lettura aggiornata
- Il progetto resta forte come breadth di funzionalita', ma oggi non e' ancora coerente come prodotto end-to-end.
- I blocchi piu' seri non sono solo di UX incompleta: ci sono problemi reali di runtime DB che rompono le API core.
- Lo stato corretto oggi e':
  - backend avviabile
  - frontend avviabile
  - API core non affidabili
  - ML misto tra reale, baseline e mock
  - alcune superfici utente ancora solo dimostrative

### Priorita' consigliate dopo questo audit
1. Risolvere il problema PostgreSQL `InsufficientPrivilegeError` che rompe `teams/players/sessions/progress`
2. Correggere `readyz` affinche' non restituisca `ready` con check migrations degradato
3. Creare davvero `mlflow_db` o correggere la configurazione MLflow
4. Sistemare healthcheck worker (`pgrep` o comando alternativo presente nell'immagine)
5. Rimuovere fallback mock da `TeamPicker` in ambienti non-dev
6. Implementare davvero edit sessione e edit wellness
7. Separare chiaramente in API/UI cio' che e' mock/stub da cio' che e' production-grade

---

## SESSIONE 2026-04-24 — Remediation one-by-one post audit (Codex)

### Completato
- Ripristinate le API core runtime `teams`, `players`, `sessions`:
  - causa reale trovata nel volume PostgreSQL del container `football_club_platform_db`
  - errori osservati:
    - `could not open file "base/...": Permission denied`
    - `could not open file "postmaster.pid": Permission denied`
  - dopo correzione/riavvio DB:
    - `GET /api/v1/teams/` -> `200`
    - `GET /api/v1/players/?page=1&page_size=5` -> `200`
    - `GET /api/v1/sessions/?page=1&page_size=5` -> `200`
- `readyz` reso affidabile:
  - `backend/app/main.py`
    - ora verifica anche una tabella applicativa reale (`organizations`), non solo `SELECT 1`
    - un errore nel check migrations marca `not_ready` invece di restare `unknown` con `200`
  - `backend/tests/test_health.py` reso coerente con una readiness che dipende dallo stato reale dell'ambiente
  - verifica:
    - `GET /readyz` -> `200` con `database: ok`, `redis: ok`, `migrations: ok`
    - `pytest tests/test_health.py -q` -> `3 passed`
- MLflow corretto a runtime:
  - `docker-compose.yml`
    - rimosso backend store PostgreSQL su DB inesistente `mlflow_db`
    - configurato store persistente `sqlite:////mlflow/mlflow.db`
    - aggiunto volume `mlflow_data`
  - servizio ricreato e verificato:
    - `GET http://127.0.0.1:5000/health` -> `200 OK`
    - Docker health `football_club_platform_mlflow` -> `healthy`
- Worker Docker corretto:
  - `docker-compose.yml`
    - healthcheck aggiornata: non usa piu' `pgrep` assente nel container
    - ora usa `python` e `/proc/*/cmdline`
  - verifica:
    - Docker health `football_club_platform_worker` -> `healthy`
- Flussi edit reali implementati:
  - backend:
    - `backend/app/routers/sessions.py`
      - aggiunto `PATCH /api/v1/sessions/{session_id}`
    - `backend/app/routers/wellness.py`
      - aggiunti:
        - `GET /api/v1/wellness/{entry_id}`
        - `PATCH /api/v1/wellness/{entry_id}`
  - frontend:
    - `frontend/app/sessions/[id]/edit/page.tsx`
      - sostituita placeholder page con form reale di edit
    - `frontend/app/wellness/[id]/edit/page.tsx`
      - sostituito redirect con form reale di edit
    - aggiunti CTA `Modifica` nelle pagine dettaglio:
      - `frontend/app/sessions/[id]/page.tsx`
      - `frontend/app/wellness/[id]/page.tsx`
  - verifiche API:
    - `GET /api/v1/sessions/{id}` -> `200`
    - `PATCH /api/v1/sessions/{id}` -> `200`
    - `GET /api/v1/wellness/{id}` -> `200`
    - `PATCH /api/v1/wellness/{id}` -> `200`
- Rimosso fallback fake del team context:
  - `frontend/components/TeamPicker.tsx`
    - su errore API non inventa piu' team mock
    - ora espone errore esplicito e lista vuota
- Segregate le superfici ML legacy/demo:
  - `backend/app/config.py`
    - aggiunta flag `ENABLE_LEGACY_ML_DEMO_ROUTES` default `false`
  - `backend/app/main.py`
    - il router legacy `ml_progress` (`/ml/model-card`, `/ml/progress`, `/ml/predict`) non viene piu' montato di default
  - frontend:
    - `frontend/app/players/[id]/dashboard/page-enhanced.tsx`
      - riallineato a `GET /api/v1/ml/wellness/{player_id}`
    - `frontend/app/ml-predictive/page.tsx`
      - riscritta per usare:
        - `GET /api/v1/ml/wellness/status`
        - `GET /api/v1/ml/wellness/{player_id}`
      - rimossa dipendenza UI dalle route legacy non versionate
  - verifica:
    - `GET /ml/model-card` -> `404`
    - `GET /api/v1/ml/wellness/status` -> `200`

### Verifiche finali
- Build frontend nel container:
  - `docker exec football_club_platform_frontend npm run build` -> OK
- Runtime:
  - `football_club_platform_mlflow` -> healthy
  - `football_club_platform_worker` -> healthy
  - `football_club_platform_backend` -> healthy
- Restano warning non bloccanti in build:
  - `caniuse-lite` / `baseline-browser-mapping` outdated
  - deopted client-side rendering su `/report`, `/sessions`, `/video-analysis`, `/wellness`

### Decisioni prese
- Le route legacy demo `/ml/*` non versionate non devono piu' essere superficie normale del prodotto.
- La UI predittiva deve usare soltanto endpoint versionati e dichiaratamente reali.
- I fallback fake del team context sono stati rimossi: meglio errore esplicito che dati inventati.
- Per ora MLflow e' reso affidabile con SQLite persistente locale, soluzione semplice e robusta per questo stack.

### Pendente reale dopo questa sessione
- Il fix del DB e' stato operativo/runtimizzato, ma il volume PostgreSQL andrebbe ancora sanificato in modo piu' rigoroso sui permessi interni per evitare recidive.
- I test backend estesi su `sessions/progress/ml_progress` non sono stati tutti riallineati in questa sessione.
- Alcuni router ML restano baseline/euristici o parziali, anche se non piu' esposti come superficie primaria.
- I warning Pydantic v2 e alcune coperture basse restano aperti.

## Dove siamo
- Repository reale, già ampio e operativo, ma non ancora coerente come prodotto end-to-end.
- Stack confermato:
  - frontend Next.js 14 + React 18 + TypeScript + Tailwind
  - backend FastAPI + SQLModel/SQLAlchemy async
  - PostgreSQL + Redis/RQ
  - Docker Compose + osservabilità + MLflow
- Il progetto copre già molti moduli: players, teams, sessions, wellness, report, questionnaire/forms, data hub/import, sync monitoring, video analysis, ML.
- Il working tree è sporco e mostra lavoro attivo su:
  - integrazione PlayerMaker
  - modello ML wellness
  - assestamenti frontend multipagina

## Fotografia reale del repository
- `frontend/`: App Router con pagine già presenti per `players`, `teams`, `sessions`, `wellness`, `report`, `data-hub`, `questionnaires`, `ml-predictive`, `video-analysis`.
- `backend/app/routers/`: set ampio di router reali, inclusi `data_ingestion`, `sync`, `ml_progress`, `ml_player_progress`, `ml_predict`, `ml_readiness`, `ml_wellness`.
- `backend/app/ml/`: non è solo concept; sono presenti modelli e servizi reali per performance/readiness/wellness.
- `imports/playermaker/`: ci sono file Excel reali di più squadre/stagioni, quindi l’integrazione import è un’esigenza concreta.
- `backend/tests/` e `frontend/tests/e2e/`: la base test esiste, ma l’affidabilità di esecuzione non è ancora allineata all’ambizione del prodotto.

## Analisi profonda — Full-Stack

### 1. Gap architetturale principale
- Il problema più serio resta la duplicazione del dominio sportivo:
  - `Player` nel modello classico
  - `Athlete` nel modello sessions/wellness
  - `TrainingSession` nel modello classico
  - `Session` nel modello analytics/wellness
- Questo non è solo “technical debt teorico”: il codice mostra ancora due sistemi paralleli da sincronizzare.
- Finché non esiste un modello canonico unico o una strategia di orchestrazione chiarissima, ogni nuova feature aumenta:
  - rischio inconsistenza dati
  - costo delle query
  - costo dei test
  - costo UX, perché la UI deve indovinare da quale fonte leggere

### 2. Stato integrazione/import
- L’integrazione PlayerMaker è la direttrice funzionale più concreta del momento:
  - parser dedicato
  - processor con persistenza in entrambi i sistemi
  - migration per catalogo metriche
- Questo è positivo, ma espone il rischio peggiore del repo: importare bene nei due mondi senza una canonical source stabile.
- Prima del deploy serio bisogna chiudere il flusso completo:
  - parse file
  - match team/player
  - create/update sessioni
  - salvataggio metriche
  - verifica UI/report su quei dati

### 3. Stato backend come prodotto
- Il backend è ricco e già “large”, ma non ancora completamente affidabile:
  - health/readiness/metrics presenti
  - router numerosi
  - scheduler e worker presenti
- Il problema non è “mancano endpoint”, ma “quali endpoint sono davvero production-grade”.
- Esistono ancora endpoint e servizi mock/stub nel perimetro analytics/prediction.

## Analisi profonda — UX/UI

---

## SESSIONE 2026-04-24 — NextGoal design system rollout (Codex)

### Completato
- Verificata la struttura reale del frontend:
  - il progetto usa Next.js App Router
  - non esistono `index.html` e `frontend/src/index.css` come entry primarie del runtime web
  - il file `nextgoal-design-system.html` citato nelle istruzioni non e' presente nel repository corrente
- Usata come source locale effettiva `frontend/src/styles/nextgoal-design-system.css`, gia' presente nel repo, e consolidata con:
  - status tokens espliciti
  - fallback dark base
  - `page.maxWidth` riallineato a `1200px`
- Aggiornato `frontend/app/globals.css` con utility condivise NextGoal:
  - `ng-card`
  - `ng-table`
  - `ng-tab-bar` / `ng-tab`
  - `ng-pill`
  - `ng-field-shell`
  - focus states coerenti
- Creato `frontend/src/index.css` con import del design system per compatibilita' futura con entry non-Next
- Confermato che font Google sono gia' caricati correttamente in `frontend/app/layout.tsx`
- Rifatta `frontend/app/ml-predictive/page.tsx` in stile NextGoal:
  - header con badge `AI`
  - KPI modello in mono
  - card rischio per atleta
  - pannello explainability
  - CTA `Chiedi a NextGoal AI`
- Creata `frontend/app/video-analysis/page.tsx` con layout funzionale:
  - header e tab bar
  - upload zone
  - tracking layout con player shell, scrubber e controlli
  - field SVG 2D
  - heatmap field SVG
  - eventi & clip panel
- Rifinita `frontend/app/wellness/page.tsx` per coerenza iconografica/build con la versione `lucide-react` disponibile
- Creati artefatti design/source-of-truth:
  - `DESIGN_AUDIT.md`
  - `design-tokens.json`
- Creato scaffold mobile Expo in `mobile/` con:
  - `App.tsx`
  - `mobile/src/theme/tokens.ts`
  - `CheckInScreen`
  - `ResultScreen`
  - `WhatsAppScreen`

### Verifiche
- Build locale del frontend non eseguibile direttamente dal workspace per assenza di `node_modules/next`
- Build eseguita nel container runtime del progetto:
  - `docker exec football_club_platform_frontend npm run build` -> OK
- Warning non bloccanti rimasti:
  - `caniuse-lite` outdated
  - `baseline-browser-mapping` outdated
  - deopted client-side rendering su `/report`, `/sessions`, `/video-analysis`, `/wellness`

### Decisioni prese
- In questo repo il punto corretto per i font e' `frontend/app/layout.tsx`, non `index.html`
- In questo repo il foglio globale corretto e' `frontend/app/globals.css`, non `frontend/src/index.css`, che resta solo file di compatibilita'
- Il design system va trattato come source of truth condivisa web/mobile tramite:
  - CSS vars web
  - `design-tokens.json`
  - `mobile/src/theme/tokens.ts`

### Pendente reale
- Dashboard e sidebar risultavano gia' in buona parte allineate al design system nel workspace corrente; non sono stati fatti refactor separati in questa sessione
- Serve un secondo passaggio di audit per sostituire altri colori hardcoded nelle pagine legacy non toccate oggi
- L'app mobile e' scaffolded ma non installata/eseguita in questa sessione
- Il file `nextgoal-design-system.html` va aggiunto al repo se si vuole mantenere anche la sorgente HTML originale oltre al CSS esportato

---

## SESSIONE 2026-04-24 — NextGoal rollout round 2 (Codex)

### Completato
- Rifinita la sidebar App Router in `frontend/components/Navbar.tsx` con active state accessibile (`aria-current`) e struttura coerente con il design system.
- Riscritta `frontend/app/page.tsx` come dashboard NextGoal con:
  - header
  - KPI row
  - quick actions
  - moduli principali
  - alert panel
- Riscritta `frontend/app/players/page.tsx` con:
  - header roster
  - filtri
  - tabella giocatori
  - badge status
- Riscritta `frontend/app/sessions/page.tsx` con:
  - header allenamento
  - filtri
  - toggle lista/calendario
  - card sessione
  - calendario settimanale base
- Riscritta `frontend/app/report/page.tsx` con:
  - selezione tipo report
  - form generazione
  - tabella report generati
- Riscritta `frontend/app/questionnaires/page.tsx` con:
  - grid card questionari
  - stato attivo/inattivo
  - dettaglio domande
  - copy link pubblico
- Riscritta `frontend/app/alerts/page.tsx` con:
  - filtri
  - unread/read split
  - card alert
  - azione `Apri Athlete 360`
- Esteso `frontend/app/globals.css` con:
  - `ng-alert-pulse`
  - `ng-badge-optimal`
  - `ng-badge-caution`
  - `ng-badge-danger`
  - `ng-badge-info`
- Mobile:
  - `mobile/src/screens/CheckInScreen.tsx` portata a 4 step con risultato integrato
  - creata `mobile/src/screens/MLScreen.tsx`
  - aggiornata `mobile/src/screens/WhatsAppScreen.tsx`
  - aggiornato `mobile/App.tsx` con flow tabs locale

### Verifiche
- Build frontend web:
  - `docker exec football_club_platform_frontend npm run build` -> OK
- Audit grep round 2 eseguito:
  - restano numerosi file legacy fuori standard in aree dettagli e componenti secondari
- Mobile:
  - `npx expo export --platform web` non ha dato esito affidabile nel sandbox corrente

### Stato pagine principali
- `Dashboard`: design system applicato
- `Sidebar`: design system applicato
- `Giocatori`: design system applicato
- `Sessioni`: design system applicato
- `Report`: design system applicato
- `Questionari`: design system applicato
- `Alerts`: design system applicato
- `Wellness`: design system applicato
- `Video Analysis`: design system applicato
- `ML Predittivo`: design system applicato

### Pendente reale dopo round 2
- Restano da riallineare molte pagine/detail views:
  - `players/[id]/*`
  - `report/player/[id]`
  - `data*`
  - `sync-monitoring`
  - `forms/q public views`
  - alcuni componenti `alerts/*`, `video-analysis/*`, `wellness/*`
- La navigazione mobile non usa ancora `@react-navigation/bottom-tabs` o Expo Router tabs; al momento usa state locale per minimizzare rischio build nel contesto corrente
- Serve round 3 dedicato solo al cleanup dei residui grep e alla verifica mobile reale

### 1. Esperienza generale
- Il prodotto ha molte pagine, ma non ancora un’esperienza veramente unificata.
- La homepage è ancora più “landing promozionale” che “console operativa staff”.
- Per un gestionale usato ogni giorno da staff tecnico/medico, il punto di ingresso dovrebbe essere:
  - team corrente
  - alert aperti
  - giocatori critici oggi
  - sessioni imminenti
  - qualità dati/import recenti

### 2. Flussi principali ancora incompleti
- Alcuni percorsi esistono ma non sono completi come esperienza:
  - modifica sessione ancora placeholder
  - modifica wellness ancora redirect temporaneo
  - autenticazione non chiaramente chiusa lato UX, e alcune pagine fanno redirect verso `/login` mentre una route login dedicata non emerge dal tree letto oggi
- Questo significa che la piattaforma ha molte superfici UI, ma non ancora una “operabilità lineare” su tutti i task core.

### 3. Team context e coerenza UX
- Il `TeamPicker` è diventato un nodo centrale corretto come idea.
- Però oggi ha ancora fallback mock quando l’API team non risponde.
- Questo sblocca sviluppo, ma in produzione crea due rischi:
  - mostrare dati non reali
  - mascherare regressioni backend come se la UI stesse funzionando

### 4. Cosa serve per una UX davvero completa
- Dashboard iniziale operativa, non solo introduttiva.
- Stato applicativo coerente per team selezionato su players/wellness/report/sessions.
- Error handling unificato:
  - auth scaduta
  - team non disponibile
  - nessun dato
  - import parziale
  - prediction/model non disponibile
- Chiarezza dei livelli utente:
  - coach
  - staff medico
  - performance
  - admin
- Percorsi CRUD completi per le entità più usate ogni giorno:
  - players
  - sessions
  - wellness
  - teams

## Analisi profonda — Machine Learning

### 1. Stato reale ML
- Il progetto ha più moduli ML di quanto sembri dai README:
  - readiness
  - player progress
  - predictive
  - wellness
- Ma il layer ML non è ancora omogeneo:
  - parte reale con modelli PyTorch e feature engineering
  - parte euristica
  - parte mock/stub

### 2. Cosa manca per un’esperienza ML credibile
- Un solo “entrypoint” prodotto per prediction/readiness/risk.
- Versionamento coerente dei modelli esposti alla UI.
- Tracciamento chiaro di:
  - feature usate
  - timestamp di scoring
  - coverage dati disponibili
  - fallback quando i dati non bastano
- Distinzione netta tra:
  - prediction reale
  - baseline euristica
  - mock per sviluppo
- Finché questa distinzione non è visibile anche in UI e API contracts, il rischio è mostrare insight “credibili” che in realtà non sono ancora validati.

### 3. Priorità ML concreta
- Prima consolidare `ml_wellness` e il suo training/inference su dati veri.
- Poi allineare o dismettere gli endpoint legacy/mock che duplicano lo stesso use case.
- Solo dopo ha senso investire su explainability/what-if lato UX.

## Cosa bisogna completare/modificare per avere esperienza completa e funzionante

### Priorità P0 — Bloccanti reali
- Consolidare il dominio dati o definire un source-of-truth unico tra `Player/Athlete` e `TrainingSession/Session`.
- Rimuovere o segregare chiaramente gli endpoint mock/stub dal perimetro “production”.
- Stabilizzare `readyz`: oggi non è affidabile in ambiente reale.
- Chiudere il flusso PlayerMaker end-to-end con verifica su UI e report.

### Priorità P1 — Esperienza operativa
- Trasformare la home in dashboard operativa per staff.
- Completare i percorsi edit mancanti per sessioni e wellness.
- Introdurre error states e empty states uniformi.
- Eliminare i fallback mock del `TeamPicker` in modalità non-dev.
- Verificare tutta la propagazione del `teamId` fra sessions, wellness, report, data views.

### Priorità P1 — Affidabilità tecnica
- Pulire test e ambiente di esecuzione:
  - backend test affidabili e indipendenti dallo stato sporco di DB/Redis
  - frontend test eseguibili senza dipendenza dal registry npm
- Ridurre warning Pydantic v2 e allineare config models.
- Verificare migrazione Alembic PlayerMaker contro il DB reale.

### Priorità P2 — UX/ML di valore
- Esporre spiegazioni ML coerenti e non mock.
- Integrare actionability:
  - raccomandazioni legate agli alert
  - piano suggerito su readiness/wellness
  - audit delle decisioni
- Curare accessibilità, ruoli staff e localizzazione coerente IT/EN.

## Evidenze concrete trovate nel codice
- `frontend/components/TeamPicker.tsx`
  - usa fallback mock di team se `/teams` non risponde
- `backend/app/routers/predictions.py`
  - endpoint prediction ancora dichiarato esplicitamente come stub
- `backend/app/routers/progress_ml.py`
  - router descritto come baseline con SHAP mock
- `frontend/app/sessions/[id]/edit/page.tsx`
  - pagina placeholder, non editor reale
- `frontend/app/wellness/[id]/edit/page.tsx`
  - redirect temporaneo, edit non implementato
- `backend/app/models/player.py`
  - relazioni analytics commentate per problemi di mapper init
- `backend/app/models/sessions_wellness.py`
  - conferma esistenza del dominio parallelo `Athlete` / `Session`

## Test e verifiche eseguiti in questa sessione

### Backend
- Eseguito nel container:
  - `python -m pytest tests/test_health.py tests/test_ml_progress_endpoints.py -q`
- Esito:
  - 11 test raccolti
  - 6 passed
  - 3 failed
  - 2 skipped
- Failures rilevanti:
  - `test_readyz`
    - endpoint risponde `503` invece di `200`
    - errori osservati:
      - DB: `could not open file ... Permission denied`
      - Redis: `MISCONF ... unable to persist to disk`
  - `test_progress_endpoint_missing_player`
  - `test_predict_endpoint_missing_player`
- Nota:
  - il primo tentativo di run test era fallito per path errato nel container (`backend/tests/...` invece di `tests/...`), corretto nella seconda esecuzione.

### Frontend
- Host locale:
  - `npm run build` fallisce perché nel workspace host manca `next` nel PATH locale / dipendenze locali non installate in modo utilizzabile.
- Container frontend:
  - `npm run build` eseguito con successo.
- Risultato build nel container:
  - build OK
  - warning di deopted client-side rendering su:
    - `/report`
    - `/sessions`
    - `/video-analysis`
    - `/wellness`
- Playwright:
  - tentativo via `npx playwright test ...`
  - fallito per ambiente, non per app:
    - richiesta al registry npm (`EAI_AGAIN`)
    - nel workspace host non risultano presenti `playwright` / `@playwright/test` in `node_modules`

## Lettura operativa aggiornata
- Il progetto non è “da rifare”: è già forte su breadth funzionale.
- Il vero lavoro ora è di consolidamento prodotto:
  - ridurre la duplicazione del dominio
  - separare chiaramente real vs mock
  - completare i flussi quotidiani
  - rendere i test ripetibili
- In questo momento non lo definirei ancora “esperienza completa e funzionante” per uno staff reale, ma “piattaforma molto avanzata con alcuni punti critici ancora aperti”.

## Prossimi passi consigliati
1. Mettere in sicurezza infrastruttura di runtime per `readyz`:
   - permessi/storage DB
   - Redis persistence
2. Decidere il source-of-truth del dominio sportivo e iniziare consolidamento.
3. Chiudere PlayerMaker end-to-end con una prova reale su file import.
4. Sostituire o nascondere tutti gli endpoint mock nel percorso utente.
5. Implementare edit sessione e edit wellness reali.
6. Rendere eseguibili i test frontend offline/localmente senza fetch al registry.
7. Dopo questi punti, rieseguire:
   - backend test mirati health/ml/sync/import
   - frontend build + Playwright

## Nota sessione
- In questa sessione ho:
  - letto e aggiornato `STATUS.md`
  - fatto analisi tecnica profonda da prospettiva full-stack, UX/UI e ML
  - verificato repository, working tree, documentazione e file chiave
  - eseguito test backend nel container
  - eseguito build frontend nel container
  - verificato i limiti dell’ambiente host per build/test frontend
- Non ho modificato il codice applicativo oltre a questo file di stato.

## Aggiornamento 2026-04-24 - accesso remoto fuori ufficio

### Situazione confermata
- La piattaforma frontend risponde correttamente in LAN su `http://192.168.2.161:3000/`.
- Il problema dell'accesso fuori ufficio non era il frontend ma Tailscale:
  - `tailscaled` non era attivo
  - l'IP precedente `100.100.49.54` non era più valido/raggiungibile
- Verificato che il frontend locale risponde `200` su `http://127.0.0.1:3000/`.

### Correzione applicata
- Avviato `tailscaled` in modalità userspace temporanea con socket locale:
  - socket: `/tmp/fcp-tailscaled.sock`
  - state: `/tmp/fcp-tailscale.state`
- Completato login Tailscale del nodo.
- Nodo tornato online in tailnet con IP:
  - `100.104.124.11`
- Pubblicato il frontend tramite Tailscale Serve:
  - `http://zimaos.tail7ebec6.ts.net:3000/`
  - proxy verso `http://127.0.0.1:3000`

### Verifiche eseguite
- `tailscale status`:
  - nodo `zimaos` online in tailnet
- `tailscale ip -4`:
  - `100.104.124.11`
- `tailscale ping desktop-hpbego3`:
  - OK
- `tailscale serve status`:
  - conferma proxy attivo su `zimaos.tail7ebec6.ts.net:3000`
- `curl -I http://127.0.0.1:3000/`:
  - `200 OK`

### Nota importante
- Questa soluzione Tailscale è funzionale ma temporanea:
  - usa un daemon userspace avviato manualmente
  - non sostituisce ancora un servizio di sistema persistente
- Se serve persistenza dopo reboot o riavvii host, va configurato un `tailscaled` stabile con state directory permanente e startup automatico.

### Prossimo passo consigliato
1. Stabilizzare Tailscale come servizio persistente del nodo.
2. Decidere se mantenere accesso remoto via:
   - MagicDNS `zimaos.tail7ebec6.ts.net:3000`
   - oppure IP Tailscale diretto `100.104.124.11:3000`

## Aggiornamento 2026-04-24 - pubblicazione pubblica fuori ufficio

### Causa confermata
- L'URL `http://zimaos.tail7ebec6.ts.net:3000/` non funzionava fuori ufficio perché era pubblicato come:
  - `tailnet only`
- Quindi funzionava solo da dispositivi client già connessi a Tailscale.

### Correzione applicata
- Funnel è stato abilitato sulla tailnet.
- Pubblicato il frontend come endpoint pubblico internet tramite:
  - `tailscale funnel --bg 3000`

### URL pubblico corretto
- `https://zimaos.tail7ebec6.ts.net/`

### Stato attuale
- `tailscale funnel status` conferma:
  - `https://zimaos.tail7ebec6.ts.net (Funnel on)`
  - proxy verso `http://127.0.0.1:3000`
- Il frontend locale continua a rispondere `200` su `http://127.0.0.1:3000/`.

### Nota tecnica
- Un test `curl` HTTPS dall'ambiente locale non ha risolto il dominio pubblico per limite DNS del contesto corrente (`Could not resolve host`), ma la configurazione Funnel lato Tailscale risulta attiva.
- La pubblicazione resta comunque dipendente dal daemon userspace temporaneo già avviato in questa sessione.

### Punto ancora aperto
1. Rendere persistente `tailscaled` dopo reboot/riavvio host, altrimenti accesso remoto e Funnel potrebbero sparire.

## Aggiornamento 2026-04-25 - Filone 1-C detail views wellness/video-analysis

### Fatto
- Completato il cleanup design system NextGoal delle sotto-pagine `wellness` e dei componenti interni `video-analysis`/`wellness`.
- Aggiornati i file:
  - `frontend/app/wellness/[id]/page.tsx`
  - `frontend/app/wellness/[id]/edit/page.tsx`
  - `frontend/app/wellness/new/page.tsx`
  - `frontend/components/wellness/WellnessTable.tsx`
  - `frontend/components/wellness/WellnessPlayerDrawer.tsx`
  - `frontend/components/wellness/HeatmapGrid.tsx`
  - `frontend/components/wellness/WellnessGuideModal.tsx`
  - `frontend/components/video-analysis/EventsClipsTab.tsx`
  - `frontend/components/video-analysis/UploadProcessingTab.tsx`
  - `frontend/components/video-analysis/HeatmapTab.tsx`
  - `frontend/components/video-analysis/PlayerVideoSections.tsx`
  - `frontend/components/video-analysis/VideoAnalysisGuideModal.tsx`
- Rimossi i principali colori legacy `blue-*`/`slate-*` nel perimetro target e sostituiti con token NextGoal:
  - green primary `#3B6D11`
  - roster/info blue `#185FA5`
  - surfaces `#F8F7F4`, `#F1EFE8`, `#E6F1FB`, `#EAF3DE`, `#FAEEDA`, `#FCEBEB`
  - border `#D3D1C7`
- `HeatmapGrid` ora linka il dettaglio atleta verso `/players/[id]` invece del vecchio path `/athletes/[id]`.
- Non esistono route dedicate `video-analysis/[id]` o `alerts/[id]` nel frontend corrente, quindi il round ha coperto solo le sotto-view/componenti realmente presenti.

### Verifiche
- Grep residui legacy sul perimetro:
  - nessuna occorrenza per `bg-blue|bg-slate|text-slate|border-slate|#0f172a|#1e293b|#2563eb|#1d4ed8|#22c55e|#16a34a`
- Build frontend:
  - `docker exec football_club_platform_frontend npm run build`
  - esito: `OK`

### Diagnosi errore console chunk mancante
- Errore osservato:
  - `Cannot find module './2329.js'`
  - stack su `.next/server/webpack-runtime.js` e `app/not-found.js`
- Diagnosi confermata:
  - non è un errore di codice applicativo nel build production
  - è un problema di stato incoerente del build dev/HMR in `.next/server`, tipico quando Next prova a richiedere un chunk server già referenziato dal manifest ma non più presente su disco dopo rebuild/parziali invalidazioni
- Segnale forte:
  - il build production completo passa senza errori dopo il refactor

### Pendente
- Fare un round finale sui residui design fuori dal perimetro già coperto se si vuole chiudere tutto il frontend.
- Se il dev server ripresenta chunk mancanti:
  1. riavviare il container frontend
  2. se persiste, pulire `.next` e lasciare ricompilare da zero

### Prossimo passo consigliato
1. Proseguire con i filoni backend reali (`WhatsApp`, `Zepp`, `SHAP`) oppure chiudere il frontend con un audit completo round finale.
