# Football Club Platform — Status & Development Context
_Ultimo aggiornamento: 2026-10-07_

## SESSIONE 2026-10-07 — Recupero admin Crema e bootstrap persistente

- Diagnosi prima delle scritture: `admin@crema1908.it` **esisteva già**, attivo,
  ruolo ADMIN, tenant canonico `crema-1908`, creato il 2026-07-11. Quattro utenti
  presenti; nessuna evidenza di tabella auth svuotata. La causa del precedente
  mancato accesso non è dimostrabile dalla sola esistenza dell'account.
- Audit aggregato platform: 4 organizzazioni, 15 squadre, 236 giocatori
  (204 Crema / 32 Aurora), 236 atleti, zero giocatori orfani di squadra,
  961 sessioni, 21.242 wellness_data, 162.000 wellness_readings. Totali
  giocatori/atleti coerenti con baseline documentata; non è una certificazione
  dell'integrità di tutto lo storico. Nessun reset/restore dei dati sportivi.
- Limite trovato nel vecchio `seed_dev_admin.py`: seed manuale, non invocato
  all'avvio, sovrascriveva sempre la password. Ora ritirato esplicitamente.
- Applicata migration `2026_10_07_admin_recovery`: `must_change_password` e
  `auth_version`. Login restituisce token e flag di rotazione; API protette
  bloccate fino al cambio, endpoint `/api/v1/auth/change-password` e form web
  aggiunti. Reset/cambio revocano vecchi access token e refresh web/mobile.
- Bootstrap all'avvio, serializzato con lock transazionale PostgreSQL:
  crea solo l'admin mancante; conserva account/password già presenti; rifiuta
  tenant mancante/diverso e account disabilitato/non privilegiato. Segnala
  esplicitamente la ricreazione per richiedere audit del restore.
- Secret **solo hash bcrypt**, esterno al repo/immagini/volume DB:
  `/DATA/progetti/secrets/nextgoal-admin/crema-admin.json`; directory 0700,
  file 0600. Base e production Compose montano la directory e applicano le
  migration prima dell'API. Il secret va incluso nel backup sicuro dell'host;
  un host nuovo richiede il suo provisioning. Restore a backend acceso:
  riavviare backend per migration/bootstrap. Se manca anche il tenant,
  startup fallisce invece di fabbricare dati e nascondere la perdita.
- Verifiche: 3 test auth isolati passati; PostgreSQL su tabelle TEMP con rollback
  verifica creazione, ripetizione senza duplicati, conservazione password
  cambiata e ricreazione account mancante. Nessuna cancellazione utenti live.
- Smoke HTTP live: login 200 con token; API prima del cambio 403; cambio 200;
  vecchia password/access token/refresh web e mobile 401; squadre dopo cambio
  200. Bootstrap ripetuto conserva nuova password. Reset finale con credenziale
  casuale mantenuta solo in memoria, login 200 e token verificati; plaintext
  scartato. Nessuna password/token riportati in log, file o note.
- Riavvio reale backend: health 200, stesso ID utente, tenant, ruolo, hash,
  auth_version e flag di cambio obbligatorio. Backend e frontend healthy;
  database e altri servizi non ricreati. Ripristinato il tag backend `latest`
  dalla stessa immagine già in uso, perché il tag risultava mancante.
- Frontend: build production/typecheck riusciti usando l'immagine live come
  base e aggiornando solo i tre file auth. Deploy immagine
  `football-club-platform-frontend:admin-recovery-20261007`, referenziata in
  `docker-compose.phase4.yml`; `/login` HTTP 200. Browser E2E non eseguito:
  Chromium non presente nel container di build. Modifiche preesistenti preservate.
- **Pendente concordato con l'utente:** impostare personalmente la password
  temporanea via terminale con input nascosto:
  `docker exec -it football_club_platform_backend python scripts/reset_crema_admin.py --secret-file /run/nextgoal-admin/crema-admin.json`.
  Il comando verifica anche login 200/token senza mostrarli. Il primo login web
  richiederà una password diversa. La credenziale casuale del test non è stata
  conservata né consegnata. Procedura completa: `docs/ADMIN_RECOVERY.md`.

## SESSIONE 2026-10-07 — MinIO init: ciclo di riavvio risolto

- Diagnosi: `football_club_platform_minio_init` terminava con exit 0 ma aveva
  policy runtime `unless-stopped`; il Compose effettivo (`docker-compose.yml`,
  confermato dalle label) non dichiarava una policy per `minio-init`.
  I log ripetevano creazione idempotente bucket e `MinIO bucket ready`.
- Aggiunto esplicitamente `restart: "no"` al servizio `minio-init` e validato
  il Compose. Ricreato esclusivamente questo servizio con `up -d --no-deps
  --force-recreate --no-build --pull never minio-init`, progetto
  `football-club-platform`, usando il plugin Compose di sistema.
- Verifica finale: job **Exited (0)**, restart policy **no**, RestartCount **0**;
  MinIO **healthy**. Gli altri sette container Nextgoal hanno conservato ID,
  StartedAt, RestartCount e mount, e risultano tutti healthy.
- Bucket necessario al runtime: `football-media`, confermato dalle configurazioni
  backend, worker e MLflow (`football-media/mlflow` è il prefisso artefatti).
  `mc stat` prima/dopo conferma bucket presente, 2 oggetti e circa 10 MiB;
  accesso anonimo disabilitato. Nessun oggetto cancellato o riscritto e nessun
  intervento diretto sul volume MinIO; solo il job idempotente richiesto.
- Residuo separato: `mc policy set public` è obsoleto e stampa `Please use
  'mc anonymous'`; il successivo echo maschera il suo fallimento. Non sostituito
  con un comando che renderebbe pubblico il bucket: permessi conservati.
  Prossimo passo eventuale: decidere la policy di accesso voluta e rendere
  esplicita la gestione degli errori del job. Non necessario per chiudere il loop.
- Evidenze: `/DATA/progetti/audit/nextgoal_minio_init_20261007_before.json` e
  `/DATA/progetti/audit/nextgoal_minio_init_20261007_verification.json`.
  Modifiche preesistenti del repository preservate; nessun commit/deploy degli
  altri servizi e nessuna scrittura nel vault Wonder World.

## SESSIONE 2026-08-12 — Home onesta, catalogo reale e stato WhatsApp visibile

### Questionari reali in produzione
- Il producer è migrato a `0009_seed_real_questionnaires`: catalogo attivo
  limitato a `daily_wellness` v1 (5 item `likert5`: `sleep_quality`,
  `fatigue`, `muscle_soreness`, `stress`, `mood`) e `srpe` v1 (un item `rpe`
  `cr10`, 0–10, con testo originale). I reverse sono esattamente su fatigue,
  muscle soreness e stress e restano metadati di scoring: il grezzo non viene
  trasformato. Verificati zero testi Borg e zero risposte seedate.
- Rimossi dal database legacy platform 8 questionari di test, 22 item e 8
  link, con zero response presenti. Lo script fail-closed interrompe la pulizia
  se trova risposte legacy; la migration producer interrompe la sostituzione
  se trova risposte sulle definizioni da cambiare.
- Il catalogo è esposto dal producer, proxyato dal BFF e usato dal modulo
  Questionari: non dipende più dalle vecchie definizioni CRUD di test.

### Home: due baseline separate, gate invariato
- Il BFF restituisce separatamente card oggettive e psicologiche. La home è
  render-only: mostra le card oggettive già prodotte dai dati reali e mantiene
  il burn-in psicologico da 28 giorni come nota secondaria; mostra l'empty-state
  pieno solo quando entrambi i gruppi sono vuoti. BFF non disponibile produce
  uno stato indisponibile onesto, senza fallback inventati.
- La panoramica considera tutte le squadre dell'organizzazione ma confronta
  ogni atleta soltanto con la propria squadra. Il gate è rimasto invariato:
  rapporto `< 0,85` e almeno 3 compagni; nessun calcolo o rilassamento è stato
  aggiunto nel client.
- Smoke live aggregato: 2 organizzazioni controllate; una senza segnali resta
  vuota, una riceve 10 card oggettive; tutte superano il gate e il rapporto
  massimo restituito è 0,23.

### WhatsApp implementato ma intenzionalmente disabilitato
- Aggiunto il contratto capability producer/BFF e lo stato operativo visibile
  nel modulo Questionari: provider, template e stato (`ready`, `disabled`,
  `misconfigured`, `test_only`) senza esporre telefoni o righe raw. In live il
  provider è `disabled`, quindi nessun messaggio è stato inviato.
- Il dispatch ora verifica, prima di risolvere telefono o token, opt-in al
  contatto, consenso al trattamento, consenso art. 9 e consenso del tutore per
  i minori. L'implementazione provider Twilio/360dialog resta disponibile, ma
  l'abilitazione è bloccata fino a credenziali/template reali, DPIA/sign-off DPO
  e consensi effettivi.

### Rollout, rollback e verifiche
- Backup pre-change in `backups/predeploy-20260812-home-questionnaires/`
  (ignorato da Git, file `0600`): `questionnaires.dump` SHA-256
  `12171cc9fb8269a073de04306555a34b77167fdf95400f0e18979a6e4309ac5a` e
  `platform.dump` SHA-256
  `268092b2ceeac2fb9633eca85a6dca20bc3b8fe196802e81cd92a86ce14983c4`.
  Create anche immagini rollback pre-change con tag
  `rollback-20260812-pre-home-fix`.
- Test producer: 6 unitari e 17 integrazione PostgreSQL passati. Backend: 37
  test passati. TypeScript e gate statico Phase 4 verdi. E2E Docker isolato
  finale: build production, gate readiness/baseline/Phase 4 e Playwright 16/16;
  verificato che ID e start time della produzione non cambiassero durante il
  test. Secret-store gate, health HTTP e log post-rollout: OK.
- Pendenti deliberati: nessuna risposta wellness va seedata; il pilota e i
  dispatch WhatsApp restano vietati finché i gate legali, i consensi reali e
  la configurazione del provider non sono completati.

## SESSIONE 2026-08-11 — Producer pulito e rosa pseudonima riconciliata

### Backup e rollback verificati
- Con autorizzazione esplicita, creato il backup pre-distruttivo in
  `backups/pre-pilot-producer-recreate-20260811T143114Z/` (directory ignorata
  da Git, file `0600`). `producer.dump` custom-format: 194.426 byte, 132 voci
  catalogo, SHA-256
  `374777b2f1d749f385d82687ae113959f63bb7b20759d90466089032dd602506`.
  `globals.sql`: 1.486 byte, SHA-256
  `16467181f300537531c4e055d1124cc3ce32666539aedd354d344470ea1acc5d`.
- Il manifest locale documenta stato pre-change e rollback. Le copie
  temporanee dentro PostgreSQL sono state rimosse dopo il confronto checksum.

### Ricreazione controllata
- Fermati soltanto `nextgoal-questionnaires-app-1` e worker; provider WhatsApp
  verificato `disabled` e zero connessioni DB prima del drop.
- Droppato e ricreato esclusivamente il database logico
  `nextgoal_questionnaires`. Container PostgreSQL, volume, Redis e intero stack
  platform sono rimasti invariati. Ruoli/privilegi sono stati riapplicati con
  lo script idempotente già montato.
- Le migration dell'immagine live sono ripartite da zero e terminate a
  `0007_identity_forecast_registry`. Pre-provisioning verificati zero Athlete,
  PII restricted, consensi, response, wearable, score, dispatch e
  questionnaire. La Fase 4/Playermaker non è stata deployata in produzione.

### Provisioning rosa
- Aggiunto `backend/scripts/provision_questionnaire_roster.py`: richiede
  `--apply`, frase di conferma esatta e conteggio atteso; usa il contratto
  server-to-server esistente e invia soltanto athlete UUID, team UUID, anno di
  nascita e stato. Non invia nomi, contatti, PII restricted o consensi e non
  stampa identificativi.
- Preflight live: 236 idonei. Apply: **236 provisionati, 0 falliti**. Confronto
  per-record mantenuto in memoria: 236/236 corrispondono esattamente fra
  platform e producer su UUID, team, anno e active; zero mismatch.
- Stato producer finale: 236 Athlete attivi su 15 team; zero identity
  restricted, consent, response, wearable, score, dispatch, questionnaire,
  forecast backtest e forecast point. La coorte legacy/test e le sue 2.874
  righe esistono soltanto nel backup di quarantena e non nel DB operativo.

### Gate e salute finali
- Producer app/core/identity e PostgreSQL healthy; worker running/idle, coda
  `questionnaires` con zero queued/executing/finished/failed. RestartCount zero
  e nessun `ERROR`, `CRITICAL`, traceback o unhandled nei log post-operazione.
- Platform DB/backend/worker/frontend hanno mantenuto gli stessi container ID
  e `StartedAt`; health API e frontend HTTP 200. Anche il container/volume
  PostgreSQL producer è rimasto lo stesso; solo app e worker producer sono
  stati fermati e riavviati come previsto.
- Il gate di riconciliazione è ora soddisfatto, ma **non autorizza il pilota**:
  consenso è zero e ogni dispatch resta vietato fino a DPIA/sign-off DPO,
  consenso esplicito e genitoriale, configurazione dei questionari e successivo
  controllo pre-dispatch.

## SESSIONE 2026-08-11 — Audit rosa pilota: coorte test da quarantinare

### Evidenza live, solo aggregati
- Audit read-only dei due PostgreSQL live, senza stampare nomi, contatti,
  risposte, telefoni o righe raw. Platform: 236 Athlete, tutti collegati a un
  Player attivo e a una squadra; zero Athlete orfani e zero giocatori attivi
  senza Athlete.
- Producer: 56 Athlete, di cui 53 attivi. L'intersezione con la platform è un
  solo UUID; 235 UUID esistono soltanto nella platform e 55 soltanto nel
  producer. Anche sui team: 56 riferimenti producer, uno condiviso e 55 non
  presenti nella platform.
- L'unico UUID condiviso ha zero response, wearable, score, consent e dispatch
  nel producer. Tutti i dati producer esistenti appartengono quindi alla coorte
  dei 55 UUID non condivisi: 1.271 response su 38 Athlete, 805 wearable su 31,
  707 score su 38, 78 consent su 39 e 13 dispatch su 7 (2.874 righe totali).
- La provenienza conferma che non è una rosa reale da abbinare: 803 wearable
  `synthetic-test`, 2 `integration-test` e tutti i 707 score con pipeline
  `dev`. Non esiste nel producer un crosswalk o identificatore sorgente che
  permetta un matching amministrativo attendibile.

### Decisione fail-closed
- Vietato rimappare i 55 UUID test sui giocatori reali: trasferirebbe dati,
  consensi e storico sintetici a persone diverse e contaminerebbe i baseline
  del pilota.
- Il percorso corretto è: backup verificato -> quarantena o ricreazione pulita
  del producer -> provisioning one-way dei 236 UUID platform -> nuovo audit ->
  solo dopo i gate legali, eventuale dispatch. Nessuna di queste scritture o
  cancellazioni è stata eseguita in questa sessione.

### Gate aggiunto
- Creato `scripts/audit_pilot_roster.py`: usa `docker exec psql` senza shell,
  apre soltanto transazioni `READ ONLY`, mantiene gli UUID esclusivamente in
  memoria e stampa JSON aggregato con blocker e azione richiesta. Esce 2 se il
  producer non è pulito/allineato e 0 soltanto per un allineamento esatto.
- Il gate controlla identità, team, integrità platform, righe legate agli UUID
  producer-only e provenance test/dev. Non contiene modalità apply, delete o
  provisioning.
- Test unitari privacy/verdetto: **2/2 passati**; Ruff e `py_compile`: OK. Le
  query live equivalenti hanno prodotto il verdetto atteso
  `quarantine_legacy_test_cohort_before_platform_provisioning`.

### Blocco successivo
- Serve autorizzazione esplicita sulla strategia distruttiva: preferibile
  backup + ricreazione pulita del DB producer se questi dati sono tutti
  disposable; alternativa conservativa, archivio separato verificato e purge
  transazionale della sola coorte test. Fino a quella decisione la
  riconciliazione e ogni dispatch restano bloccati.

## SESSIONE 2026-08-11 — Playermaker staging E2E completato e distrutto

### Import privacy-safe e mapping oggettivo
- Aggiunto un adapter staging dedicato all'export Playermaker: i campi identità
  vengono usati solo transitoriamente come input HMAC e non compaiono negli
  oggetti restituiti, nei report o nei database. Atleti e sessioni ricevono UUID
  stabili e codici sintetici `STG-*`; nessun nome, contatto, data di nascita o
  identificativo sorgente reale viene persistito.
- Il file Excel resta locale e non tracciato; `.gitignore` esclude
  `/imports/playermaker/*.xlsx`. Il runner rifiuta l'avvio se il workbook risulta
  tracciato e ne verifica l'hash prima/dopo.
- Preflight sull'export reale: 31.056 righe lette, 7.271 sessioni selezionate,
  268 pseudonimi, zero righe respinte, periodo 2025-10-01/2026-06-24. Il
  catalogo M0 contiene 93 metriche; 65 colonne erano presenti nell'export e
  hanno prodotto 301.913 valori tecnici validi.
- Il carico canonico oggettivo è ora `external_load_distance`, derivato da
  `total_distance`. `player_load`, RPE e sRPE non vengono fabbricati: restano
  null quando la sorgente non li fornisce. Le metriche tecniche aggiuntive sono
  conservate in `metrics_extra` dopo controllo dei range fisici.

### Pipeline e superfici oneste
- Il loader provisiona la sola coorte pseudonima in entrambi i DB throwaway e
  scrive le sessioni nel producer `core.wearable_session` e nella piattaforma,
  senza questionari o consenso artificiale.
- Scoring e baseline usano il carico esterno misurato. La UI Sessioni mostra
  valori reali e `vs il suo normale` quando ci sono almeno 14 osservazioni;
  per storico insufficiente mostra `baseline in costruzione`. Il vecchio 520
  sintetico non compare.
- Aggiunti migration, job e contratto per il forecast
  `external_load_distance`. Il backtest rolling median su 14 osservazioni è
  realmente eseguito, ma resta `in validazione` e non emette punti futuri:
  manca un calendario futuro delle sessioni, quindi inventare date sportive
  sarebbe scorretto.
- Readiness, wellness, sRPE e feed insight restano `Nessun dato`/cold start,
  come atteso in assenza di questionari. L'assistente ancorato risponde
  `Nessun dato.` e non ricava claim psicologici dai dati Playermaker.

### Isolamento, E2E e teardown
- Aggiunti compose e runner dedicati al progetto Docker
  `nextgoal-playermaker-staging`, con PostgreSQL platform/producer, Redis,
  loader, scoring, backend, frontend e Playwright separati dalla produzione.
  Il workbook è montato read-only soltanto nel loader e il report è aggregato.
- E2E live superato: **1/1 Playwright**, includendo import, scoring, API,
  baseline mature/in costruzione, forecast oggettivo non validato e gate vuoti
  del lato questionari. Suite mirata backend: **16/16**; producer/forecast:
  **16/16**; gate TypeScript, baseline, readiness e Fase 4: OK.
- Teardown completato con `down -v --remove-orphans`: nessun container, volume
  o network staging residuo. Il runner ha confrontato ID e `StartedAt` dei
  container di produzione prima/dopo: invariati. Anche hash e stato non
  tracciato del workbook sono invariati.

### Decisioni e prossimo passo
- Questo è solo un harness ripetibile di staging: non è stato deployato e non
  ha scritto nulla nei dataset del pilota o di produzione.
- Prima di usare nuovi export reali resta necessaria la valutazione giuridica
  applicabile; pseudonimizzazione e assenza di identificatori diretti non
  sostituiscono DPIA, DPO e base giuridica.
- Il prossimo blocco resta quello del pilota: riconciliazione completa rose,
  DPIA/sign-off DPO, consensi espliciti e genitoriali, RFQ device e triage npm.

## SESSIONE 2026-08-11 — Fase 4 completata e verificata, deploy pendente

### Prerequisito Fase 3
- La Fase 3 era già consolidata prima della ripresa: commit funzionale
  `5b97117` (`feat(nextgoal): show individual baselines`) e commit operativo
  `6d26eff` (`ops(nextgoal): deploy phase 3 candidate`). Non è stato creato un
  commit duplicato.

### Loop WhatsApp aggregato
- La pagina Questionari mostra il loop degli ultimi 7 giorni leggendo solo
  `GET /api/v1/questionnaires/dispatch-summary`: inviati, consegnati,
  opt-out, falliti, risposte e tasso. Telefoni, identificativi provider e righe
  raw di `whatsapp_dispatch_log` non entrano nel contratto UI.
- Rimosso il vecchio conteggio risposte fabbricato nel browser. Il frontend
  formatta soltanto il rapporto ricevuto dal server; `delivered=null` resta
  `non disponibile` e, senza target, mostra `nessun invio ancora` senza uno
  0% artificiale.
- Corretto il denominatore producer secondo Contratto 4: target distinto
  `athlete_id × questionnaire_id × session_date`. Retry e più `session_id`
  nello stesso giorno contano una volta. Il BFF ora rifiuta conteggi negativi,
  tassi fuori `[0,1]` ed empty-state incoerenti e scarta campi upstream extra.

### Sezione Insights unica
- La home è ora l'unica sezione `Insights`: `Da notare` contiene il feed gated
  di alert/consigli, `Readiness e proiezione` incorpora la superficie onesta
  della Fase 1 e `Assistente NextGoal` sostituisce una AI libera.
- Le funzioni storiche non sono state eliminate: Registro alert e Consigli/
  confronto restano raggiungibili come strumenti operativi; la vecchia rotta
  `/ml-predictive` reindirizza alla readiness nella sezione unica.
- La navigazione primaria è passata dalle voci piatte a tre gruppi espandibili
  (`Squadra`, `Attività`, `Dati e report`) più `Insights`. Tutte le rotte
  operative restano raggiungibili; Alerts, Consigli e ML non competono più come
  superfici primarie separate.

### Assistente adversarial e fail-closed
- `POST /api/v1/insights/assistant` non usa un LLM né inoltra il prompt: il
  testo seleziona soltanto una vista server-side fissa tra readiness, forecast
  readiness validato e feed gated.
- Richieste su rischio/infortunio, diagnosi/prognosi, probabilità/percentuali e
  causalità ritornano `Nessun dato.`. Identità non riconciliata, contratto
  upstream invalido, baseline insufficiente e forecast senza backtest valido
  falliscono allo stesso modo.
- Le risposte readiness usano solo etichette relative fissate server-side; il
  forecast conserva il caveat d'incertezza. L'assistente non riecheggia mai le
  headline upstream: espone soltanto il numero di card gated ammesse e rimanda
  alla vista validata. Il frontend rende answer/caveat/evidence senza calcoli.

### Verifiche
- Backend/BFF mirati: **29 passati**; Ruff sui file Phase 4: OK.
- Integrazione PostgreSQL reale deduplica dispatch: **1 passata**, inclusi due
  `session_id` e retry sullo stesso target giornaliero; stack e volumi di test
  isolati rimossi al termine.
- Gate frontend readiness, baseline e Phase 4: OK; TypeScript senza emit: OK;
  `git diff --check`: OK; secret-store gate NextGoal: OK.
- Build production Next.js: compilazione/lint/type-check e **26 pagine**
  generate. Suite Playwright combinata Fasi 1-4: **14/14 passati**, inclusi
  nessuna PII/raw dispatch, empty-state senza 0%, assistente adversarial,
  unificazione Insights, raggiungibilità delle funzioni e redirect ML.
- Candidate e test hanno usato porte/stack isolati; nessun container live è
  stato ricreato o riavviato. Nessuna migration schema è richiesta.

### Stato e prossimo blocco
- La Fase 4 è **implementata e verificata ma non deployata**. Dopo il rollout
  coordinato con backup/tag rollback/health-gate/smoke read-only, il redesign
  NextGoal 2.0 sarà chiuso.
- Il baricentro passa quindi ai prerequisiti pilota, da trattare come blocco
  unico: (1) riconciliazione completa dei circa 55 UUID producer mancanti con
  la rosa platform; (2) DPIA e sign-off DPO per dati art. 9 su minori; (3)
  consenso esplicito e genitoriale prima di ogni dispatch; (4) RFQ Alibaba sul
  dato grezzo e scelta device; (5) triage delle 16 vulnerabilità npm legacy.
- Il file operativo Excel Playermaker in `imports/` resta intenzionalmente non
  tracciato. Il restart loop legacy `minio-init` resta manutenzione separata.

## SESSIONE 2026-08-11 — Fase 3 deployata, smoke dati parzialmente bloccato

### Sicurezza pre-deploy e rollback
- Creati i dump custom-format in `backups/predeploy-20260810-phase3/` prima di
  ricreare servizi applicativi. `platform.dump` (15.624.957 byte) SHA-256
  `da14af121a0d12678118d6f970175b97e34bd3a40f80095dbc355adb8bbbce4e`;
  `questionnaires.dump` (189.015 byte) SHA-256
  `a6a80e1117465d99f44e3795c5b6fe4aaf3a1fc24707292d0799593756b2bcb3`.
  `pg_restore --list` li ha validati con 673 e 132 voci di catalogo.
- Congelate tutte le immagini live Fase 2 con tag
  `rollback-20260810-pre-phase3`: producer app/worker, platform
  backend/worker/frontend. Nessun rollback e' stato necessario: tutti gli
  health-gate sono passati.

### Rollout coordinato
- PostgreSQL e Redis di entrambi gli stack sono stati sottoposti a `up -d`
  idempotente e gate `pg_isready`/`PING`; non sono stati ricreati e gli
  `StartedAt` sono rimasti invariati. Nessuna migration Fase 3 era richiesta.
- Producer questionari aggiornato prima della piattaforma. Immagini immutabili
  `phase3-20260811`: app
  `26cb92976d07`, worker `c0dcf9dd11ca`. API healthy con DB core/identity
  corretti; un worker RQ registrato `idle`, scheduler attivo, zero job falliti.
- Platform aggiornata in ordine backend/BFF -> worker -> frontend. Immagini
  immutabili: backend `2ffcc08de900`, worker `e0ef4ef91b5d`, frontend
  `16ab571276a2`. Tutti healthy, `restart=0`; endpoint `/healthz` e frontend
  live HTTP 200. Il frontend usa `docker-compose.phase3.yml`, senza bind-mount
  o build al boot.
- Controllo log dal rollout su producer app/worker e platform
  backend/worker/frontend: zero match `ERROR`, `CRITICAL`, traceback o
  eccezioni non gestite. Il restart loop legacy di `minio-init` e' invariato e
  resta fuori scope.

### Smoke live read-only
- Nessun `compose up` E2E/post-deploy. Lo smoke browser one-off ha interrogato
  esclusivamente le porte live e un contesto staff effimero; nessun dato
  applicativo e' stato scritto. Il container one-off e i file token temporanei
  sono stati rimossi.
- Il matching read-only ha rilevato **un solo atleta UUID condiviso** tra i 236
  Athlete platform e i 56 Athlete producer. Ha 91 entry Wellness platform ma
  **zero giorni wellness nel producer**. Sul soggetto realmente condiviso il
  BFF ha risposto 200 e la UI live ha renderizzato 91 gruppi baseline con
  `wellness_index -> Nessun dato`, senza baseline o z-score inventati.
- Un GET separato sul producer live, su un record pseudonimo con storico >=15
  giorni, ha confermato il contratto deployato: cold-start
  `wellness_index current=2.0 / baseline_ready=false`; relativo
  `current=2.0 / below`; data senza rilevazione `current=null` e direzione
  null. Questo prova il producer, ma non viene presentato come smoke UI
  tenant-linked.
- Di conseguenza lo smoke richiesto `vs il suo normale` + valore e `Baseline in
  costruzione` **non e' dimostrabile end-to-end su un atleta reale condiviso**
  finche' la rosa non viene riconciliata. Non sono stati creati mapping o dati
  sintetici per forzare il passaggio. Il deploy resta live perché nessun
  health-check e' fallito; il blocco e' amministrativo/dati, non runtime.

### Pendente / prossimo passo
1. Riconciliare amministrativamente gli UUID dei 55 Athlete producer con la
   rosa platform, preservando pseudonimizzazione e tenant.
2. Rilanciare `frontend/scripts/smoke-phase3-live.mjs` su un atleta condiviso
   con storico per chiudere il gate UI relativo/cold-start/no-data.
3. Restano separati il triage delle 16 vulnerabilita' npm legacy e la
   manutenzione di `minio-init`.

## SESSIONE 2026-08-10 — Fase 3 baseline individuale implementata e verificata

### Base versionata prima della Fase 3
- Come prerequisito, l'intero worktree deployato delle Fasi 1-2 e' stato
  controllato con secret gate e `git diff --check`, quindi committato in
  `386b0bb` (`feat(nextgoal): deliver phases 1 and 2`). Il file operativo Excel
  Playermaker in `imports/` e' rimasto intenzionalmente non tracciato.

### Contratto backend uniforme
- Il producer espone indice e componenti wellness, `srpe_load`,
  `sprint_distance` e `acwr_ewma` con un solo `MetricVsBaseline`:
  `code/current/baseline_mean/baseline_sd/z/vs_normal/baseline_ready`.
  `vs_normal` usa solo `below/within/above`; calcolo e classificazione restano
  server-side. Aggiunto `as_of` per ricostruire il confronto alla data della
  rilevazione o sessione.
- Blindati gli stati avversi: `current=null` non porta relativo; baseline non
  pronta espone solo il grezzo; baseline piatta (`sd=0`) espone `z=null` e
  `within`. I validator Pydantic del producer e del BFF rifiutano combinazioni
  disoneste.
- Lista/dettaglio Wellness e dettaglio Sessione incorporano lo stesso
  contratto per atleta/data. Un upstream assente o malformato fallisce chiuso
  in metriche core `Nessun dato`, senza nascondere la risorsa primaria. Le
  letture di pagina sono deduplicate e limitate a 8 chiamate concorrenti.

### Superficie frontend condivisa
- Creato un unico `BaselineMetricGroup` per wellness, carico e sprint. Espone
  sempre icona + testo (`sotto/entro/sopra il suo normale`), mai solo colore e
  mai lo z-score. Il valore assoluto e il normale personale restano nel
  `details` accessibile; non appaiono isolati nella superficie.
- Cold-start: valore grezzo con `Baseline in costruzione`. `current=null`:
  `Nessun dato`. Il componente e' render-only e non contiene alcun calcolo di
  baseline o fallback locale.
- Le liste Wellness/Sessioni e i rispettivi dettagli sono state migrate allo
  schema unico; rimossi dalla superficie i vecchi assoluti isolati di
  load/RPE/wellness.

### Verifiche e runtime
- Test producer mirati: **14 passati**; integrazione PostgreSQL reale del
  contratto: **1 passata**. Test BFF/platform mirati: **14 passati**, inclusi
  limite di concorrenza e rifiuto di identita' upstream incoerente.
- `npm run test:baseline-ui`: OK; TypeScript senza emit: OK. E2E Docker isolato:
  build production Next.js completa, gate readiness **83 file / 10 consumer**,
  gate baseline OK e Playwright **11/11 passati**.
- Il runner ha confermato ID e `StartedAt` invariati per tutti i container di
  produzione. La Fase 3 e' **verificata ma non deployata**; nessuna migration
  dati e' richiesta.

### Pendente / prossimo passo
1. Eseguire rollout coordinato Fase 3 di producer questionari, backend/worker
   platform e frontend con backup, tag rollback, health-gate e smoke live.
2. Completare la riconciliazione amministrativa della rosa prima del pilota.
3. Trattare separatamente le 16 vulnerabilita' npm legacy e il restart loop
   noto di `minio-init`.

## SESSIONE 2026-08-10 — Fase 2 deployata e verificata end-to-end

### Ripresa dopo la caduta di connessione
- Alla ripresa, il runtime era gia' avanzato oltre il punto ancora riportato
  nello status del 9 agosto: backup, tag rollback, build e rollout Fase 2 erano
  stati completati prima della disconnessione. Non sono state ripetute
  operazioni live gia' concluse; sono stati ricostruiti e verificati i passaggi
  tramite artefatti, digest immagini, metadati e health dei container.
- Backup pre-deploy presenti in `backups/predeploy-20260810-phase2/`:
  `platform.dump` SHA-256
  `42af7bfd6cade241574138cba3914e99060d4ce9335ec32f97b6095c06587de3`
  e `questionnaires.dump` SHA-256
  `9a7a80e1bdcda14c3ebb4ad4f1f3548226f53957da6966c222b1e89cc781be65`.
  Entrambi sono stati validati con `pg_restore --list` in un container
  PostgreSQL: rispettivamente 673 e 132 righe di catalogo.
- Tag rollback pre-Fase 2 presenti per app/worker questionari e
  backend/worker/frontend platform:
  `rollback-20260810-pre-phase2`. I tag immutabili Fase 2 sono presenti come
  `phase2-20260810`.

### Runtime Fase 2
- Producer questionari app/worker live sulle immagini Fase 2; app healthy e
  worker RQ registrato, idle, con zero job falliti.
- Backend BFF e worker platform live sulle build Fase 2 e healthy. Il frontend
  usa l'overlay immutabile `docker-compose.phase2.yml` e l'immagine
  `football-club-platform-frontend:phase2-20260810`; e' healthy sulla porta
  3000.
- Health reali verdi: producer `/health`, platform `/healthz` e frontend HTTP.
  Nessuna migration aggiuntiva era richiesta dalla Fase 2.
- Controllo log dal rollout su producer app/worker, platform backend/worker e
  frontend: nessun `ERROR`, `CRITICAL`, traceback o errore non gestito.

### Gate post-deploy
- Eseguito `./scripts/run_nextgoal_e2e.sh` con stack Docker completamente
  isolato `nextgoal-e2e`. La build production Next.js ha compilato, eseguito
  lint/type-check e generato 26 pagine.
- Gate statico readiness: **OK**, 82 file scansionati e 10 consumer verificati.
- Playwright combinato: **9/9 passati** — 5 scenari home insight-first Fase 2 e
  4 scenari readiness/forecast Fase 1.
- Il runner ha confrontato ID e `StartedAt` di tutti i container di produzione
  prima e dopo gli E2E: nessun container live e' stato ricreato o riavviato.
  Lo stack, la rete e i volumi E2E sono stati rimossi al termine.
- Smoke read-only sul flusso live producer -> BFF con staff e atleta reali,
  senza stampare token o PII: feed HTTP 200, `cold_start=true`,
  `days_remaining=28`, zero card; readiness HTTP 200 e
  `state=insufficient_data`; forecast HTTP 200, `status=baseline`,
  `days_remaining=28`, zero punti. Confermato che nessun output viene
  fabbricato in assenza di baseline.

### Decisioni e pendente
- La Fase 2 e' ora **deployata e chiusa**; la home insight-first puo' restare
  live mantenendo i gate conservativi server-side e il fallback fail-closed.
- Non tarare soglie su dati sintetici o durante il cold-start. Rivalutarle solo
  dopo sufficiente accumulo Crema, preservando baseline individuale,
  persistenza 3/5, cap per atleta e linguaggio associativo.
- Prima del pilota completo resta la riconciliazione amministrativa della rosa:
  il runtime contiene ancora il solo Athlete pseudonimo creato per lo smoke.
- Restano separati dal deploy: triage delle 16 vulnerabilita' npm legacy e
  consolidamento/commit del worktree Fasi 1-2, attualmente intenzionalmente
  non committato salvo il commit precedente gia' presente.
- Il container one-off legacy `minio-init` continua il restart loop gia' noto;
  MinIO e gli altri servizi sono healthy e il difetto non ha bloccato il
  rollout, ma va corretto in manutenzione separata.

## SESSIONE 2026-08-09 — Fase 2 home insight-first implementata e verificata, deploy pendente

### Fatto
- Sostituito il gate insight monogiornaliero abbozzato in
  `nextgoal-questionnaires/services/honest_insight_service.py` con un motore
  backend-only individualizzato. Valuta: carico esterno alto con wellness in
  calo, singole componenti wellness sotto il normale, divergenza sRPE/carico
  esterno e ACWR in salita con wellness in calo.
- Le soglie iniziali sono esplicite e tarabili: finestra 14 giorni, almeno 10
  coppie osservate, effetto `|z| >= 1.0` (divergenza >= 1.5), persistenza in
  almeno 3 degli ultimi 5 giorni, massimo 2 card per atleta e top 10 globale.
  Wellness/componenti richiedono almeno 14 osservazioni precedenti; carico,
  sRPE, carico esterno e ACWR almeno 28. ACWR usa ora il baseline individuale,
  non un riferimento fisso.
- Tutti gli z-score, l'ammissione, la magnitudine e il ranking sono prodotti
  server-side. Le headline usano solo linguaggio associativo (`si accompagna
  a`, `mentre`, `vale un check`) e non contengono formulazioni causali.
- L'overlay è stato reso un contratto tipizzato source/BFF: unità `z_score`,
  esattamente due serie, label e punti datati. Il BFF rifiuta payload malformati
  e anche un feed `cold_start=true` che contenga card.
- Il BFF continua a risolvere il nome solo nel tenant autorizzato, abbrevia il
  nome e scarta card cross-tenant; nessun telefono o log grezzo entra nel
  contratto.
- Trasformata la home in `Oggi / Da notare`: card in ordine ricevuto, headline,
  mini-overlay SVG accessibile, tabella screen-reader e link al drill-down
  atleta. Rimossi dalla superficie primaria KPI/menu/alert che rendevano la
  home un indice di moduli; i moduli esistenti e il dettaglio atleta non sono
  stati riscritti.
- Stati onesti gestiti senza fallback: `Nulla di rilevante oggi`, cold-start
  con `days_remaining`, BFF non disponibile senza card e assenza di squadra
  autorizzata senza fabbricare un feed. Il frontend non applica `filter`,
  `slice`, ranking o calcoli di ammissione alle card ricevute.

### Verifiche
- PostgreSQL Compose reale con dati sintetici:
  `tests/integration/test_honest_insights.py` **9/9 passati**. Coperti burn-in,
  nessuna card per deviazione singola, persistenza oltre soglia, overlay a due
  serie, headline non causale, baseline obbligatorio, ranking e cap <=2.
- API producer: **6/6 passati**; BFF platform: **9/9 passati**, incluso nome
  tenant-safe e rifiuto di card durante cold-start.
- Ruff producer/BFF: OK. `npx tsc --noEmit --incremental false`: OK.
  `git diff --check`: OK. Build production Next.js: compilazione, lint,
  type-check e 26 pagine generate.
- Playwright nell'immagine ufficiale pinnata
  `mcr.microsoft.com/playwright:v1.56.1-noble`: **5/5 passati** contro un
  container del build Fase 2 isolato. Coperti numero esatto di card ricevute,
  due serie, drill-down, empty, cold-start/mobile, BFF fail-closed e nessuna
  richiesta/fabbricazione di feed senza squadra autorizzata.

### Stato runtime e deploy
- La Fase 2 **non è stata deployata**. Il frontend live è stato esplicitamente
  riportato al tag `football-club-platform-frontend:rollback-20260809-phase1`
  ed è healthy; smoke ZimaOS su porta 3000 passato. Il container temporaneo
  Fase 2 usato dagli E2E è stato arrestato e rimosso.
- Durante il primo E2E, `docker compose run e2e` ha seguito `depends_on` e ha
  ricreato il frontend perché il tag `latest` era cambiato. L'operazione è
  stata interrotta e il frontend Phase 1 ripristinato dal tag rollback. Per i
  test del candidate usare direttamente `docker run` sulla rete Compose, non
  il servizio `e2e` con `depends_on`.
- L'immagine `football-club-platform-frontend:latest` contiene il candidate
  Fase 2 finale. Le immagini runtime questionari app/worker non sono state
  ricostruite né ridistribuite; esiste solo l'immagine one-off
  `nextgoal-questionnaires-test` usata per lint/integrazione. Nessuna migration
  è stata aggiunta o eseguita per la Fase 2.
- Il backend platform è bind-mounted con reload nel Compose di sviluppo: il
  controllo BFF più stretto può essere già ricaricato, ma la home Phase 1 live
  non consuma il feed insight. Fare comunque il rollout Fase 2 coordinato prima
  di esporre la nuova home.

### Pendente / prossimo passo
1. Prima del deploy Fase 2, taggare nuovamente le immagini runtime correnti,
   eseguire backup DB disciplinare e costruire in modo coordinato questionari
   app/worker, platform backend e frontend.
2. Rollout con health-gate: questionari app + worker prima, quindi BFF/platform,
   infine frontend. Non avviare la home nuova contro il producer Phase 1.
3. Eseguire post-deploy sia i 5 E2E home insight-first sia i 4 E2E readiness
   Phase 1; smoke manuale su atleta reale e conferma empty/cold-start.
4. Tarare le soglie solo dopo avere abbastanza dati Crema, preservando
   baseline, 3/5, cap e linguaggio associativo come invarianti conservative.

## SESSIONE 2026-08-09 — Fase 1 chiusa: E2E Docker e deploy coordinato verde

### Fatto
- Aggiunto il servizio Compose one-off `e2e` sulla rete
  `football_club_platform_network`, con immagine ufficiale
  `mcr.microsoft.com/playwright:v1.56.1-noble` pinnata alla versione esatta di
  `@playwright/test` nel lockfile. Le dipendenze npm vivono nel volume
  `e2e_node_modules`: nessun browser, pacchetto nativo o `install-deps` è stato
  installato sull'host e non è stato usato `sudo`.
- Playwright usa `PLAYWRIGHT_BASE_URL=http://frontend:3000` e non avvia un
  secondo `next dev` quando riceve una base esterna. Il frontend ha ora un
  health-check Compose; `e2e` parte solo dopo frontend e BFF sani.
- La spec prepara una sessione staff autorizzata isolata e copre i quattro
  casi Phase 1: forecast validato con banda crescente, baseline con conteggio,
  modello non validato senza punti e BFF 503 con fail-closed `Nessun dato`.
  Il comando e2e esegue prima anche la scansione di tutti i 10 consumer.
- Eseguito pre-deploy secret check senza stampare valori: entrambi i `.env`
  ignorati da Git, permessi `600`, token minimi presenti e token ritirato
  assente dal codice.
- Prima di migration/build sono stati creati tag rollback per platform
  backend/worker/frontend e questionari app/worker. Creato backup PostgreSQL
  custom-format di entrambi i DB in `backups/predeploy-20260809-phase1/`,
  validato con `pg_restore --list` e checksum SHA-256.
- Migration eseguite in finestra e confermate all'head: platform
  `2026_07_14_pdf_view`, questionari `0007_identity_forecast_registry`.
- Rollout eseguito in ordine: PostgreSQL/Redis -> API questionari/worker RQ ->
  platform BFF/worker -> frontend Next.js. Ogni passaggio ha superato il
  proprio health-gate. Il worker questionari è visibile in Redis e i job
  notturni scoring/retention sono entrambi registrati.
- Lo smoke reale ha rilevato intersezione UUID runtime inizialmente zero. È
  stato provisionato tramite il canale pseudonimo dedicato un solo Athlete
  platform (`8eafd3f8-af0d-54a6-ae94-8bca756e972a`), senza PII, consenso o
  risposte, per verificare il BFF live in una vista staff autorizzata.
- Lo smoke ha scoperto `forecast.status=baseline` con
  `days_remaining=null` per un atleta senza dati. Corretto nel producer
  server-side: i giorni mancanti sono ora derivati dalle osservazioni reali
  richieste (28 carichi contigui, 14 osservazioni wellness; 14 per gli altri
  target), mai calcolati dal browser. La micro-release app/worker è stata
  taggata separatamente per rollback e ridistribuita con health-gate.

### Verifiche finali
- `docker compose --profile e2e run --rm e2e`: **4/4 Playwright passati**
  contro il frontend deployato; gate statico **OK**, 81 file e 10 consumer.
- Smoke atleta live via BFF autenticato: nome presente solo nella vista staff,
  readiness `insufficient_data`, perché esplicito, forecast `baseline`,
  `days_remaining=28`, zero punti, nessun telefono/log/campo rischio.
- Test API locali interessati: 8 passati. Test PostgreSQL mirato
  `test_missing_data_returns_honest_empty_states`: passato nel container.
- Health finali: platform DB, Redis, backend/BFF, worker e frontend `healthy`;
  questionari PostgreSQL, Redis e API `healthy`; worker RQ idle e registrato.
- Revisioni finali e health endpoint: entrambe all'head, `/healthz` e
  `/health` restituiscono `ok`. `git diff --check` e TypeScript: OK.

### Backup e rollback
- Platform dump: `platform.dump`, 15,614,165 byte, SHA-256
  `f2477dc6ba684c6cd1855777e9d8890c29af03fd46157e5c376370c8b2766629`.
- Questionari dump: `questionnaires.dump`, 86,228 byte, SHA-256
  `85788800b2721c24d9e1d1b6da97567885b7dbce1d739fa23c593729f37382ce`.
- Tag rollback iniziali: `football-club-platform-{backend,worker,frontend}:rollback-20260809-phase1`
  e `nextgoal-questionnaires-{app,worker}:rollback-20260809-phase1`.
- Rollback della micro-release: `nextgoal-questionnaires-{app,worker}:rollback-pre-days-remaining-20260809`.
- In caso di regressione applicativa ridistribuire i tag; in caso di danno dati
  fermare i writer e ripristinare i dump custom con `pg_restore`. I dump sono
  la rete di sicurezza primaria, non il downgrade Alembic.

### Pendente / prossimo passo
1. Fase 2 implementata e verificata nella sessione successiva sopra; resta il
   rollout coordinato prima di renderla live.
2. Prima del pilota dati, eseguire la riconciliazione amministrativa delle rose
   complete; in questo deploy è stato provisionato intenzionalmente un solo
   atleta per lo smoke.
3. Pianificare il triage delle 16 vulnerabilità npm segnalate dalla build
   legacy (2 moderate, 13 high, 1 critical), separatamente dalla Phase 1.

## SESSIONE 2026-08-09 — Fase 1 UI readiness onesto completata

### Fatto
- Sostituite tutte le superfici legacy che rendevano percentuali o livelli di
  rischio con una superficie condivisa `AthleteReadinessSurface`, collegata
  esclusivamente ai BFF `readiness` e `forecast`. Consumer migrati: ML
  predictive, monitoring, wellness grid/tabella, heatmap, Athlete 360, scheda
  atleta/ML tab, dashboard standard e alternativa, progress e card metriche.
- Ogni superficie mostra stato readiness con icona + testo, sezione `Perché`
  con fattori e direzione rispetto al baseline individuale, e proiezione. Se il
  BFF non risponde o manca il mapping Athlete, fallisce chiuso su `Nessun dato`
  senza fallback numerici.
- Implementato mini-grafico SVG accessibile per forecast validati: linea,
  banda lower-upper, whisker per orizzonte, descrizione screen reader e tabella
  nascosta. Gli stati `unvalidated` e `baseline` non mostrano punti; baseline
  espone i giorni mancanti. Etichetta sempre presente: `Proiezione, non
  predizione certa`.
- Esteso in modo coordinato il contratto forecast source/BFF con
  `days_remaining`, derivato server-side dalla readiness. Nessun calcolo
  readiness o adattamento della banda viene eseguito nel browser.
- Aggiunta risoluzione tenant-safe Player -> Athlete tramite endpoint già
  predisposto e cache in-memory delle Promise per evitare richieste duplicate
  nelle viste roster. I nomi arrivano solo dalle API piattaforma autorizzate;
  telefono e log grezzi non entrano nei componenti.
- Conservati drill-down e moduli esistenti. Aggiornate le guide e la home per
  eliminare il linguaggio legacy; monitoring conserva i consigli e il
  confronto squadra dietro espansione.
- Aggiunto gate `npm run test:readiness-ui`: scansione ricorsiva degli output
  vietati/calcoli client, verifica della presenza del componente condiviso in
  10 consumer e dei requisiti forecast/accessibilità. Riscritta la spec
  Playwright ML con casi validated, unvalidated, baseline e BFF unavailable.

### Verifiche
- `npm run test:readiness-ui`: OK, 81 file scansionati e 10 consumer verificati.
- `npx tsc --noEmit`, `git diff --check`: OK.
- Build Next.js 14 completa: compilazione, lint/type-check integrati e 26 pagine
  statiche generate.
- Test BFF platform: 8 passati.
- Test API servizio questionari in Compose: 6 passati.
- Test PostgreSQL mirato `test_missing_data_returns_honest_empty_states`:
  passato; conferma forecast baseline senza punti e `days_remaining=28`.
- Playwright spec presente ma non eseguita su questo host: Chromium e headless
  shell sono stati scaricati, ma ZimaOS non include le librerie native richieste
  e `sudo playwright install-deps` richiede password. Il fallimento avviene al
  launch del browser, prima dei test applicativi.

### Decisioni
- Il frontend tratta readiness e forecast come read model opachi: coordina il
  rendering, non ricostruisce soglie, stati, punti o intervalli.
- Una banda non conforme non viene corretta o allargata artificialmente lato
  client; il producer validato resta responsabile dei valori lower/upper.
- `validated` senza punti degrada a `Nessun dato`, non a una linea sintetica.

### Pendente / prossimo passo
1. Chiuso dalla sessione successiva riportata sopra: E2E Docker e deploy sono
   verdi; la Fase 2 può procedere mantenendo i moduli in progressive disclosure.

## SESSIONE 2026-08-09 — Prerequisiti NextGoal 2.0 pre-Fase 1 chiusi

### Fatto
- Confermato che gli Athlete della platform usano UUID: lo stesso
  `athlete_id` viene ora propagato al servizio questionari, senza tabella di
  mapping. `PUT /internal/provisioning/athletes/{id}` fa upsert idempotente dei
  soli `athlete_id`, `team_id`, `birth_year`, `active`; PII e consenso non
  fanno parte del payload.
- Le mutazioni Player create/update/profile/deactivate aggiornano l'Athlete
  locale e tentano il provisioning. La rimozione imposta `active=false`, senza
  delete. `POST /api/v1/questionnaires/provisioning/teams/{team_id}` è il retry
  amministrativo idempotente per riconciliare un'intera rosa.
- Aggiunta migration `0007_identity_forecast_registry`: storico append-only
  `core.forecast_backtest`, punti con banda in `core.forecast_point`, indici e
  view `core.forecast_validation` sull'ultimo esito per target/modello.
- L'API forecast usa l'esito più recente del target: `passed=true` rende i
  punti; un backtest successivo fallito li fa sparire automaticamente con
  `status=unvalidated, points=[]`. In burn-in resta `baseline`.
- Separato il vecchio secret condiviso: `BFF_READ_API_KEY` autorizza solo le
  letture aggregate/auditate; `PROVISIONING_API_KEY` solo l'upsert pseudonimo.
  Il token staff non è più presente nella platform e viene respinto sugli
  endpoint BFF.
- Ruotati i token applicativi e le password dei ruoli PostgreSQL. I valori sono
  persistiti nei due `.env` ZimaOS/Compose ignorati da Git, permessi `600`, e
  non sono stati mostrati. Aggiunti script di rotazione/verifica e procedura in
  `docs/nextgoal-2.0/05-prerequisites-and-secret-rotation.md`.

### Verifiche e runtime
- Suite locale servizio questionari: 35 test passati, 54 integrazioni DB
  ignorate fuori Compose. Suite PostgreSQL completa: 54 passati, coverage 79%.
- Test BFF platform: 8 passati. Ruff sui file questionari e del BFF,
  `git diff --check`, shell syntax: OK.
- Verificati su runtime: health source/platform 200; migration DB
  `0007_identity_forecast_registry`; token read valido -> 404 su UUID assente;
  token staff sul canale read -> 401; richieste senza token a forecast e
  provisioning -> 401.
- App/worker/scheduler questionari e backend platform ricostruiti o ricreati
  dopo la rotazione; token presenti nei rispettivi scope e coppie coincidenti.

### Decisioni
- Provisioning e consenso restano transazioni e responsabilità separate. Il
  trigger DB continua a rifiutare risposte senza consenso art. 9; il dispatch
  senza opt-in non crea token né contatta il provider.
- Il producer P0 deve inserire ogni backtest, inclusi i fallimenti: il registry
  non conserva il concetto pericoloso di “passato almeno una volta”.

### Pendente / prossimo passo
1. Avviare Fase 1 UI su tutti i consumer legacy di “Rischio %”, usando solo i
   contratti readiness/forecast ora protetti e senza output non validati.
2. Poi Fase 2 home insight-first; le Fasi 3 e 4 restano progressive disclosure,
   non una riscrittura dei moduli funzionanti.

## SESSIONE 2026-08-08 — Contratto backend/BFF NextGoal 2.0 pre-Fase 1

### Fatto
- Implementato nel servizio pseudonimo `nextgoal-questionnaires` il contratto
  backend per readiness, metriche individuali vs baseline, forecast e feed
  insight. Readiness, fattori e gate sono calcolati server-side; il client non
  puo' inventare stati o allentare soglie.
- Nuovi endpoint source: `GET /athletes/{id}/readiness`, `/metrics`,
  `/forecast`, `GET /insights/today` e
  `GET /questionnaires/dispatch-summary`.
- Il burn-in readiness richiede 28 carichi contigui e almeno 14 osservazioni
  wellness precedenti. Le card richiedono baseline pronta, dati completi,
  readiness amber/red, wellness z <= -1 e ACWR fuori 0.8-1.3; testo sempre non
  causale con “vale un check”.
- Non esiste ancora un registry P0 con backtest passato: il forecast restituisce
  onestamente `baseline`/`unvalidated`, `model=null` e sempre `points=[]`.
- Aggiunta migration `0006_dispatch_target_identity`: il log append-only salva
  `session_date`/`session_id`; retry e reissue vengono aggregati una volta per
  `(athlete_id, questionnaire_id, session_date, session_id)`. Le righe legacy
  sono escluse dal denominatore. `delivered=null` finche' non esiste callback
  provider verificato.
- `DispatchService` persiste il target senza aggiungere telefoni o PII. Il BFF
  inoltra l'UUID utente via `X-Staff-Actor-ID`; readiness, metriche, forecast e
  insight producono audit art. 9 per atleta.
- Implementato BFF tenant/role-gated nel backend principale sotto gli endpoint
  esatti `/api/v1/...`. I nomi abbreviati vengono aggiunti solo dopo il join
  tenant-safe con Player; telefoni e log raw non entrano nelle response.
- Il client server-to-server usa timeout, errori sanitizzati e fallisce chiuso
  con 503 se URL/secret mancano. Configurati Compose dev/prod e collegamento dev
  `host.docker.internal:8080` con `host-gateway`.
- Corretto `RoleChecker`: con le postponed annotations FastAPI interpretava
  `current_user` come query e produceva 422; ora tutte le route staff tornano a
  dipendere realmente da `get_current_user` (smoke senza bearer: 401).
- Rimossi i fallback fittizi emersi dalla discovery: load 520, RPE 6.4, conteggi
  atleta sintetici, readiness calcolata nel browser e percentuali/30-60-90d ML
  inventate. In loro assenza la UI mostra “Nessun dato” o “In validazione”.
- Documentato il contratto in
  `docs/nextgoal-2.0/04-backend-bff-contract.md` e nel README del servizio.

### Verifiche e runtime
- Suite unit servizio questionari: 32 passed; nuovi test API: 5 passed.
- Suite PostgreSQL completa: 52 passed; test mirati contratto aggiornato:
  4 passed, coverage 91% sul servizio honest insight.
- Test BFF/RBAC/tenant/errori: 6 passed.
- Build Next.js 14 completa: compilazione, lint, type-check e 26 pagine statiche
  completati senza errori.
- Ruff sui file del contratto (piu' `dependencies.py` ignorando i tre warning
  modernize preesistenti UP007/UP038) e `git diff --check`: OK.
- Round-trip finale Alembic base/head eseguito dopo i test. Stato DB finale:
  revision `0006_dispatch_target_identity`, atleta/response/audit/dispatch tutti
  a zero; nessun fixture sintetico residuo.
- App e worker questionari ricostruiti/riavviati; `/health` 200. Backend
  principale ricreato con BFF attivo; collegamento server-to-server verificato
  (richiesta autenticata a UUID inesistente -> 404 source sanitizzato).

### Decisioni
- `athlete_id` e' la chiave canonica condivisa tra piattaforma e servizio
  questionari; il servizio resta privo di nomi/contatti.
- Nessun output forecast viene promosso per riusare la versione della pipeline
  readiness: il campo model resta null finche' esiste un vero modello forecast
  registrato e validato.
- Il frontend non filtra le Insight Card: rende esattamente le card gia' ammesse
  dal backend.

### Pendente / prossimo passo
1. Persistenza deploy: valorizzare `QUESTIONNAIRE_SERVICE_URL` e i token
   inter-servizio dedicati nel secret store/.env reale; il container dev
   corrente e' configurato, `.env.example` documenta i valori richiesti.
2. Garantire nel processo di provisioning/sync che ogni Athlete piattaforma sia
   creato nel servizio questionari con lo stesso UUID e `team_id`, prima del
   pilot dati.
3. Implementare il registry P0 dei forecast e backtest; solo record `passed`
   potranno produrre punti con banda d'incertezza.
4. Procedere con Fase 1 UI su tutti i consumer legacy di “Rischio %”, poi Fase 2
   home insight-first. La pulizia dei numeri finti e' fatta, il redesign completo
   dei consumer non e' stato anticipato.

## SESSIONE 2026-08-08 — Prompt 8 frontend e operazioni GDPR

### Fatto
- Creato `nextgoal-questionnaires/frontend/` come app React 19/Vite
  mobile-first per `/{token}`: GET/POST same-origin, scale likert5/CR10 rapide,
  numeric/choice accessibili, validazione inline e stati neutrali
  201/409/403/422. Nessuna PII, analytics o logging client.
- Sicurezza frontend: `Referrer-Policy: no-referrer`, CSP restrittiva con
  `upgrade-insecure-requests`, HSTS/header statici, redirect HTTPS fuori da
  localhost e credenziali browser omesse dalle fetch.
- Aggiunto `STAFF_ACTOR_ID` stabile/pseudonimo e API staff
  `GET /athletes/{id}/responses`; ogni risposta letta produce una riga
  append-only in `audit.data_access_log`, con `response_id` nullo solo per
  risultati vuoti. Nessuna PII viene restituita o auditata.
- Implementato `DELETE /athletes/{id}`: elimina la sola identita' restricted
  tramite `identity_service_role`, poi registra `erasure_identity` nell'audit.
  `?full=true` aggiunge la cascata da `core.athlete` e registra
  `erasure_full`; l'audit pseudonimo resta intenzionalmente fuori dalla cascata.
- Aggiunta revision `0005_identity_erasure_privilege`: concede soltanto
  `DELETE` su `restricted.athlete_identity` a `identity_service_role`.
  `app_role` resta senza accesso allo schema restricted e non owner.
- Implementato job RQ idempotente `jobs.retention.run_retention`: elimina
  risposte scadute secondo `RETENTION_DAYS` e relativi item in cascata;
  `derived_score` usa la policy separata `DERIVED_SCORE_RETENTION_DAYS`.
  Scheduler giornaliero separato a `RETENTION_NIGHTLY_HOUR_UTC`.
- Verificato controllo consenso senza cache: withdraw `art9_special` blocca il
  submit successivo con 403; withdraw `whatsapp_optin` blocca il dispatch con
  `opted_out` prima di lookup PII/token/provider.
- Aggiornati Compose, `.env.example`, README e ignore frontend. Nessuna nuova
  tabella introdotta.

### Verifiche
- Frontend: 6 test Vitest passati e build Vite/TypeScript di produzione OK;
  npm audit: 0 vulnerabilita' rilevate.
- Locale backend: 27 passed, 48 test PostgreSQL skipped fuori Compose.
- PostgreSQL 14 Compose: 48 passed, coverage totale 77%; retention 96%, scoring
  97%. Coperti erasure default/full, confini ruoli, audit append-only, retention
  e withdraw immediato.
- `ruff check .`, compile Python, Compose config e `git diff --check`: OK.
- Round-trip finale Alembic base/head completato; database pulito con
  `athlete=0`, `questionnaire_response=0`, `audit.data_access_log=0` e revision
  `0005_identity_erasure_privilege`.
- Backend `/health` 200 con ruoli reali corretti; app healthy e worker RQ
  attivo. Job `nextgoal-retention-2026-08-09` verificato `scheduled`.

### Prima del go-live
- Pubblicare il build frontend esclusivamente dietro TLS con fallback SPA e
  gli header di `frontend/public/_headers`.
- Popolare gli strumenti reali: cinque item daily wellness e item sRPE, con
  licenze verificate.
- Completare DPIA e sign-off DPO per dati art. 9 su minori.
- Collegare `core.wearable_session` a
  `CanonicalSessionLoad -> training_load` per alimentare lo scoring del pilota.

## SESSIONE 2026-08-08 — Job RQ derived scores e recupero notturno

### Fatto
- Implementato `jobs/scoring.py` con job sincrono RQ
  `compute_derived_scores(athlete_id, date, pipeline_version)` che usa
  esclusivamente `app_role` e dati pseudonimizzati del core.
- `srpe_load`: somma per sessione di risposta sRPE CR10 per `duration_min`;
  sessioni prive di uno dei due input non producono la riga.
- `wellness_z`: indice medio con reverse scoring applicato solo al calcolo;
  baseline individuale sulle ultime 28 osservazioni precedenti, minimo 14,
  deviazione standard della popolazione. Prima del baseline la riga conserva
  l'indice osservato con `baseline_ready=false`; SD zero produce null.
- `acwr_ewma`: EWMA 7/28 sulla sequenza giornaliera contigua osservata. I
  buchi non sono riempiti con zero e non comprimono il tempo. Denominatore zero
  produce null.
- Il payload include sempre `ACWR_DISCLAIMER` e
  `interpretation=load_trend_monitoring`; nessun campo di rischio infortunio.
- `readiness_flag`: `baseline` prima di 28 osservazioni contigue; dopo il
  burn-in usa la regola green/amber/red richiesta. Se wellness o ACWR manca,
  resta null invece di inventare green.
- Upsert atomico e idempotente su PK `(athlete_id,date,code)` con aggiornamento
  di valore, readiness, baseline, `pipeline_version` e `computed_at`.
- Aggiunto hook `enqueue_wearable_session_scoring` per il post-commit upload e
  recupero notturno sugli ultimi `SCORING_RECOVERY_DAYS`, unendo date wearable
  e risposte per intercettare submission tardive sulla data originale.
- Aggiunti worker Compose `rq worker --with-scheduler` e bootstrap idempotente
  `scheduler-init`; orario configurabile con `SCORING_NIGHTLY_HOUR_UTC`.

### Verifiche
- Suite locale: 26 passed, 41 test PostgreSQL skipped fuori Compose.
- Suite PostgreSQL 14 Compose: 41 passed, coverage totale 77%; modulo scoring
  97%.
- Otto test sintetici coprono somma multi-sessione/missing, baseline wellness,
  SD zero, reverse grezzo, EWMA e cronico zero, burn-in e tutti i colori,
  idempotenza/versionamento, wellness mancante e submission tardiva.
- `ruff check .`, `git diff --check` e configurazione Compose: OK.
- Round-trip finale Alembic base/head: OK; database a
  `0004_whatsapp_optin_consent` con zero dati sintetici.
- App healthy, worker RQ attivo, `scheduler-init` exit 0 e job
  `nextgoal-scoring-recovery-2026-08-09` in stato `scheduled`.

### Prossimo passo
- Prompt 8: frontend form e operazioni GDPR/retention/audit letture.

## SESSIONE 2026-08-08 — Dispatch WhatsApp con opt-in separato

### Fatto
- Aggiunta revision `0004_whatsapp_optin_consent` che estende
  `core.consent_type` con `whatsapp_optin` usando
  `op.get_context().autocommit_block()` e `ADD VALUE IF NOT EXISTS`.
- Downgrade `0004 -> 0003` intenzionalmente no-op: PostgreSQL non supporta la
  rimozione diretta di un valore enum. Re-upgrade idempotente verificato.
- Esteso il model `ConsentType` senza modificare `status`, `require_consent` o
  il trigger: opt-in contatto e consenso al trattamento restano separati.
- Creato package provider-agnostico `services/whatsapp` con protocollo e
  `ProviderResult`, adapter 360dialog, Twilio, factory da `WHATSAPP_PROVIDER` e
  MockProvider. Gli adapter usano solo template approvati e una variabile link.
- Implementato `IdentityService`: legge il telefono solo da
  `restricted.athlete_identity` e verifica a runtime
  `current_user = identity_service_role`; nessun fallback core.
- Implementato `DispatchService.dispatch_questionnaire`: opt-in prima di ogni
  altra operazione, lookup identita', issue/reissue token, link neutro,
  chiamata template e insert append-only in `core.whatsapp_dispatch_log`.
- Stato senza opt-in `opted_out` senza lookup, token o invio. Errori provider
  registrati come `failed`; il retry genera un nuovo token e invalida il vecchio.
- Log applicativi limitati a UUID pseudonimo, provider, stato e suffix. Telefono,
  token completo e contenuto messaggio non vengono registrati ne' persistiti.
- Aggiunta configurazione provider/template/sender; `httpx` spostato tra le
  dipendenze runtime. Nessun provider reale e' stato contattato nei test.

### Verifiche
- Suite locale: `24 passed`, 33 test PostgreSQL skipped fuori Compose, coverage
  68%.
- Suite PostgreSQL 14 Compose completa: `33 passed`, coverage totale 75%.
- Sei test dispatch reali coprono invio neutro, ruolo identita', opted-out,
  fallimento/retry, igiene log/dispatch table, withdrawal e separazione da
  `require_consent`.
- Test migration verifica downgrade no-op e doppio re-upgrade senza duplicare
  `whatsapp_optin`.
- Test factory verifica selezione 360dialog/Twilio/Mock e configurazione
  incompleta.
- `ruff check .` e `git diff --check`: OK.
- Round-trip finale `alembic downgrade base` + `alembic upgrade head`: OK;
  database ripulito dai dati sintetici e riportato a
  `0004_whatsapp_optin_consent` con un solo valore enum `whatsapp_optin`.
- App ricostruita e riavviata; `/health` risponde 200 e verifica sia
  `app_role` sia `identity_service_role`.

### Prossimo passo
- Prompt 7: job RQ idempotente per `core.derived_score`, senza estendere lo
  schema core.

## SESSIONE 2026-08-08 — API pubblica form e submit atomico

### Fatto
- Implementato `api/form.py` e registrato il router pubblico, senza auth staff:
  il magic-link e' la credenziale.
- `GET /form/{token}` valida il token e restituisce solo definizione del
  questionario e domande ordinate per `ord` (`code`, testo, scala, min/max),
  senza atleta, sessione o PII. Token inesistente/scaduto/usato restituiscono lo
  stesso errore generico.
- `POST /form/{token}` esegue nello stesso scope transazionale: consume atomico,
  rilettura del contesto dal token, `require_consent`, caricamento definizione,
  validazione completa, insert response e insert item.
- Il client invia soltanto `{answers: [{code, value}]}` con campi extra vietati;
  atleta, questionario, data e sessione sono sempre derivati dal token.
- Validazione server-side: presenza esatta di tutte le domande, niente codici
  ignoti/duplicati, coerenza numerico/testo per la scala, valori finiti e range
  inclusivo min/max. Errori restituiscono 422 e de-consumano il token via
  rollback.
- `questionnaire_response.version` proviene dal questionario, channel e'
  `whatsapp`; `response_item` conserva `value_num`/`value_text` grezzi. Nessun
  reverse scoring in scrittura.
- Violazioni `uq_resp_daily`/`uq_resp_session` sono mappate a 409 e causano il
  rollback del consumo, consentendo un retry legittimo quando appropriato.
- Disabilitato l'access log Uvicorn (`--no-access-log`) per impedire che il token
  completo presente nel path venga scritto nei log; restano suffix logging e
  parametri SQL oscurati.

### Verifiche
- Suite locale: `20 passed`, 26 test PostgreSQL skipped fuori Compose, coverage
  71%.
- Suite PostgreSQL 14 Compose completa: `26 passed`, coverage totale 80%.
- Otto test form reali coprono GET ordinato/PII-free e messaggio generico, submit
  completo, rollback 422, doppio submit, consenso 403, reverse grezzo,
  concorrenza `201/409` e rollback su violazione dell'indice unico.
- `ruff check .` e `git diff --check`: OK.
- Round-trip finale `downgrade base` + `upgrade head`: OK; database ripulito dai
  dati sintetici e riportato a `0003_conservative_minor_boundary`.
- App ricostruita e riavviata con router form e access log HTTP disabilitato.

### Prossimo passo
- Prompt 6: adapter WhatsApp provider-agnostic e dispatch tramite identity
  service, usando solo link neutro e `core.whatsapp_dispatch_log`.

## SESSIONE 2026-08-08 — Service magic-link atomico

### Fatto
- Implementato `services/token_service.py` con `TokenContext` e i metodi
  `issue`, `validate` e `consume` sulla tabella esistente
  `core.magic_link_token`; nessuna modifica allo schema.
- `issue` genera 256 bit tramite `secrets.token_hex(32)`, calcola la scadenza da
  `TOKEN_TTL_HOURS`, invalida i token aperti dello stesso target e serializza i
  reissue concorrenti tramite lock della riga atleta, garantendo un solo link
  vivo anche senza un nuovo indice.
- `validate` e' un pre-check read-only e restituisce soltanto il contesto
  pseudonimizzato per token aperti e non scaduti.
- `consume` usa un unico statement atomico
  `UPDATE ... WHERE used_at IS NULL RETURNING token`; nessun pattern
  SELECT-poi-UPDATE.
- I log del servizio contengono solo `token_suffix`, mai il token completo.
  Aggiunto anche `hide_parameters=True` a entrambi gli engine SQLAlchemy per
  impedire leakage dei parametri sensibili nei log/errori SQL.
- Aggiunti cinque test PostgreSQL reali per TTL/contesto, consumo singolo,
  concorrenza su due connessioni/transazioni, invalidazione al reissue e igiene
  dei log.

### Verifiche
- Suite locale: `20 passed`, 18 test PostgreSQL skipped fuori Compose, coverage
  84%.
- Suite PostgreSQL 14 Compose: `18 passed`; `TokenService` coverage 100%.
- Concorrenza reale: risultati esattamente `[False, True]` sui due consume.
- `ruff check .` e `git diff --check`: OK.
- Round-trip finale `downgrade base` + `upgrade head`: OK; dati sintetici
  rimossi e database riportato a `0003_conservative_minor_boundary`.
- Immagine app ricostruita con il nuovo service e runtime riavviato.

### Prossimo passo
- Prompt 5: collegare `consume` e insert risposta nella stessa transazione,
  esponendo un errore generico per token invalido/scaduto/usato.

## SESSIONE 2026-08-08 — Confine minore conservativo

### Fatto
- Aggiunta revision manuale `0003_conservative_minor_boundary`, dipendente da
  `0002_audit_dispatch_logs`.
- L'upgrade usa `CREATE OR REPLACE FUNCTION core.enforce_consent()` e cambia
  esclusivamente il confronto del `birth_year` da `>` a `>=`; il trigger
  `trg_enforce_consent` resta invariato. Il downgrade ripristina `>`.
- Allineato `ConsentService.is_minor` allo stesso predicato conservativo:
  `birth_year >= extract(year from now())::int - 18`.
- Aggiornato il test di confine: la coorte `anno corrente - 18` e' minore e
  richiede `minor_guardian` sia nell'app sia nel trigger; la coorte
  `anno corrente - 19` e' maggiorenne per entrambi.
- Il test migration controlla anche che l'OID del trigger non cambi durante il
  round-trip `0003 -> 0002 -> 0003`.
- Aggiornata la documentazione del predicato; la decisione precedente sul
  confine dei 18 anni e' quindi superata da questa revision conservativa.

### Verifiche
- Suite locale: `20 passed`, 13 test PostgreSQL skipped fuori Compose, coverage
  89%.
- Suite PostgreSQL 14 Compose: `13 passed`.
- `ruff check .` e `git diff --check`: OK.
- Round-trip completo reale `downgrade base` + `upgrade head`: OK; database
  ripulito dai dati sintetici e riportato a
  `0003_conservative_minor_boundary`.
- Immagine app ricostruita e runtime riavviato con il predicato `>=`.

### Prossimo passo
- Prompt 4: implementare magic-link atomico usando la tabella esistente
  `core.magic_link_token`.

## SESSIONE 2026-08-08 — Dominio consenso questionari

### Fatto
- Implementato il model SQLAlchemy 2.0 `Consent`, mappato senza modifiche di
  schema su `core.consent`, con enum PostgreSQL preesistente
  `core.consent_type` e tutti i campi/constraint del DDL autorevole.
- Implementato `ConsentService`: grant atomico e idempotente tramite
  `ON CONFLICT DO NOTHING`, withdrawal non distruttivo, status dei soli
  consensi attivi, controllo minore e `require_consent`.
- Una versione gia' ritirata resta immutabile per audit: un nuovo grant della
  stessa tripletta restituisce 409 e richiede una nuova versione, evitando di
  cancellare o riattivare la traccia storica.
- Implementati endpoint staff-only per grant, withdrawal e status. Tutti
  richiedono Bearer `STAFF_API_KEY`; lo status espone soltanto i tre flag e
  nessuna PII.
- Il predicato applicativo dello stato di minore replica letteralmente quello
  del trigger: `birth_year > extract(year from now())::int - 18`. Di
  conseguenza, una persona nata nell'anno corrente meno 18 e' maggiorenne per
  entrambi i livelli. Questa e' la sola interpretazione compatibile con il DDL;
  la frase del criterio che la definiva minore e' contraddittoria.
- Nessuna migration o modifica a tabelle/colonne/enum core/audit introdotta.

### Verifiche
- Suite locale: `20 passed`, 12 test PostgreSQL skipped fuori Compose, coverage
  89%.
- Suite PostgreSQL 14 Compose: `12 passed`, inclusi adulto, minore con guardian,
  withdrawal auditabile, grant duplicato e confronto reale app/trigger al
  confine dei 18 anni.
- `ruff check .`: OK.
- Round-trip finale reale `alembic downgrade base` + `alembic upgrade head`:
  OK; database ripulito dai dati sintetici e riportato a
  `0002_audit_dispatch_logs`.

### Prossimo passo
- Prompt 4: implementare magic-link atomico usando la tabella esistente
  `core.magic_link_token`, senza estendere lo schema.

## SESSIONE 2026-08-08 — Migration audit e dispatch append-only

### Fatto
- Aggiunta revision manuale `0002_audit_dispatch_logs`, dipendente da
  `0001_initial_schema`, senza modificare alcuna tabella/colonna/enum esistente.
- Upgrade: schema `audit`, tabella `audit.data_access_log` con identity bigint,
  enum `core.dispatch_status`, tabella `core.whatsapp_dispatch_log`, indice
  `ix_dispatch_athlete` e grant esatti richiesti.
- Downgrade completo inverso: revoke grant, indice, tabella dispatch, enum,
  tabella audit e schema audit.
- Entrambi i log sono append-only per `app_role`: solo `INSERT` e `SELECT`,
  nessun `UPDATE`/`DELETE`. Tabelle owned da `migration_owner`.
- Estesa la suite PostgreSQL con round-trip specifico `0002 -> 0001 -> 0002`,
  insert reali come `app_role` e tentativi di update/delete negati su entrambe
  le tabelle.
- Corretto il comando documentato del profilo test con `--build`, per impedire
  l'uso di un'immagine test cacheata che non conosca revision appena aggiunte.

### Verifiche
- Migration reale applicata: `0001_initial_schema -> 0002_audit_dispatch_logs`.
- Suite integration Compose aggiornata: `7 passed`.
- Suite locale: `15 passed`, 7 integration skipped fuori Compose, coverage 97%.
- `ruff check .`, compile Python e `git diff --check`: OK.
- Dopo la suite, downgrade completo e upgrade a head ripetuti per eliminare i
  dati sintetici. Stato finale: revision `0002_audit_dispatch_logs`, entrambi i
  nuovi log vuoti, app health 200.
- Matrice grant finale verificata su entrambe le tabelle: INSERT=true,
  SELECT=true, UPDATE=false, DELETE=false.

### Coordinamento Prompt 3-8
- Contratto SQL ora completo con Prompt 2 + 2b. I Prompt 3-8 devono usare solo
  le tabelle esistenti; non creare o alterare altri oggetti core/audit.

## SESSIONE 2026-08-08 — Migration iniziale consenso/token

### Fatto
- Ricevuto il DDL autorevole e creata a mano, senza autogenerate, la revision
  Alembic `0001_initial_schema` in
  `nextgoal-questionnaires/migrations/versions/0001_initial_schema.py`.
- Upgrade implementato nell'ordine richiesto: `pgcrypto`, schemi, sei enum,
  `restricted.athlete_identity`, tutte le tabelle `core`, funzione e trigger
  `enforce_consent`, sei indici (inclusi i due unique parziali) e grant.
- Downgrade completo in ordine inverso: indici, trigger, funzione, tabelle nel
  rispetto delle FK, enum, schemi ed estensione.
- Alembic unificato in `alembic.ini` + `migrations/env.py`; rimossi i due stream
  provvisori core/restricted, incompatibili con una singola revision atomica che
  governa entrambi gli schemi.
- Introdotto ruolo separato `migration_owner`: crea ed e' owner di schemi e
  tabelle. `app_role` non e' owner e non riceve la credenziale migration, quindi
  non puo' bypassare/disabilitare il trigger.
- Compose ora include servizio one-shot `migrate`; `app` parte soltanto dopo
  `alembic upgrade head` concluso con successo. Aggiunto profilo `test` per i
  test PostgreSQL reali.
- Implementati 5 test d'integrazione: doppio downgrade/upgrade idempotente,
  owner migration, denial SELECT restricted per app, trigger consenso adulto e
  minore, indici daily/session, assenza colonne PII in core e tipi temporali.
- Aggiornati Dockerfile, bootstrap ruoli, `.env.example`, README e pyproject.

### Verifiche
- Database ricreato da volume vuoto; il vecchio volume di prova dello scaffold
  e' stato eliminato definitivamente (conteneva solo dati test, nessun dato
  applicativo).
- Compose build/up OK: migration container `Exited (0)`, PostgreSQL/Redis/app
  healthy, `/health` 200 con ruoli reali `app_role` e
  `identity_service_role`.
- Suite PostgreSQL Compose: `5 passed`; include due `downgrade base`, due
  `upgrade head`, trigger e vincoli richiesti.
- Suite locale: `15 passed`, 5 integration skipped fuori Compose, coverage 97%.
- `ruff check .`, compile Python, `bash -n`, Compose config e
  `git diff --check`: OK.
- Dopo i test eseguito un ulteriore downgrade/upgrade per eliminare i record
  sintetici. Stato finale: revision `0001_initial_schema`, `core.athlete=0`,
  `core.questionnaire_response=0`, health 200.

### Prossimo passo
- Implementare Prompt 3, dominio consenso, usando `core.consent` e il trigger DB
  ora verificati.

## SESSIONE 2026-08-08 — Scaffold backend `nextgoal-questionnaires`

### Fatto
- Creato servizio autonomo `nextgoal-questionnaires/` su Python 3.12/FastAPI con
  package separati `app`, `db`, `models`, `services`, `api`, `jobs` e `tests`.
- Configurazione Pydantic Settings da env per `DATABASE_URL`,
  `RESTRICTED_DATABASE_URL`, `TOKEN_TTL_HOURS` (default 48),
  `WHATSAPP_PROVIDER`, `WHATSAPP_API_KEY`, `PIPELINE_VERSION`, oltre al wiring
  Redis/RQ; configurazione invalidata se i due URL database coincidono.
- Implementati due engine SQLAlchemy async e due session factory distinti:
  `core` usa `app_role`, `identity` usa `identity_service_role`.
- Creati due `DeclarativeBase` e due stream Alembic separati per gli schemi
  `core` e `restricted`; nessun modello di dominio inventato in assenza della
  fonte schema indicata.
- Implementato `GET /health`: interroga in parallelo entrambi gli engine con
  `SELECT current_user, current_database()`, risponde 200 solo se entrambi sono
  disponibili e 503 sanitizzato in caso contrario.
- Aggiunto wiring RQ con Redis e job deterministico di probe.
- Aggiunti Dockerfile e Compose self-hosted con PostgreSQL 14, Redis 7 e app;
  bootstrap PostgreSQL crea `pgcrypto`, ruoli e schemi, revoca a `app_role`
  ogni accesso a `restricted` e non introduce storage cloud.
- Aggiunti README, `.env.example`, `.gitignore`, `.dockerignore`, pyproject e
  test per configurazione, engine/session, model boundary, health service/API e
  RQ.

### Verifiche
- `pytest`: 15 test passati, coverage totale 97%.
- `ruff check .`: OK sul nuovo servizio.
- `git diff --check -- nextgoal-questionnaires`: OK.
- Compose 2.32.4: configurazione valida, build immagine completata e container
  `postgres`, `redis`, `app` tutti healthy.
- Smoke reale `GET http://127.0.0.1:8080/health`: 200 con ruoli effettivi
  `app_role` e `identity_service_role`.
- Verifica DB combinata: `pgcrypto=true`, privilege USAGE di `app_role` su
  `restricted=false`, privilege di `identity_service_role=true`.
- Entrambi i canali Alembic (`core` e `restricted`) connettono correttamente al
  database reale.

### Vincolo iniziale, poi risolto
- In questa fase il documento schema non era ancora disponibile e non erano
  state create tabelle. Il DDL autorevole e' stato fornito successivamente e la
  migration e' ora implementata e verificata nella sessione sopra.
- Ricevuto anche il perimetro funzionale dei Prompt 3-8: consenso con doppio
  enforcement, magic-link atomico, API form/submit, adapter WhatsApp,
  `derived_score` RQ, frontend Vite e operazioni GDPR. Il prerequisito schema e'
  ora risolto; questi moduli restano i prossimi blocchi applicativi.
- I container dello scaffold restano avviati su `http://localhost:8080`.

## SESSIONE 2026-08-08 — Kickoff NextGoal 2.0 tracking autonomo

### Fatto
- Completato audit architetturale del repository, modelli dati, 238 combinazioni metodo/route FastAPI, Compose dev/prod e flusso Playermaker.
- Creati i documenti di kickoff in `docs/nextgoal-2.0/`:
  - `01-current-state-audit.md` — stack, schema, API, import Playermaker e gap;
  - `02-autonomous-tracking-architecture.md` — Core Pod, Foot Nodes, edge gateway, ingestion, storage, metric engine e conformita';
  - `03-roadmap.md` — milestone MVP, pilot squadra, parallel run, industrializzazione e gate di dismissione;
  - `README.md` — indice e decisione sintetica.
- Verificato il file reale Playermaker senza modificarlo: 33,037,419 byte, header alla riga 1 con 188 colonne dichiarate, 31,056 righe lette dal parser source-agnostic; dry-run esistente con 7,271 carichi selezionati e 23,648 sottofasi scartate.
- Identificate tre implementazioni Playermaker. La pipeline permanente `backend/app/importers/playermaker.py` produce `CanonicalSessionLoad` e scrive `training_load`; e' la seam da preservare. La pipeline Data Hub legacy usa un header fisso alla riga 8 e sul file reale restituisce zero righe; lo script storico usa indici colonna fissi.
- Confermato che `sensor_data` e' solo un modello generico senza router/provisioning/quality/versioning e non e' adatto al raw IMU ad alto volume.
- Ricerca hardware aggiornata su fonti ufficiali: ESP32-S3, u-blox NEO-M9N fino a 25 Hz, BMI270, Polar H10, Catapult/Statsports e requisiti FIFA EPTS/UE.

### Decisioni
- Architettura edge-first: raw sempre registrato localmente e sync post-sessione; real-time opzionale e mai fonte unica.
- MVP con `NextGoal Core Pod` dorsale (GNSS 10-25 Hz + IMU 100 Hz + storage + BLE/Wi-Fi).
- Per sostituzione completa Playermaker servono `Foot Nodes` left/right o computer vision: un solo pod dorsale non puo' ricostruire in modo affidabile tocchi, rilasci, piede, possesso e biomeccanica presenti tra le 93 metriche legacy.
- Nuovo bounded context `tracking`; raw in MinIO, metadata/metriche/tracce ridotte in PostgreSQL/PostGIS, processing RQ riproducibile e versionato.
- `tracking_metric_sets` sara' autorevole; projector compatibile verso `CanonicalSessionLoad` e `training_load` con `session_source=nextgoal_tracker`.
- Non estendere il formato Excel e non usare `sensor_data.raw_data` come raw store 2.0.

### Limiti audit
- SSH a `Francesco@100.100.49.54:22` in timeout; audit eseguito sul filesystem locale ZimaOS gia' disponibile.
- Docker socket non accessibile all'utente corrente e `sudo -n` richiede password. Le sonde HTTP sono risultate intermittenti; lo stato stabile dei container sul device `192.168.2.41` resta da verificare con accesso operativo.
- File Excel Playermaker preesistente e untracked preservato.

### Pendente / prossimo passo
1. M0: workshop con preparatore/analista per classificare le 93 metriche `must keep / retire / experimental`.
2. Creare metric dictionary v1, raw frame/manifest v1 e ADR del bounded context `tracking`.
3. Acquistare componenti per due Core Pod di test, non uno, per misurare reliability tra unita'.
4. Consolidare il Data Hub Playermaker sul parser source-agnostic prima di implementare il nuovo ingest.
5. Implementare M1 firmware recorder/decoder e M2 backend verticale solo dopo approvazione delle definizioni metriche e dei criteri di accettazione.

## SESSIONE 2026-07-13 - Ripristino modello ML WellnessNet

### Fatto
- Il comando richiesto `python scripts/train_from_db.py` da root progetto falliva per path inesistente; lo script reale e `backend/scripts/train_from_db.py`.
- Training eseguito nel container `football_club_platform_worker` con `python scripts/train_from_db.py`, usando DB Docker `db:5432/football_club_platform`.
- Corretto crash bloccante in `backend/app/ml/models/wellness_pytorch_model.py`: ultimo batch singleton con BatchNorm (`torch.Size([1, 64])`) ora viene gestito con batch effettivo minimo 2 e `drop_last` solo quando il resto e 1.
- Modello salvato in `/app/app/ml/models/wellness_pytorch.pt` e quindi nel bind mount host `backend/app/ml/models/wellness_pytorch.pt`.
- Versione `wellness-pytorch-1.0.0` registrata in `ml_model_versions` come `is_active=true` e `is_production=true`.
- Il backend pubblico su `:8000` era il runtime host `backend/.venv`, senza PyTorch, quindi continuava a rispondere modello non disponibile; fermato quel processo e avviato `football_club_platform_backend` Docker su `:8000`, che ha PyTorch e carica il modello.

### Verifiche
- Training dataset: 21242 sample da 236 giocatori; split 16993 training / 4249 validation.
- Metriche finali: Val MAE `0.56`, Val RMSE `0.81`, Val R2 `0.9709`.
- `docker exec football_club_platform_worker` load service OK: `available=True`, versione `wellness-pytorch-1.0.0`.
- API reale `GET /api/v1/ml/wellness/status` autenticata su `127.0.0.1:8000` OK: `model_available=true`, messaggio `Modello caricato e pronto`.
- `GET /healthz` su `127.0.0.1:8000` OK 200; container `football_club_platform_backend` healthy.
- `git diff --check` OK.

### Note residue
- Non usare il backend host `backend/.venv` per la pagina ML finche non viene installato PyTorch anche li; il runtime valido ora e il backend Docker su `:8000`.
- Restano presenti modifiche preesistenti non toccate in `backend/app/ml/inference_service.py`, `backend/app/ml/models/__init__.py` e `frontend/app/ml-predictive/page.tsx`.

## SESSIONE 2026-07-13 — Accesso remoto fuori ufficio NextGoal

### Fatto
- Diagnosticato errore browser: i warning `contentscript.js` sono da estensione browser; il blocco reale era `POST http://192.168.2.41:8000/api/v1/auth/login net::ERR_CONNECTION_TIMED_OUT`.
- Corretto accesso remoto fuori LAN: `.env` e `backend/.env` ora usano `NEXT_PUBLIC_API_URL=http://localhost:8000` per permettere al frontend di derivare l API host dal dominio corrente.
- Aggiunto `http://172.22.0.1:3000` agli origin CORS backend, mantenendo gli origin LAN/Tailscale gia noti.
- Ricreato container frontend con env aggiornato e ricostruita build Next.js in container one-shot per evitare race con `next start`.
- Riavviato backend host su porta 8000 per caricare il nuovo CORS.

### Verifiche
- `docker compose run --rm --no-deps frontend npm run build` OK.
- `GET http://172.22.0.1:3000/login` OK 200.
- Preflight CORS da `Origin: http://172.22.0.1:3000` verso `/api/v1/auth/login` OK 200 con `access-control-allow-origin`.
- Login API seed Crema via `http://172.22.0.1:8000/api/v1/auth/login` OK 200.
- Bundle frontend corrente non contiene piu il vecchio `192.168.2.41:8000`; contiene `localhost:8000` e override browser dinamico.

### Note residue
- Fuori ufficio non usare `http://192.168.2.41:3000/login`: e un IP LAN e puo andare in timeout.
- URL remoto verificato in questa sessione: `http://172.22.0.1:3000/login`.
- Tailscale FCP non rispondeva: `tailscaled non raggiungibile` e `100.72.175.102` andava in timeout.
- `docker compose up -d --force-recreate frontend` prova ad avviare anche il backend Docker e fallisce se il backend host occupa gia `:8000`; usare `--no-deps frontend` per il solo frontend.

## SESSIONE 2026-07-13 — Hotfix bloccante Auth UI Login

### Fatto
- Implementata pagina `/login` App Router con form email/password, loading e messaggi errore italiani.
- Aggiunto `AuthProvider` client-side con guard per tutte le route applicative tranne `/login`, `/forms/[token]`, `/q/[token]`.
- Access token mantenuto solo in memoria; refresh token salvato in `localStorage` solo come fallback temporaneo con TODO per cookie httpOnly.
- Aggiornato client axios e wrapper browser `fetch` per allegare bearer e tentare refresh una sola volta su 401.
- Aggiunto logout nella sidebar e nascosta sidebar/topbar sulle route pubbliche.
- Rimossa dipendenza da `localStorage.getItem('access_token')` dai client/pagine principali.
- Dashboard non mostra piu' KPI demo su errore API.
- Pagina Giocatori carica `/players?limit=1000` e mostra 204 atleti reali; errore `/teams` non blocca piu' la rosa.
- Corretto `frontend/lib/api.ts` per derivare API host da `localhost` in browser ed evitare env LAN/CORS incoerenti.
- Documentato esito in `audit/10-auth-ui.md`.

### Verifiche
- `docker exec football_club_platform_frontend npm run build` OK; route `/login` presente.
- Browser smoke Playwright OK:
  - `/` -> `/login?next=%2F` da contesto pulito
  - login seed admin Crema -> dashboard
  - `/players` -> 204 righe, `GET /api/v1/players?limit=1000` 200
  - `normal401Count=0` post-login
  - `localStorage.access_token` assente
  - credenziali errate -> `POST /auth/login` 401, errore visibile, nessun redirect
- Log backend systemd confermano `POST /api/v1/auth/login 200` seguito da `GET /api/v1/players?limit=1000 200`.
- `git diff --check` OK.
- `npx tsc --noEmit` host ancora non affidabile: risolve `tsc@2.0.4`; build container resta verifica valida.

### Note residue
- `/api/v1/teams` nel runtime corrente puo' rispondere 500 per permessi DB PostgreSQL (`could not open file ... Permission denied`); non e' causato dall'hotfix auth.
- `/openapi.json` risponde 404 in questo runtime, mentre `/docs` risponde 200; `POST /api/v1/auth/refresh` verificato da router backend e smoke HTTP.
- Durante le verifiche e' stata scaricata l'immagine Docker `mcr.microsoft.com/playwright:v1.56.1-noble` per avere browser compatibile con il Playwright del progetto.

### Pendente
- Fix infrastrutturale DB permessi per `/api/v1/teams`, gia' visibile anche prima dell'hotfix.
- Migrare refresh token a cookie httpOnly quando il backend supportera' `Set-Cookie`.
- Solo dopo questo hotfix si puo' riprendere Fase C UI migration.


## SESSIONE 2026-07-11 — Redesign NextGoal Fase B design tokens

### Fatto
- Completata Fase B dei design tokens NextGoal: source-of-truth `design-tokens.json` portato a token brand/semantic separati.
- Aggiunte variabili CSS v2 in `frontend/src/styles/nextgoal-design-system.css`: brand primary/accent, neutral, risk high/moderate/low, info, superfici/testi/bordi.
- Mantenuti alias legacy CSS `--ng-*` fino alla migrazione completa: i vecchi green/amber/red restano semantici, mentre le azioni nuove usano `--color-primary`.
- Aggiornato `frontend/tailwind.config.ts` con token nuovi (`primary`, `accent`, `neutral`, `risk`, `info`) e alias legacy `ng-*` per non rompere le pagine ancora non migrate.
- Aggiornato `frontend/app/globals.css` per usare i token centrali su shell, sidebar, card, bottoni, input, tab, badge/status e utility comuni.
- Aggiornato `mobile/src/theme/tokens.ts` con la stessa struttura web/mobile, mantenendo chiavi legacy `green/amber/red/gray` per compatibilita app.

### Verifiche
- `jq empty design-tokens.json` OK.
- `git diff --check` OK.
- `docker exec football_club_platform_frontend npm run build` OK.
- `npx tsc --noEmit` su host NON affidabile: TypeScript locale non disponibile, `npx` tenta il pacchetto errato `tsc@2.0.4`. La verifica valida resta la build container.

### Pendente
- Procedere a Fase C: migrazione UI progressiva delle pagine principali dai colori hardcoded/legacy ai token nuovi, partendo da dashboard/sidebar/players/sessions/wellness.
- Non toccati gli untracked esistenti: `audit/` e file Excel Playermaker in `imports/playermaker/`.


## SESSIONE 2026-07-11 — Redesign NextGoal Fase A prerequisiti funzionali

### Fatto
- Completata Fase A del redesign funzionale: CORS passa da `ALLOWED_ORIGINS` a `CORS_ORIGINS` esplicito (`localhost:3000`, `192.168.2.161:3000`, `100.72.175.102:3000`) con wildcard respinta.
- Convenzione API players/teams normalizzata senza trailing slash lato frontend; middleware backend normalizza richieste legacy con slash senza emettere 307.
- Aggiunto seed idempotente `backend/scripts/seed_dev_admin.py` per admin dev Crema 1908 con credenziali lette da env (`NEXTGOAL_DEV_*` in `.env` runtime e negli `.env.example`).
- Backend host riavviato tramite terminazione controllata del processo systemd (restart automatico); nuovo backend operativo su `:8000`.
- Commit atomico creato: `f951381 chore(fase-a): stabilize cors login and api slashes`.

### Verifiche
- `docker exec football_club_platform_frontend npm run build` OK.
- `py_compile` OK su config/main/router players/router teams/seed con `PYTHONPYCACHEPREFIX=/tmp`.
- Seed idempotente eseguito OK; login dev OK (`200`, ruolo ADMIN) senza stampare password/token.
- `curl -i` players/teams con e senza slash finale: tutti `200 OK`, zero `307`.
- Preflight CORS OK per i tre origin richiesti; origin non autorizzato respinto con `400 Disallowed CORS origin`.

### Pendente
- Fase B design tokens completata nella sessione successiva; proseguire con Fase C UI migration.
- Nota dati: `/api/v1/teams` per l'admin Crema 1908 ritorna lista vuota; da rivalutare in Fase E o dopo import reale se serve mostrare squadre Crema.

## SESSIONE 2026-07-11 — Fase 1C + riapertura piattaforma

### Fatto
- Completata Fase 1C source-agnostic ingestion:
  - adapter base canonico per carichi esterni
  - refactor importer Playermaker senza cambio comportamento
  - adapter generic_csv con mapping YAML
  - metric definitions per sorgente
  - player_source_keys
  - feature store con storia infortuni
  - documentazione modello a stella e future feature families
- Commit atomici creati:
  - 7515b74 feat(data): add source agnostic load schema
  - a411156 feat(import): refactor playermaker to load adapter
  - 39fef7f feat(import): add generic csv load adapter
  - 0d91f9e docs(data): describe source agnostic feature model
- Migrazione applicata: 2026_07_11_src_agn_ingest.
- Frontend NextGoal riavviato:
  - container football_club_platform_frontend
  - URL valido: http://100.72.175.102:3000/
  - verifica HTTP: 200 OK
- File Playermaker confermato e dry-run reale eseguito:
  - file: imports/playermaker/Crema 1908 Playermaker Training summary file.xlsx
  - org: Crema 1908 (d9d64f18-dc69-41d9-a4d4-16c42a011a85)
  - report: data/imports/reports/playermaker_dry_run_20260711T175300Z.json

### Risultato dry-run Playermaker
- rows_read: 31056
- load_records_selected: 7271
- training_load_created: 7271
- players_matched: 7003
- players_created: 268
- minors_imported: 5074
- range date: 2025-10-01 -> 2026-06-24
- scarti:
  - subphase_rows_discarded: 23648
  - righe con missing_required_fields: 58

### Verifiche
- Test mirati Fase 1C passati:
  - backend/tests/test_playermaker_importer.py
  - backend/tests/test_generic_csv_importer.py
  - backend/tests/test_ml_data_foundation.py
- Suite completa ancora bloccata da errore preesistente in backend/tests/test_seeds_players.py:
  - from seeds.steps.05_players ... produce SyntaxError.

### Pendente
- Il file reale ora è in imports/playermaker/, non in data/imports/playermaker/.
- Decidere se procedere con import reale dopo revisione report dry-run.


## SESSIONE 2026-05-14 — Porting nativo mobile: Squadre (Claude Code)

### Implementato
- Aggiunto endpoint backend `GET /api/v1/mobile/teams`:
  - lista squadre dell'organizzazione con player_count per team
  - `backend/app/schemas/mobile.py`: aggiunti `MobileTeamItem`, `MobileTeamsResponse`, `MobileTeamDetailResponse`
  - `backend/app/routers/mobile.py`: endpoint `/teams` e `/teams/{team_id}` con tenant scoping corretto
- Aggiornato contratto mobile:
  - `mobile/src/lib/contracts.ts`: route `teams`, `teamDetail`, tipo `MobileTeamItem`, `MobileTeamsResponse`, mock `teamsMock`
  - `mobile/src/lib/api.ts`: `getMobileTeams()`, `getMobileTeamDetail()` con fallback mock
- Aggiornato catalogo moduli:
  - `mobile/src/lib/platform.ts`: `squadre` promosso da `slot` a `native`, `mobileRoute: '/teams'`
- Aggiunte schermate native:
  - `mobile/app/teams/index.tsx`: lista squadre (nome, categoria, stagione, player count) con tap → dettaglio
  - `mobile/app/teams/[id].tsx`: dettaglio squadra con header hero e rosa giocatori (readiness + alert badge), tap → player detail
- Griglia moduli in home ora naviga direttamente `/teams` invece dello slot generico

### Verifica
- Compile Python in-memory: OK su `schemas/mobile.py` e `routers/mobile.py`
- TypeScript: 0 nuovi errori introdotti (28 preesistenti invariati)
- Token colore corretti (usati solo chiavi presenti in `tokens.ts`)

### Prossimi passi consigliati
1. rilancia Expo Go + backend e testa Squadre su device
2. portare `Sessioni` a schermata nativa mobile
3. portare `Questionari` con inbox assegnazioni reali
4. rifinire completamente i testi italiani rimasti nel mobile (player detail ancora in inglese)
5. sanare il typecheck complessivo del progetto mobile (28 errori preesistenti)



## SESSIONE 2026-05-14 — Tenant scoping P0 su router legacy `quick_input`, `teams`, `progress`, `alerts` (Codex)

### Implementato
- Rifinito `backend/app/routers/quick_input.py`
  - introdotto `get_current_user`
  - `organization_id` lato write ora deriva dal contesto auth
  - accesso al player ristretto al tenant corrente
  - utente `PLAYER` limitato al proprio `player_id`
  - rimossi dai request schema locali i campi `organization_id` non piu validi client-side
- Rifinito `backend/app/routers/teams.py`
  - query teams/seasons/team players/team stats scoped su `current_user.organization_id`
  - create/update non si fidano piu di `organization_id` client-side
  - helper comuni per team e season tenant-safe
  - ripuliti `backend/app/schemas/team.py`:
    - `TeamCreate` non richiede piu `organization_id`
    - `SeasonCreate` non richiede piu `organization_id`
- Rifinito esperienza di run mobile locale:
  - aggiunto `mobile/.env.example` con `EXPO_PUBLIC_API_URL`
  - aggiornato `mobile/README.md` con istruzioni Expo Go + backend su LAN
- Rifinito `backend/app/routers/progress.py`
  - tutti gli endpoint `players/{player_id}/*` ora verificano accesso tenant-safe prima di eseguire query analytics
  - gli alias interni (`training-metrics`, `match-metrics`, `alerts`) propagano `current_user`
- Rifinito `backend/app/routers/alerts.py`
  - `player/{player_id}`, preferences, history, channels e test notification ora verificano player access nel tenant
  - `today` filtrato per organizzazione
  - `resolve`, `delete/toggle channel` protetti con check su alert/channel ownership nel tenant
  - push subscribe/unsubscribe ora usa `current_user.id` come fonte di verita per `user_id`
  - `POST /generate` richiede auth e blocca utenti `PLAYER`

### Verifica eseguita
- Compile in-memory `OK` su:
  - `backend/app/routers/quick_input.py`
  - `backend/app/routers/teams.py`
  - `backend/app/routers/progress.py`
  - `backend/app/routers/alerts.py`
  - `backend/app/schemas/team.py`
- Controllo mirato sui pattern principali:
  - rimosso l'uso operativo di `organization_id` client-side nei router toccati
  - accesso a player/team/season/alert/channel agganciato al contesto auth

### Limiti residui
- Gli schema request legacy espongono ancora in alcuni casi campi come `organization_id`, anche se i router ora li ignorano/sovrascrivono
- Non sono stati ancora eseguiti test HTTP o pytest end-to-end su questi router in questa sessione
- `alerts.py` resta eterogeneo e meriterebbe una normalizzazione successiva tra endpoint staff-only e player-self-service

### Prossimi passi consigliati
1. ripulire gli schema API legacy rimuovendo i campi tenant/client non piu validi
2. aggiungere test dedicati per accesso cross-tenant e player-self restrictions
3. rivedere eventuali altri router storici che leggono `organization_id` dal payload o filtrano solo per id tecnico

## SESSIONE 2026-05-14 — Audit funzionale mobile + riallineamento home ai moduli web (Codex)

### Audit eseguito
- Mappati i moduli reali del frontend web:
  - dashboard
  - giocatori
  - sessioni
  - wellness
  - squadre
  - alert
  - questionari
  - report
  - video analysis
  - ml predittivo
  - data hub
  - sync monitoring
- Salvato audit dedicato:
  - `docs/mobile/MOBILE_FUNCTIONAL_AUDIT_2026-05-14.md`

### Decisioni prodotto/mobile
- Il mobile non viene piu trattato come demo isolata ma come hub operativo della piattaforma
- Lingua primaria mobile: italiano
- I moduli web non ancora portati non devono sparire:
  - diventano `slot` navigabili dentro l'app
- I moduli gia coperti da mobile sono marcati `native`

### Implementato mobile
- Aggiunto catalogo moduli:
  - `mobile/src/lib/platform.ts`
- Rifatta la home mobile:
  - `mobile/app/(tabs)/dashboard.tsx`
  - nuova impostazione come centro operativo con:
    - KPI
    - azioni rapide
    - griglia moduli piattaforma
    - punti di attenzione
    - giocatori focus
- Aggiornata navigazione tab in italiano:
  - `mobile/app/(tabs)/_layout.tsx`
  - titoli:
    - Home
    - Giocatori
    - Wellness
    - Alert
    - Piattaforma
- Aggiornate schermate esistenti per coerenza lessicale:
  - `mobile/app/(tabs)/players.tsx`
  - `mobile/app/(tabs)/alerts.tsx`
  - `mobile/app/(tabs)/check-in.tsx`
  - `mobile/app/(tabs)/profile.tsx`
- Aggiunta route generica per slot moduli mancanti:
  - `mobile/app/modules/[slug].tsx`
- Allineate credenziali demo precompilate login:
  - `mobile/app/login.tsx`
  - default:
    - `admin@demo-fc.it`
    - `admin123`

### Stato reale dopo questa sessione
- Dentro l'app sono ora visibili gli slot coerenti con la piattaforma web
- `Giocatori`, `Wellness`, `Alert` restano superfici native mobili
- `Sessioni`, `Squadre`, `Questionari`, `Report`, `Video Analysis`, `ML Predittivo`, `Data Hub`, `Sync Monitoring` sono presenti come slot navigabili
- Il porting funzionale completo dei moduli mancanti non e ancora stato eseguito

### Verifica
- Verifica pratica su device:
  - login riuscito
  - warning React key in dashboard rimosso
- Verifica TypeScript:
  - il progetto mobile ha ancora vari errori tipizzati preesistenti legati ai token colore e ad altri file non introdotti da questo passaggio
  - non blocca il test runtime gia confermato su device in questa sessione

### Prossimi passi consigliati
1. portare `Squadre` a schermata nativa mobile
2. portare `Sessioni` a schermata nativa mobile
3. portare `Questionari` con inbox reale
4. rifinire completamente i testi italiani rimasti nel mobile
5. sanare il typecheck complessivo del progetto mobile

## SESSIONE 2026-05-14 — Audit esecutivo mobile + scaffold Expo MVP (Codex)

### Obiettivo
- Avviare il track mobile in modo corretto:
  - audit esecutivo della piattaforma attuale
  - backlog piattaforma necessario per mobile
  - contratto mobile dedicato
  - base app Expo allineata al contratto, non al vecchio prototipo isolato

### Audit prodotto
- Creato `docs/mobile/MOBILE_EXECUTIVE_AUDIT_2026-05-14.md`
- Verdetto:
  - il progetto puo sostenere un MVP mobile
  - non e ancora sicuro usare direttamente la superficie API corrente come contratto app definitivo
- Problemi P0 rilevati:
  - `players.py` usa ancora `get_demo_org_id()` pur essendo montato dietro auth
  - `teams.py` non usa `current_user` e lascia spazio a scope tenant debole
  - `quick_input.py` accetta `organization_id` dal client
  - `progress.py` legge per `player_id` senza scoping tenant esplicito
  - `alerts.py` non filtra per organizzazione
  - `auth.py` refresh token non e coerente con `frontend/lib/http.ts`

### Contratto mobile proposto
- Creato `docs/mobile/MOBILE_API_CONTRACT_V1.md`
- Prefisso consigliato:
  - `/api/v1/mobile`
- Surface MVP proposta:
  - `mobile/auth/login`
  - `mobile/auth/refresh`
  - `mobile/me`
  - `mobile/dashboard`
  - `mobile/players`
  - `mobile/players/{player_id}`
  - `mobile/players/{player_id}/trend`
  - `mobile/checkins/wellness`
  - `mobile/questionnaires/assigned`
  - `mobile/alerts`
- Decisione consolidata:
  - l'app mobile non deve consumare route legacy `analytics/*`
  - il client mobile non deve mai inviare `organization_id`

### Mobile app scaffold
- Rifatta la cartella `mobile/` come base `Expo Router`
- Aggiunti:
  - `mobile/app/*` con tab MVP:
    - dashboard
    - players
    - check-in
    - alerts
    - profile
  - `mobile/app/players/[id].tsx` per player detail
  - `mobile/src/data/mock.ts`
  - `mobile/src/lib/contracts.ts`
  - `mobile/README.md`
  - `mobile/babel.config.js`
- Aggiornati:
  - `mobile/package.json`
  - `mobile/app.json`
  - `mobile/tsconfig.json`
- Stato reale:
  - scaffold UI impostato con mock data aderenti al contratto proposto
  - non ancora collegato a backend reale

### Cosa NON e stato fatto
- Non sono stati ancora implementati gli endpoint `/api/v1/mobile/*`
- Non e stato eseguito bootstrap dipendenze mobile
- Non e stato eseguito run/build Expo in questa sessione

### Prossimi passi consigliati
1. Chiudere il backlog P0 backend:
   - tenant scoping
   - refresh token typed body
   - rimozione `organization_id` dai payload mobile-oriented
2. Implementare i primi adapter `/api/v1/mobile/*`:
   - `auth/refresh`
   - `me`
   - `dashboard`
   - `players`
   - `players/{id}`
   - `checkins/wellness`
3. Collegare lo scaffold Expo agli endpoint reali con client typed
4. Solo dopo: push notifications, questionnaire inbox, offline light cache

## SESSIONE 2026-05-14 — Prime route backend `/api/v1/mobile/*` (Codex)

### Implementato
- Aggiunto router dedicato:
  - `backend/app/routers/mobile.py`
- Aggiunti schemi mobile:
  - `backend/app/schemas/mobile.py`
- Aggiunto helper auth condiviso:
  - `backend/app/services/auth_tokens.py`
- Registrato in `backend/app/main.py`:
  - prefisso ` /api/v1/mobile`

### Route introdotte
- `POST /api/v1/mobile/auth/refresh`
- `GET /api/v1/mobile/me`
- `GET /api/v1/mobile/dashboard`
- `GET /api/v1/mobile/players`
- `GET /api/v1/mobile/players/{player_id}`
- `POST /api/v1/mobile/checkins/wellness`

### Correzioni auth collegate
- Aggiornato `backend/app/routers/auth.py`
  - refresh ora accetta body JSON strutturato
  - i token emessi includono finalmente claim coerenti con `get_current_user()`:
    - `sub`
    - `org_id`
    - `email`
    - `role`
    - `roles`
- Questo riduce il mismatch storico tra:
  - token emessi da login/signup/refresh
  - claim richiesti da `backend/app/dependencies.py`

### Decisioni implementative
- Gli adapter mobile non usano route legacy `analytics/*`
- `mobile/checkins/wellness` non accetta `organization_id` dal client
- `mobile/players` e `mobile/players/{id}` applicano scoping per `organization_id`
- Se l'utente autenticato ha ruolo `PLAYER`, il perimetro e ristretto al proprio `player_id`

### Stato reale delle metriche nel mobile adapter
- `readiness_score` negli adapter attuali e' un primo server-side heuristic snapshot derivato da `wellness_data`
- `ml_overload_probability` e `ml_model_version` vengono letti dalle ultime entry di `ml_predictions` se presenti
- `dashboard` aggrega:
  - numero giocatori monitorati
  - completion check-in oggi
  - high risk players
  - questionnaire links aperti

### Verifica eseguita
- Controllo sintattico read-only via `compile()` sui file:
  - `backend/app/schemas/mobile.py`
  - `backend/app/services/auth_tokens.py`
  - `backend/app/routers/mobile.py`
  - `backend/app/routers/auth.py`
  - `backend/app/main.py`
  - esito: `OK`

### Limiti residui
- `dashboard` usa ancora una metrica `questionnaires_pending` semplificata basata su link aperti, non su vere assegnazioni personali
- `readiness_score` mobile non e ancora allineato a un unico motore prodotto-wide
- non sono ancora stati corretti i router legacy/transitional segnalati nell'audit:
  - `players.py`
  - `teams.py`
  - `progress.py`
  - `alerts.py`
  - `quick_input.py`

### Prossimi passi consigliati
1. estrarre helper condivisi tenant-safe per player snapshot e alert count
2. implementare `GET /api/v1/mobile/players/{player_id}/trend`
3. introdurre `GET /api/v1/mobile/alerts`
4. correggere P0 backend nei router storici per evitare doppio comportamento tra app mobile e web
5. collegare lo scaffold Expo agli endpoint reali con client typed

## SESSIONE 2026-05-14 — `mobile/alerts`, `mobile/players/{id}/trend` + smoke HTTP reali (Codex)

### Backend completato
- Aggiunte route:
  - `GET /api/v1/mobile/alerts`
  - `GET /api/v1/mobile/players/{player_id}/trend`
- Rifinito `backend/app/routers/mobile.py`
  - helper comune accesso player tenant-safe
  - normalizzazione `role` da enum a valore pulito (`MF`, `DF`, ecc.)

### Mobile app collegata ai backend endpoint
- Aggiunto client minimale:
  - `mobile/src/lib/api.ts`
- Le schermate Expo ora tentano fetch reale verso backend e fanno fallback ai mock solo in caso di errore:
  - `mobile/app/(tabs)/dashboard.tsx`
  - `mobile/app/(tabs)/players.tsx`
  - `mobile/app/(tabs)/check-in.tsx`
  - `mobile/app/(tabs)/alerts.tsx`
  - `mobile/app/(tabs)/profile.tsx`
  - `mobile/app/players/[id].tsx`

### Test aggiunti
- Creato:
  - `backend/tests/test_mobile_router.py`
- Nota ambiente:
  - in questa shell `pytest` non e installato come comando
  - `python3 -m pytest` fallisce perche il modulo `pytest` non e disponibile
  - quindi i test file sono stati validati sintatticamente ma non eseguiti tramite pytest in questa sessione

### Verifiche reali eseguite via HTTP
- `GET /healthz` -> `200`
- `GET /api/v1/mobile/me` -> `200`
- `GET /api/v1/mobile/dashboard` -> `200`
- `GET /api/v1/mobile/players` -> `200`
- `GET /api/v1/mobile/players/{player_id}` -> `200`
- `GET /api/v1/mobile/players/{player_id}/trend?range=7d`
  - prima del check-in: `200` con `series=[]` per assenza dati recenti
  - dopo il check-in: `200` con la riga del giorno presente
- `POST /api/v1/mobile/checkins/wellness` -> `201`
- `GET /api/v1/mobile/alerts` -> `200`

### Evidenza pratica importante
- Eseguito check-in reale su player:
  - `a7da68fe-dc12-40d1-a7a9-a4924f561ea4`
- Risposta ricevuta:
  - `201`
  - `readiness_score=56`
  - `status=attention`
- Il trend 7 giorni ha poi restituito la nuova riga del `2026-05-14`
- Questo conferma:
  - route mobile attiva
  - persistenza DB attiva
  - lettura successiva da adapter mobile funzionante

### Limiti residui
- `alerts` attualmente restituisce oggetti minimali:
  - `id`
  - `severity`
  - `message`
  - `created_at`

## SESSIONE 2026-05-14 — Auth mobile reale con token persistence (Codex)

### Implementato backend
- Aggiunta route:
  - `POST /api/v1/mobile/auth/login`
- Aggiornati schemi mobile:
  - `backend/app/schemas/mobile.py`
  - introdotto `MobileLoginRequest`
- Rifinito `backend/app/routers/mobile.py`
  - login mobile ora vive nello stesso namespace del contratto app
  - usa verifica password standard e risposta `MobileAuthResponse`

### Implementato mobile app
- Aggiunto storage sessione persistente:
  - `mobile/src/lib/token-store.ts`
- Aggiunto provider sessione:
  - `mobile/src/lib/session.tsx`
- Aggiornato client HTTP:
  - `mobile/src/lib/api.ts`
  - attach automatico `Authorization: Bearer`
  - refresh automatico su `401`
  - logout locale se il refresh fallisce
- Aggiornata navigazione Expo:
  - `mobile/app/_layout.tsx`
  - `mobile/app/index.tsx`
  - gating auth-aware tra `login` e tab protette
- Aggiunto schermo login:
  - `mobile/app/login.tsx`
- Aggiornato profilo:
  - `mobile/app/(tabs)/profile.tsx`
  - mostra sessione corrente e logout esplicito

### Decisioni prese
- Il client mobile usa solo route mobile namespace:
  - `mobile/auth/login`
  - `mobile/auth/refresh`
- La sessione persistita contiene payload auth mobile completo:
  - token
  - user summary
  - organization summary
- Bootstrap app:
  - se esiste refresh token, l'app prova subito `mobile/auth/refresh`
  - se il refresh fallisce, la sessione viene invalidata localmente

### Verifica eseguita
- Verifica sintattica backend eseguita con `PYTHONPYCACHEPREFIX=/tmp python3 -m py_compile` su:
  - router mobile
  - schema mobile
  - test mobile router
- esito: `OK`
- Nota mobile:
  - aggiunta dipendenza `expo-secure-store` in `mobile/package.json`
  - `mobile/node_modules` non e presente in questo ambiente
  - serve installare/sincronizzare le dipendenze del progetto mobile prima del run Expo successivo

### Prossimi passi consigliati
1. installare dipendenze mobile aggiornate e fare smoke run Expo
2. validare login reale da app contro backend
3. introdurre `GET /api/v1/mobile/players/{player_id}/ml-insight`
4. estendere `alerts` con campi piu utili per staff:
   - `player_id`
   - `player_name`
   - `resolved`

## SESSIONE 2026-05-14 — Mobile `players/{id}/ml-insight` (Codex)

### Implementato backend
- Aggiunta route:
  - `GET /api/v1/mobile/players/{player_id}/ml-insight`
- Aggiornati schemi mobile:
  - `MobilePlayerMlInsightResponse`
  - `MobilePlayerInsightConfidence`
  - `MobilePlayerInsightFactor`
- Rifinito `backend/app/routers/mobile.py`
  - usa scoping tenant-safe gia esistente
  - prende l'ultima `MLPrediction` per giocatore e organizzazione
  - espone:
    - `risk_level`
    - `overload_probability`
    - `confidence`
    - `factors`
    - `recommended_actions`
    - `summary`
    - `model_version`
    - `generated_at`

### Implementato mobile app
- Aggiornato contratto:
  - `mobile/src/lib/contracts.ts`
- Aggiunto fallback mock:
  - `mobile/src/data/mock.ts`
- Aggiunto client:
  - `mobile/src/lib/api.ts`
  - `getMobilePlayerMlInsight()`
- Aggiornata schermata:
  - `mobile/app/players/[id].tsx`
  - mostra insight ML, confidence, top factors e recommended actions

### Decisioni prese
- `ml-insight` resta un adapter mobile dedicato, non una proxy diretta delle route `ml/*`
- I fattori sono ordinati per impatto assoluto e limitati ai piu rilevanti
- Le recommended actions sono derivate dal livello rischio e dai principali fattori negativi

### Verifica eseguita
- verifica sintattica backend eseguita con `PYTHONPYCACHEPREFIX=/tmp python3 -m py_compile` su:
  - schema mobile
  - router mobile
  - test mobile router
- esito: `OK`

### Smoke HTTP reale
- `GET /healthz` -> `200`
- `POST /api/v1/mobile/auth/login` con seed `coach@demo-fc.it / coach123` -> `200`
- `GET /api/v1/mobile/players` con bearer reale -> `200`
- `GET /api/v1/mobile/players/{player_id}/ml-insight` su player reale testato -> `404` con:
  - `No ML insight available for this player`
- `GET /api/v1/ml/wellness/{player_id}` sullo stesso player -> `200`
- nuovo retry su `mobile/players/{player_id}/ml-insight` dopo inferenza e attesa breve -> ancora `404`

### Evidenza pratica importante
- L'endpoint mobile `ml-insight` e' raggiungibile e il contratto errore e' corretto
- Il flusso ML live oggi non materializza una `MLPrediction` leggibile dal mobile adapter nel timing dello smoke eseguito
- Questo punta a un gap residuo tra inferenza live e persistenza/visibilita della prediction salvata

## SESSIONE 2026-05-14 — Rifinitura `mobile/alerts` (Codex)

### Implementato
- Esteso payload mobile alerts con:
  - `player_id`
  - `player_name`
  - `resolved`
- Aggiornati:
  - `backend/app/schemas/mobile.py`
  - `backend/app/routers/mobile.py`
  - `backend/tests/test_mobile_router.py`
  - `mobile/app/(tabs)/alerts.tsx`

### Decisioni prese
- Il dettaglio player e la inbox alerts usano ora lo stesso shape base per gli alert mobile
- `resolved` resta esposto anche se la inbox mobile corrente filtra ancora i non risolti, cosi il contratto non va rifatto quando si allarghera lo scope

### Verifica eseguita
- verifica sintattica backend eseguita con `PYTHONPYCACHEPREFIX=/tmp python3 -m py_compile` su:
  - schema mobile
  - router mobile
  - test mobile router
- esito: `OK`
- smoke HTTP reale:
  - `GET /api/v1/mobile/alerts` con bearer seed reale -> payload `{"items":[]}`
  - quindi endpoint online e shape valida, ma nessun alert aperto disponibile nello stato dati corrente per il token usato

### Prossimi passi consigliati
1. verificare perche `ml/wellness/{player_id}` non rende subito disponibile una `MLPrediction` consumabile da `ml-insight`
2. verificare con dati che generano alert aperti il payload arricchito `mobile/alerts`
3. installare dipendenze mobile e validare le schermate Expo aggiornate

## SESSIONE 2026-05-14 — Indagine persistenza `ml/wellness` -> `ml-insight` (Codex)

### Causa individuata
- `backend/app/routers/ml_wellness.py` passava alla background task:
  - la `AsyncSession` della request
  - un oggetto ORM `Player`
- Questo e' fragile e incoerente con il lifecycle FastAPI:
  - la sessione della request viene gestita dal dependency `get_session`
  - la background task puo eseguire fuori dal punto corretto di ownership della sessione
- Sintomo osservato:
  - inferenza live `GET /api/v1/ml/wellness/{player_id}` -> `200`
  - `GET /api/v1/mobile/players/{player_id}/ml-insight` resta `404`
  - dai log runtime e' emerso anche un secondo blocco concreto:
    - insert fallita per `prediction_date` timezone-aware verso colonna `TIMESTAMP WITHOUT TIME ZONE`

### Correzione applicata
- `_save_prediction()` ora apre una sessione DB dedicata tramite `get_session_context()`
- La background task riceve solo valori primitivi:
  - `player_id`
  - `organization_id`
  - `result`
  - `features`
  - `now`
- Non usa piu la sessione della request ne' l'istanza ORM `Player`
- `prediction_date` viene normalizzato a naive UTC prima dell'insert su `ml_predictions`

### Test aggiunto
- Creato:
  - `backend/tests/test_ml_wellness_router.py`
- Copertura:
  - verifica che `_save_prediction()` usi una sessione dedicata e costruisca una `MLPrediction`

### Verifica eseguita
- verifica sintattica backend eseguita con `PYTHONPYCACHEPREFIX=/tmp python3 -m py_compile` su:
  - `backend/app/routers/ml_wellness.py`
  - `backend/tests/test_ml_wellness_router.py`
- esito: `OK`

### Verifica HTTP reale post-fix
- rieseguita sequenza live su player:
  - `a7da68fe-dc12-40d1-a7a9-a4924f561ea4`
- esiti:
  - `POST /api/v1/mobile/auth/login` -> token valido
  - `GET /api/v1/ml/wellness/{player_id}` -> `200`
  - attesa breve
  - `GET /api/v1/mobile/players/{player_id}/ml-insight` -> `200`
- risposta `ml-insight` confermata con:
  - `risk_level=medium`
  - `overload_probability=0.0`
  - `model_version=wellness-pytorch-1.0.0`
  - `summary` valorizzato

### Stato aggiornato
- gap `ml/wellness` -> `ml-insight` risolto
- la persistenza live in `ml_predictions` e la successiva lettura mobile ora funzionano end-to-end
- L'app Expo usa fetch plain senza TanStack Query / cache / retry policy
- Manca ancora un typed client completo con auth token storage mobile
- `EXPO_PUBLIC_API_URL` va configurato per device fisici o emulatori non-localhost

### Prossimi passi consigliati
1. introdurre auth/token persistence mobile reale
2. aggiungere `mobile/players/{id}/ml-insight`
3. aggiungere `mobile/dashboard` role-aware piu ricco per staff vs player
4. installare tooling test backend nel runtime locale o container per eseguire `pytest` davvero

## SESSIONE 2026-04-30 — Migrazione minima consumer legacy sklearn lato frontend (Codex)

### Audit a tre esperti
- I tre audit convergono su questo punto:
  - `ml-predictive` e i flussi moderni wellness sono gia sostituibili con backend moderni
  - i residui legacy `analytics/*` non hanno ancora equivalenti 1:1 moderni per metriche match-based tipo:
    - `xG`
    - `key passes`
    - `duels won`
- Quindi la strategia corretta non e' “migrare tutto subito”, ma:
  - togliere `analytics/*` dalle superfici attive
  - isolare i componenti legacy non montati
  - non dichiarare la migrazione completa finche non esiste un replacement backend moderno per quelle metriche

### Modifiche applicate
- Aggiornato `frontend/app/players/[id]/dashboard/page-enhanced.tsx`
  - rimosse le chiamate legacy:
    - `/analytics/player/{id}/summary`
    - `/analytics/player/{id}/trend`
  - sostituite con fonti moderne gia presenti:
    - `getPlayerOverview`
    - `getPlayerProgress`
    - `getPlayerReadiness`
    - `getPlayerMatchSummary`
    - `ml/wellness/{id}`
  - la pagina ora non dipende piu dal layer frontend `analytics/*`
- Marcati esplicitamente come legacy/non moderni:
  - `frontend/components/analytics/PlayerRadar.tsx`
  - `frontend/components/analytics/PlayerTrend.tsx`
  - `frontend/components/analytics/SquadTable.tsx`

### Stato reale dopo il patch
- Nelle pagine app attive non risultano piu riferimenti a `/analytics/player/*` o `/analytics/players`.
- Restano solo i tre componenti isolati in `frontend/components/analytics/*`.
- Questi componenti non sono stati migrati perche i backend moderni non espongono ancora un contratto equivalente 1:1.

### Verifica
- `docker exec football_club_platform_frontend npm run build` -> `OK`

### Residuo onesto
- La rimozione completa del layer legacy `sklearn` dal frontend non e' ancora possibile senza:
  - un endpoint moderno per summary/trend match-performance
  - oppure una ridefinizione UX che abbandoni del tutto le vecchie metriche calcio-evento

## SESSIONE 2026-04-30 — Allineamento UI ML + matrice route ML (Codex)

### Completato
- Corretta la pagina `ML Predittivo` per rimuovere informazioni hardcoded fuorvianti.
- Aggiornato `frontend/app/ml-predictive/page.tsx`:
  - rimosso `Framework: sklearn` hardcoded
  - framework ora derivato dinamicamente da `model_version`
  - aggiunta card `Runtime ML` con stato backend reale
  - rimossi KPI fake `MAE` / `R²` hardcoded dalla UI principale
  - `Model version`, `Feature count` e `Prediction date` ora riflettono il payload reale
- Aggiunto documento operativo:
  - `backend/ML_ROUTE_MATRIX.md`
  - classifica le route ML in:
    - `Keep`
    - `Transitional`
    - `Legacy`
    - `Stub Or Disabled`

### Decisione operativa consolidata
- Stack da comunicare nel prodotto: `PyTorch`
- `sklearn` resta solo come layer legacy
- scoring `readiness/progress` non-ML vanno trattati come analytics operativi, non come inferenza ML

### Verifica
- `docker exec football_club_platform_frontend npm run build` -> `OK`

## SESSIONE 2026-04-30 — Audit ML a tre esperti: PyTorch vs sklearn vs fallback (Codex)

### Domanda verificata
- L'utente ha rilevato correttamente un'incoerenza: alcune parti del progetto mostrano o dichiarano `sklearn`, mentre la direzione architetturale prevista sembrava `PyTorch`.

### Verdetto finale
- I tre audit convergono sullo stesso risultato:
  - target architetturale dichiarato: `PyTorch`
  - implementazione runtime reale: `ibrida`
  - nel prodotto convivono:
    - flussi `PyTorch` reali
    - flussi legacy `sklearn`
    - flussi `LightGBM` sintetici / demo
    - flussi euristici o non-ML presentati in UI accanto a concetti ML

### Flussi runtime realmente PyTorch
- `GET /api/v1/ml/readiness/predict`
  - router: `backend/app/routers/ml_readiness.py`
  - service: `backend/app/ml/inference_service.py`
  - model: `backend/app/ml/models/readiness_pytorch.py`
- `GET /api/v1/ml/wellness/{player_id}` + `/status` + `/history/{player_id}` + `/batch`
  - router: `backend/app/routers/ml_wellness.py`
  - feature engine: `backend/app/ml/core/wellness_feature_engine.py`
  - model: `backend/app/ml/models/wellness_pytorch_model.py`
- `GET /api/v1/ml/player-progress/{player_id}`
  - router: `backend/app/routers/ml_player_progress.py`
  - inference: `backend/app/ml/player_progress/inference.py`
  - model: `backend/app/ml/player_progress/model.py`
  - nota: se mancano `torch` o pesi, scende a fallback euristico
- `GET /api/v1/youth-ml/predict-performance/{player_id}` e route correlate
  - predictor wrapper PyTorch: `backend/app/ml/models/performance_predictor.py`
  - model: `backend/app/ml/models/performance_pytorch.py`
  - nota: feature extraction ancora piena di `TODO` / demo fallback

### Flussi runtime legacy sklearn
- `/api/v1/analytics/player/{player_id}/predictions`
- `/api/v1/analytics/retrain`
  - router legacy analytics
  - service: `backend/app/services/ml_analytics_service.py`
  - modelli: `LogisticRegression` + `LinearRegression`
  - artifact `.joblib`

### Flussi runtime non-PyTorch e non-sklearn
- `/api/v1/ml/predict/performance/{player_id}` e `/injury-risk/{player_id}`
  - service: `backend/app/services/ml_predictor.py`
  - usa `LightGBM` sintetico se disponibile
  - altrimenti resta di fatto un percorso fragile/demo
- `/api/v1/players/{player_id}/progress`, `/overview`, `/training-load`, `/readiness`
  - aggregazione backend e scoring rule-based
  - nessun modello ML reale
- `/api/v1/progress-ml/...`
  - heuristics / placeholder
  - commenti espliciti verso `XGBoost` futuro
- `/api/v1/ml/predict_frame`
  - stub/mock

### Frontend: cosa vede davvero l'utente
- `frontend/app/ml-predictive/page.tsx`
  - chiama `ml/wellness/*`
  - quindi vede `PyTorch` reale
  - ma mostra ancora `Framework: sklearn` hardcoded
- `frontend/app/players/[id]/page.tsx`
  - tab ML usa `ml/wellness/{id}` -> `PyTorch`
  - tab wellness usa `progress/overview/training-load` -> aggregazioni backend, non ML
- `frontend/app/players/[id]/progress/page.tsx`
  - usa `ml/player-progress/*`
  - `PyTorch` con fallback possibile
- `frontend/app/wellness/page.tsx`
  - readiness calcolata localmente nel browser
  - quindi UX diversa dal resto dell'app
- componenti analytics legacy (`components/analytics/*`, `players/[id]/dashboard/page-enhanced.tsx`)
  - consumano il layer legacy analytics / sklearn

### Artifact e training
- Artifact PyTorch principali:
  - `backend/app/ml/models/performance_pytorch.pt`
  - `backend/app/ml/models/readiness_pytorch.pt`
  - `backend/app/ml/models/wellness_pytorch.pt`
  - `backend/models/player_multi_task_net.pt`
- Artifact legacy:
  - `backend/app/ml/models/readiness_model.joblib`
- Script principali:
  - `backend/scripts/train_pytorch_models.py`
  - `backend/scripts/train_from_db.py`
  - `backend/app/ml/player_progress/train.py`
  - legacy: `backend/app/ml/pipelines/train_readiness.py`

### Incoerenze chiave trovate
- `backend/models/model_card.json` dichiara `framework: pytorch`
- `backend/README_ML_PROGRESS.md` mostra ancora esempio `framework: sklearn`
- il frontend `ml-predictive` etichetta `sklearn` anche quando usa endpoint PyTorch
- il concetto di `readiness` appare nel prodotto con tre motori diversi:
  - PyTorch
  - rule-based backend
  - calcolo client-side

### Conclusione operativa
- Non esiste oggi un unico stack ML coerente.
- La direzione corretta del progetto e il target da unificare e': `PyTorch`.
- `sklearn` resta solo come layer legacy/compatibilita e non dovrebbe essere mostrato come stack corrente nelle UI moderne.

## SESSIONE 2026-04-30 — Fix definitivo API LAN frontend/backend (Codex)

### Problema reale trovato
- Dopo il fix dei chunk `_next`, il frontend continuava a non caricare dati reali da LAN.
- Root cause confermata:
  - `frontend/next.config.js` hardcodava `NEXT_PUBLIC_API_URL=http://100.100.49.54:8000`
  - `.env` propagava lo stesso valore
  - il bundle client veniva quindi compilato con l'host Tailscale
  - aprendo il sito da `http://192.168.2.161:3000`, il browser chiamava comunque `http://100.100.49.54:8000`
  - risultato: `ERR_CONNECTION_TIMED_OUT` su `players`, `teams`, `questionnaires`

### Correzioni applicate
- Aggiornato `frontend/next.config.js`:
  - rimosso l'hardcode di `NEXT_PUBLIC_API_URL`
- Aggiornato `frontend/lib/api.ts`:
  - la logica browser-side ora sostituisce l'host build-time quando non coincide con `window.location.hostname`
  - questo copre:
    - `localhost`
    - `127.0.0.1`
    - host Docker interni come `backend`
    - host Tailscale diversi dall'host LAN da cui viene aperta la UI
- Aggiornato `frontend/lib/http.ts`:
  - axios usa sempre il resolver centralizzato di `lib/api`
  - eliminata la biforcazione che dipendeva direttamente da `process.env.NEXT_PUBLIC_API_URL`
- Aggiornato `docker-compose.yml`:
  - il frontend ora riceve come default `NEXT_PUBLIC_API_URL=http://backend:8000`
  - lato server/container Next può quindi parlare con il backend via rete Docker
- Aggiornato `.env`:
  - `NEXT_PUBLIC_API_URL=http://backend:8000`

### Effetto architetturale voluto
- Lato server/container:
  - Next usa `http://backend:8000`
- Lato browser:
  - il bundle riconosce che `backend` non coincide con l'host della pagina
  - ricalcola automaticamente `http://<hostname-browser>:8000`
  - esempio da LAN:
    - pagina `http://192.168.2.161:3000`
    - API risolte a `http://192.168.2.161:8000`

### Verifiche eseguite
- Rebuild/restart frontend:
  - `docker compose ... up -d frontend` -> `OK`
  - `next build` -> `Compiled successfully`
  - `next start -p 3000` -> `Ready`
- Frontend HTTP:
  - `GET http://127.0.0.1:3000/questionnaires` -> `200`
- Backend LAN reale:
  - `GET http://192.168.2.161:8000/api/v1/players/?limit=5` -> `200`
  - `GET http://192.168.2.161:8000/api/v1/teams/` -> `200`
  - `GET http://192.168.2.161:8000/api/v1/questionnaires/` -> `200`
- Presenza dati confermata:
  - `players` payload non vuoto
  - `teams` payload non vuoto
  - `questionnaires` payload non vuoto
- Bundle compilato verificato:
  - nessuna occorrenza di `100.100.49.54` nei path static/server della `.next`
  - presente la nuova logica con host build-time `backend` + override browser `window.location.hostname`

### Stato dopo il fix
- Problema `ERR_CONNECTION_TIMED_OUT` verso `100.100.49.54:8000` corretto strutturalmente.
- La piattaforma ora serve:
  - asset frontend corretti su `:3000`
  - dati API reali su `:8000`
  - risoluzione host coerente anche da accesso LAN

### Residuo onesto
- Non ho eseguito in questa sessione un browser visuale remoto completo da un secondo device con DevTools aperto.
- Le verifiche HTTP e bundle sono però coerenti con la correzione del problema segnalato.

## SESSIONE 2026-04-30 — Audit profondo + completamento demo operativa (Codex)

### Audit reale eseguito
- Verificati runtime e API core del progetto già attivi su:
  - frontend `:3000`
  - backend `:8000`
  - database `:5432`
- Confermato che i dati demo principali esistono già nel DB (`players`, `wellness_data`, `athletes`, `sessions`, `predictions`, `alerts`), ma con mismatch tra:
  - frontend/pages
  - endpoint esposti
  - modelli legacy EAV (`wellness_sessions`, `training_attendance`)
  - modelli nuovi (`wellness_data`, `sessions`, `session_participation`)

### Problemi trovati
- `GET /api/v1/players/{id}/progress` andava in `500`.
- `GET /api/v1/players/{id}/training-load` andava in `500`.
- `overview` per molti giocatori risultava quasi vuoto perché leggeva solo il layer legacy.
- Mancavano endpoint reali per i form frontend:
  - `POST /api/v1/sessions`
  - `GET /api/v1/wellness`
  - `POST /api/v1/wellness`
- La pagina `frontend/app/wellness/page.tsx` era ancora una demo statica con ID finti e link non coerenti.
- `data-hub/jobs` non aveva record visibili.
- `sync-monitoring` aveva metriche storiche ma nessun dato recente giornaliero.

### Fix backend completati
- Aggiornato `backend/app/routers/progress.py`:
  - corretto il bug di response che causava `500` su `progress`
  - aggiunto fallback da `wellness_data` quando il layer EAV legacy è vuoto
  - riscritto il calcolo `training-load` per usare i dati realmente presenti (`session_participation` e fallback `wellness_data.training_load`)
  - migliorato `overview` con fallback reali su `wellness_data`, conteggio training days e metric summaries
- Aggiornato `backend/app/routers/sessions.py`:
  - aggiunto `POST /api/v1/sessions/` compatibile con il form frontend
  - mapping supportato per tipi `TRAINING`, `FRIENDLY`, `RECOVERY`, `GYM`, `TACTICAL`
- Aggiornato `backend/app/routers/wellness.py`:
  - aggiunti `GET /api/v1/wellness/` e `POST /api/v1/wellness/`
  - supportati filtri `team_id`, `player_id`, `date_from`, `date_to`
  - creazione `training_load` automatica da `srpe * session_duration_min`
  - migliorato il lookup della heatmap per cercare anche i valori più recenti in una finestra retrospettiva

### Fix frontend completati
- Rifatta `frontend/app/wellness/page.tsx`:
  - rimossa la demo statica hardcoded
  - ora carica team, player e wellness entries reali dal backend
  - grid/list funzionanti con link coerenti a `wellness/[id]`
  - aggiunto accesso a `Nuova Entry`

### Dati demo inseriti in questa sessione
- Creata via API una nuova sessione demo su `Primavera`:
  - `2026-04-30 16:30 UTC`
  - focus `Possesso + transizioni`
  - load `570`
- Creata via API una nuova wellness entry demo per il player:
  - `25d310ca-6f09-4628-a89b-56b43793ed9b`
  - data `2026-04-30`
  - `sleep_quality=4`, `sleep_hours=7.8`, `training_load=570`
- Inseriti nel DB 3 record demo per `data_import_jobs`:
  - `csv_players` -> `done`
  - `csv_wellness` -> `done`
  - `playermaker_xlsx` -> `running`
- Inseriti nel DB 3 record demo recenti per `sync_operations`:
  - `wellness_to_readings success`
  - `session_to_session success`
  - `wellness_to_readings failure`

### Verifiche eseguite
- API:
  - `GET /healthz` -> `OK`
  - `GET /readyz` -> `OK`
  - `GET /api/v1/players/{id}/progress?...` -> `OK`
  - `GET /api/v1/players/{id}/training-load` -> `OK`
  - `GET /api/v1/players/{id}/overview?period=7d` -> `OK`
  - `GET /api/v1/wellness/?limit=...` -> `OK`
  - `POST /api/v1/sessions/` -> `OK`
  - `POST /api/v1/wellness/` -> `OK`
  - `GET /api/v1/data-ingestion/jobs?limit=10` -> `OK` con job demo visibili
  - `GET /api/v1/sync/metrics` -> `OK` con `daily_stats` popolati sul `2026-04-30`
- Frontend:
  - `docker exec football_club_platform_frontend npm run build` -> `OK`
  - runtime frontend su `:3000` inizialmente KO per asset `_next/static` con `404`
  - dopo fix compose + recreate frontend:
    - `GET /` -> `200`
    - `GET /questionnaires` -> `200`
    - `GET /_next/static/chunks/app/layout-*.js` -> `200`

### Fix runtime frontend 3000
- Individuato problema reale sul servizio `football_club_platform_frontend`:
  - `docker-compose.yml` avviava il frontend con `npm run dev`
  - mountava anche uno stato `.next` separato
  - risultato: cache/build incoerente e chunk runtime mancanti (`layout.js`, `main-app.js`, `app-pages-internals.js`)
- Evidenze dai log:
  - `NormalizeError: Requested and resolved page mismatch`
  - `Cannot find module './1638.js'`
- Correzioni applicate:
  - in `docker-compose.yml` rimosso il mount `/app/.next`
  - cambiato comando frontend da `npm run dev` a:
    - `sh -lc "rm -rf .next && npm run build && npm run start"`
  - ricreato il container frontend con `docker compose ... up -d frontend`
- Migliorato anche `frontend/lib/api.ts`:
  - se `NEXT_PUBLIC_API_URL` punta a `localhost` ma il browser apre il sito da IP LAN, il frontend usa automaticamente `http://<hostname>:8000`
  - evita il prossimo blocco lato API quando il sito viene aperto da un altro dispositivo in rete

### Residuo reale
- La heatmap wellness per alcuni team può ancora risultare parzialmente vuota se quel team non ha feature/prediction recenti abbastanza vicine alla data target.
- Il player overview migliora molto col fallback, ma la profondità dei KPI dipende ancora dal mix di dati legacy vs nuovi modelli presenti per ciascun atleta.
- Non ho eseguito un browser E2E visuale completo pagina per pagina; la verifica è stata fatta via build frontend e chiamate HTTP reali.

## SESSIONE 2026-04-30 — Alias progetto `nextgoal` + chiusura immediata (Codex)

### Completato
- Letto `STATUS.md` in apertura sessione come richiesto dalle istruzioni workspace.
- Confermato che `nextgoal` punta al progetto `Football Club Platform`.
- Nessuna modifica operativa al codice o all'infrastruttura: sessione chiusa subito dopo l'apertura su richiesta utente (`exit`).

### Pendente
- Resta invariato tutto il pendente tecnico gia documentato nelle sessioni precedenti.

### Decisione
- Nessun cambiamento di scope o priorita in questa sessione.

## SESSIONE 2026-04-29 — Alias progetto `nextgoal` (Codex)

### Completato
- Aggiornato `/DATA/AGENTS.md` per trattare `vai in nextgoal` e `apri nextgoal` come alias di Football Club Platform.
- Alias aggiunto sia per il path workspace storico sia per il path reale attivo:
  - `/DATA/AppData/big-bear-openclaw/workspace/football-club-platform`
  - `/DATA/progetti/football-club-platform`

### Decisione
- Da ora `nextgoal` e `football club platform` sono equivalenti come nome progetto nelle istruzioni operative del workspace.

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

## SESSIONE 2026-05-18 — Stabilizzazione backend per mobile (Codex)

### Problema rilevato
- `nextgoal-backend.service` in restart loop durante bootstrap app.
- errore confermato da `systemctl/journalctl`:
  - `OSError: libgomp.so.1: cannot open shared object file`
  - origine: import `lightgbm` in `backend/app/services/ml_predictor.py`.

### Fix applicato
- Patch in `backend/app/services/ml_predictor.py`:
  - import LightGBM ora gestisce `ImportError` **e** `OSError`.
  - aggiunto fallback runtime euristico per:
    - `predict_performance`
    - `predict_injury_risk`
  - `get_feature_importance` ora non crasha se modello assente.
  - `model_version` esplicita fallback (`heuristic_v1_fallback`) quando LightGBM non disponibile.

### Verifica
- `PYTHONPYCACHEPREFIX=/tmp python3 -m py_compile backend/app/services/ml_predictor.py` -> OK
- stato servizio osservato: unit presente e avviabile, ma il riavvio finale dipende da esecuzione `sudo systemctl` con password utente.

### Prossimi passi
1. eseguire localmente con password:
   - `sudo systemctl daemon-reload`
   - `sudo systemctl restart nextgoal-backend.service`
   - `sudo systemctl status nextgoal-backend.service --no-pager -l`
2. validare endpoint mobile principali (`/api/v1/mobile/*`) dopo restart.
3. opzionale hardening host: installare `libgomp1` per riabilitare LightGBM nativo.

## SESSIONE 2026-07-13 — Fix 500 su GET /api/v1/teams (permessi PGDATA)

### Diagnosi
- Riprodotto: `GET /api/v1/teams` autenticato → 500.
- Stack trace (journalctl `nextgoal-backend`): `asyncpg.exceptions.InsufficientPrivilegeError: could not open file "base/18024/18773": Permission denied` da `teams.py:119`.
- **Non era un problema di GRANT SQL**: runtime e Alembic usano lo stesso utente `app` (env.py sovrascrive `sqlalchemy.url` con `settings.DATABASE_URL`); query su `information_schema`: 0 tabelle senza privilegi per `app`, 90/90 tabelle owned da `app`.
- Causa reale: l'intera PGDATA del container `football_club_platform_db` (volume `football-club-platform_postgres_data`) era owned da uid 999/gid 1000 (**Francesco:samba**, utenti host) invece di uid 70 (`postgres` in alpine). Postgres apre gli heap file in O_RDWR → EACCES. Residuo dell'hotfix auth: un `chown -R` host ha colpito anche il volume docker (2213 file/dir interessati).

### Fix applicato
- `docker exec football_club_platform_db chown -R postgres:postgres /var/lib/postgresql/data && chmod 700 /var/lib/postgresql/data`
- `docker restart football_club_platform_db`
- Scelta motivata: nessuna migration GRANT necessaria (i grant SQL erano corretti); il fix di categoria è ripristinare l'ownership filesystem. Migration idempotente di GRANT non avrebbe risolto né prevenuto questo guasto.

### Verifica (smoke autenticato, admin)
- `GET /api/v1/teams` → **200** (`{"teams":[],"total":0,...}`)
- `players` → 200, `injuries` → 200, `sessions/` → 200, `tracking/snapshots` → 200, `wellness/` → 200
- `training-load` → 405 (il router espone solo POST, nessun GET: non è un errore)
- `external-load`, `alerts`, `metrics/readiness` → 404 (route inesistenti con questi path: nessun 500)

### Attenzione / prevenzione
- MAI eseguire `chown -R` host su path che includono `/var/lib/docker/volumes/`.
- Nota separata (pre-esistente, non toccata): job notturno `calc_metrics` fallisce con `relation "player_metrics_daily" does not exist` → manca migration/tabella, da sistemare a parte.
