# NextGoal Questionnaires

Backend FastAPI separato per questionari athlete-data, predisposto per raccolta
gated dal consenso e pseudonimizzazione.

## Confine dati

- `app_role` usa esclusivamente `DATABASE_URL` e lo schema `core`.
- `identity_service_role` usa esclusivamente `RESTRICTED_DATABASE_URL` e lo
  schema `restricted`.
- `migration_owner` e' l'unico owner di schemi e tabelle; la relativa
  credenziale e' disponibile solo al servizio one-shot `migrate`.
- `app_role` non riceve grant su `restricted`.
- La revision manuale `0001_initial_schema` definisce identita', atleta,
  sessioni wearable, questionari, token, risposte, punteggi, consensi, trigger
  e indici parziali. Non usa autogenerate.
- La revision `0002_audit_dispatch_logs` aggiunge il log accessi nello schema
  `audit` e il log dispatch WhatsApp nel core, entrambi append-only per
  `app_role`.
- La revision `0005_identity_erasure_privilege` concede il solo `DELETE` su
  `restricted.athlete_identity` a `identity_service_role`; `app_role` resta
  escluso dallo schema PII e non e' owner di alcuna tabella.
- La revision `0006_dispatch_target_identity` aggiunge al log dispatch gli
  identificatori pseudonimi del target necessari a deduplicare retry e reissue.
- La revision `0007_identity_forecast_registry` aggiunge storico backtest,
  registry dell'ultimo esito e punti forecast con intervallo vincolato.
- PostgreSQL e Redis sono self-hosted; lo scaffold non usa storage cloud.

## Avvio

```bash
cp .env.example .env
docker compose up --build
curl http://localhost:8080/health
```

Compose esegue `alembic upgrade head` tramite il servizio `migrate` prima di
avviare l'app. La risposta health è `200` solo se gli engine `core` e `identity`
completano entrambi una query; in caso contrario risponde `503`.

Le letture BFF usano `BFF_READ_API_KEY`; il provisioning one-way degli UUID
usa `PROVISIONING_API_KEY`. Queste credenziali non autorizzano consenso,
risposte, erasure o letture PII. Il token `STAFF_API_KEY` resta separato per le
sole operazioni amministrative del servizio.

## Consenso

Le operazioni sul consenso richiedono autenticazione staff con
`Authorization: Bearer <STAFF_API_KEY>`:

- `POST /athletes/{id}/consent` concede un consenso versionato;
- `POST /athletes/{id}/consent/withdraw` ritira tutti i consensi attivi del
  tipo richiesto senza cancellare lo storico;
- `GET /athletes/{id}/consent/status` restituisce soltanto i flag
  pseudonimizzati `processing`, `art9` e `guardian`.

`ConsentService.require_consent()` è il controllo applicativo da invocare nella
transazione di submit. Il trigger PostgreSQL `core.enforce_consent` rimane il
secondo livello di enforcement. Entrambi applicano letteralmente
`birth_year >= extract(year from now())::int - 18` per determinare lo stato di
minore.

## Magic-link

`TokenService` emette token casuali da 256 bit con durata configurata da
`TOKEN_TTL_HOURS`. Un reissue invalida i link aperti dello stesso target prima
di crearne uno nuovo. `validate()` è soltanto un pre-check read-only per la UX;
la barriera al submit è `consume()`, implementato con un singolo
`UPDATE ... WHERE used_at IS NULL RETURNING token` e da eseguire nella stessa
transazione dell'inserimento della risposta.

I log applicativi riportano esclusivamente gli ultimi sei caratteri del token.
Inoltre gli engine SQLAlchemy usano `hide_parameters=True`, così i parametri SQL
sensibili non vengono inclusi nei messaggi diagnostici.

## Form pubblico

Il token è l'unica credenziale per gli endpoint pubblici:

- `GET /form/{token}` restituisce questionario e domande ordinate, senza dati
  atleta o PII;
- `POST /form/{token}` consuma il token, ricontrolla il consenso, valida tutte
  le risposte e salva response/item in un'unica transazione.

Il body del submit contiene esclusivamente `answers: [{code, value}]`:
`athlete_id`, questionario, data e sessione provengono sempre dal token. I
valori vengono salvati grezzi; `reverse_scored` non viene applicato in scrittura.
Errori di validazione, consenso o unicità causano il rollback anche del consumo
del token. Per evitare che il token presente nel path finisca nei log HTTP,
Uvicorn viene avviato con access log disabilitato.

## Frontend pubblico

`frontend/` contiene l'app React/Vite mobile-first per la rotta `/{token}`.
Carica e invia il questionario sulle API same-origin `/form/{token}`, non
mostra PII e non include analytics o logging client. Le scale Likert 1-5 e
CR10 0-10 usano controlli radio rapidi; `numeric` usa un input numerico e
`choice` un input testuale accessibile, coerente con lo schema corrente che non
archivia un catalogo di opzioni.

```bash
cd frontend
npm install
npm test
npm run build
```

`index.html` imposta `Referrer-Policy: no-referrer` e una CSP restrittiva con
`upgrade-insecure-requests`; `public/_headers` replica la policy, aggiunge HSTS
e disabilita sensori non necessari. In produzione la directory `dist/` deve
essere pubblicata esclusivamente dietro un terminatore TLS con fallback SPA
verso `index.html`. HTTP e' ammesso soltanto per `localhost` durante lo
sviluppo.

## Dispatch WhatsApp

`DispatchService` controlla prima il consenso di contatto
`whatsapp_optin`. Se assente o ritirato registra `opted_out` senza lookup PII,
token o chiamata al provider. L'opt-in WhatsApp non sostituisce mai i consensi
`processing`, `art9_special` e, per i minori, `minor_guardian` richiesti al
submit.

Il telefono viene letto da `restricted.athlete_identity` esclusivamente tramite
`IdentityService` e una sessione `identity_service_role`. Il messaggio template
riceve una sola variabile: `https://form.nextgoal/{token}`. Nel core vengono
salvati soltanto suffisso token, provider, id provider, stato e codice errore.

Provider configurabili con `WHATSAPP_PROVIDER`:

- `360dialog`: usa `WHATSAPP_API_KEY`, `WHATSAPP_TEMPLATE_NAME` e
  `WHATSAPP_TEMPLATE_LANGUAGE`;
- `twilio`: usa `WHATSAPP_API_KEY` come auth token,
  `TWILIO_ACCOUNT_SID`, `WHATSAPP_SENDER` e
  `WHATSAPP_TEMPLATE_NAME` come Content SID approvato;
- `mock`: riservato ai test.

## Scoring derivato

Il job RQ `jobs.scoring.compute_derived_scores` calcola e aggiorna in modo
idempotente `core.derived_score` per atleta e data:

- `srpe_load`: somma per sessione di `rpe_cr10 * duration_min`;
- `wellness_z`: media degli item dopo l'eventuale reverse scoring. Il baseline
  usa al massimo le 28 osservazioni precedenti dello stesso atleta e richiede
  almeno 14 osservazioni; la deviazione standard e' quella della popolazione;
- `acwr_ewma`: rapporto tra EWMA 7 e 28 sulla sequenza giornaliera contigua di
  carichi osservati che termina nella data richiesta; un giorno mancante non
  viene trattato come zero o compresso e la ricorrenza riparte dalla prima
  nuova osservazione;
- `readiness_flag`: resta `baseline` fino a 28 osservazioni di carico e rimane
  nullo, anche dopo il burn-in, quando wellness o ACWR non sono disponibili.

ACWR viene esportato esclusivamente come `load_trend_monitoring` insieme alla
costante `ACWR_DISCLAIMER`: e' monitoraggio del trend di carico, non una
predizione o una stima del rischio di infortunio. I valori grezzi delle
risposte non vengono modificati.

`enqueue_wearable_session_scoring` e' l'hook da chiamare dopo il commit di un
upload wearable. Compose avvia inoltre un worker RQ con scheduler e registra un
recupero notturno alle `SCORING_NIGHTLY_HOUR_UTC`; il job ricalcola i target
wearable e questionnaire della finestra `SCORING_RECOVERY_DAYS`, usando sempre
la loro `session_date` originale.

## Operazioni GDPR

Gli endpoint staff richiedono `Authorization: Bearer <STAFF_API_KEY>` e usano
`STAFF_ACTOR_ID` come fallback. Il BFF passa l'UUID reale dell'utente
autorizzato in `X-Staff-Actor-ID`, che viene registrato nell'audit:

- `GET /athletes/{id}/responses` legge risposte e item senza PII e inserisce in
  `audit.data_access_log` una riga append-only per ogni risposta letta (oppure
  una riga con `response_id` nullo se il risultato e' vuoto);
- `DELETE /athletes/{id}` elimina soltanto la riga identita' tramite
  `identity_service_role`, recidendo il legame tra persona e UUID core;
- `DELETE /athletes/{id}?full=true` esegue anche la cascata da `core.athlete`.

Entrambe le erasure registrano actor, UUID atleta, tipo di cancellazione e
contesto nell'audit esistente. Le righe audit non hanno PII, non hanno FK verso
`core.athlete` e restano intenzionalmente disponibili dopo la cancellazione
totale per accountability. Se la cascata core fallisce dopo la cancellazione
PII, la de-identificazione resta acquisita e il full erasure e' ritentabile.

Il job RQ `jobs.retention.run_retention` elimina in modo idempotente le
`questionnaire_response` con `submitted_at` precedente a `RETENTION_DAYS`; gli
item seguono per cascata. I `derived_score` seguono la policy indipendente
`DERIVED_SCORE_RETENTION_DAYS`. `scheduler-init` registra il job giornaliero a
`RETENTION_NIGHTLY_HOUR_UTC`, separato dal recupero scoring. I log contengono
soltanto i conteggi eliminati e i periodi applicati.

I controlli consenso non usano cache: `art9_special` viene ricontrollato nella
transazione di ogni submit e `whatsapp_optin` prima di ogni lookup identita',
emissione token e dispatch.

## Readiness, forecast e insight

Gli endpoint staff pseudonimi consumati dal BFF sono:

- `GET /athletes/{id}/readiness`;
- `GET /athletes/{id}/metrics`;
- `GET /athletes/{id}/forecast?target=readiness|wellness_index|srpe_load|acwr_ewma`;
- `GET /insights/today?team_id=...`;
- `GET /questionnaires/dispatch-summary?team_id=...&window=7d`.

Readiness, fattori e ammissione delle card sono calcolati esclusivamente nel
servizio. Finché non esiste un registry di forecast con backtest passato, il
forecast restituisce `baseline` o `unvalidated` con `points: []`. Il riepilogo
dispatch è aggregato per target distinto e non espone telefoni, id provider o
righe raw. `delivered` resta `null` in assenza di callback provider verificato.

## Prima del go-live

- Popolare i cinque item reali `daily_wellness` e l'item sRPE, verificando la
  licenza degli strumenti validati.
- Completare DPIA e sign-off DPO per dati art. 9 di minori prima della raccolta
  in produzione.
- Collegare `core.wearable_session` alla pipeline esistente
  `CanonicalSessionLoad -> training_load` per alimentare lo scoring del pilota.

## Test

```bash
python -m pip install -e '.[dev]'
pytest
```

Test PostgreSQL reali, inclusi round-trip migration e confini dei ruoli:

```bash
docker compose --profile test run --rm --build test
```

Comandi Alembic manuali, eseguiti con `MIGRATION_DATABASE_URL`:

```bash
alembic upgrade head
alembic downgrade base
```
