# NextGoal 2.0 — Contratto backend/BFF

Data implementazione: 2026-08-08

## Confine e autenticazione

Il browser usa solo il backend principale sotto `/api/v1`. Il backend verifica
ruolo staff e tenant, poi chiama il servizio questionari con una credenziale
server-to-server e inoltra l'UUID dell'utente in `X-Staff-Actor-ID`. Il servizio
questionari registra le letture atleta nell'audit art. 9.

Gli UUID `athlete_id` sono canonici e devono essere uguali nei due servizi. Il
servizio questionari non contiene nomi o contatti; il BFF aggiunge il nome
abbreviato solo dopo il controllo tenant. Telefono, token completo e righe raw
di dispatch non fanno parte di nessuna response.

Variabili del backend principale:

- `QUESTIONNAIRE_SERVICE_URL`;
- `QUESTIONNAIRE_BFF_READ_API_KEY` (sola lettura degli aggregati);
- `QUESTIONNAIRE_PROVISIONING_API_KEY` (solo upsert atleta pseudonimo);
- `QUESTIONNAIRE_SERVICE_TIMEOUT_SEC` (default 5 secondi).

Se URL o chiave mancano, il BFF fallisce chiuso con `503`.

## Endpoint pubblicati dal BFF

- `GET /api/v1/athletes/{id}/readiness`;
- `GET /api/v1/athletes/{id}/metrics`;
- `GET /api/v1/athletes/{id}/forecast?target=...`;
- `GET /api/v1/insights/today?team_id=...`;
- `POST /api/v1/insights/assistant`;
- `GET /api/v1/questionnaires/dispatch-summary?team_id=...&window=7d`.

`/metrics` usa `MetricVsBaseline { code, current, baseline_mean, baseline_sd,
z, vs_normal, baseline_ready }` per indice e componenti wellness, sRPE,
sprint e ACWR EWMA. `vs_normal` ammette solo `below`, `within`, `above`; lo
z-score e la direzione sono calcolati esclusivamente dal producer. Il query
parameter opzionale `as_of=YYYY-MM-DD` rende il confronto storico ripetibile.

Le risposte di lista/dettaglio Wellness e il dettaglio Sessione incorporano la
stessa forma, risolta per atleta e data della rilevazione/sessione. Le letture
di pagina hanno concorrenza limitata. Se il producer non risponde o viola il
contratto — inclusi `athlete_id` o `as_of` diversi dalla richiesta — il BFF
conserva la risorsa primaria ma restituisce metriche core con `current=null`:
il frontend non ricostruisce né baseline né valori relativi.

Invarianti del contratto:

- `current=null`: `z` e `vs_normal` sono null;
- `baseline_ready=false`: si espone al massimo il valore grezzo, senza
  baseline o direzione inventata;
- baseline pronta con deviazione standard zero o dati non sufficienti per uno
  z-score: `z=null` e `vs_normal="within"`;
- baseline pronta e variabile: la direzione deriva dallo z-score server-side.

## Gate e stati onesti

- Readiness e fattori sono calcolati nel servizio, mai dal client.
- Le superfici baseline sono render-only: non calcolano medie, deviazioni,
  z-score o direzioni nel browser.
- Il burn-in readiness richiede 28 osservazioni contigue di carico e almeno 14
  osservazioni wellness precedenti.
- Le card entrano nella response solo con baseline pronta, dati completi,
  readiness amber/red, wellness z <= -1 e trend carico fuori 0.8–1.3.
- Il testo resta non causale e termina con “vale un check”.
- `core.forecast_validation` riflette l'ultimo backtest per target/modello. I
  punti con intervallo vengono serviti solo quando l'esito corrente è passato;
  un fallimento successivo restituisce `unvalidated` e `points: []`.
- Il BFF rifiuta anche un upstream non validato che contenesse punti.

## Dispatch summary

La migrazione `0006_dispatch_target_identity` persiste `session_date` e
`session_id` nel log append-only. Il riepilogo raggruppa per target giornaliero
distinto; `session_id` resta disponibile per audit ma non moltiplica il tasso:

`(athlete_id, questionnaire_id, session_date)`.

Retry e reissue dello stesso target contano una sola volta. Il numeratore conta
i target con risposta unica; il denominatore tutti i target distinti nella
finestra. Le righe legacy senza `session_date` sono escluse dal rapporto e
riportate in `unattributed`.

`delivered` è `null` finché non viene implementato un callback affidabile del
provider: non viene ricavato artificialmente da `sent`.

## Assistente ancorato

`POST /api/v1/insights/assistant` non inoltra il prompt a un LLM. Il prompt
seleziona soltanto una delle tre viste server-side ammesse: readiness onesta,
forecast readiness con backtest corrente superato, feed insight gated. Il
testo dell'utente non viene interpolato nella risposta.

Le richieste su rischio, infortuni, diagnosi, probabilità, percentuali o claim
causali falliscono chiuse con `status=no_data`, `answer="Nessun dato."` e zero
evidence. Lo stesso accade se manca l'identità atleta riconciliata, se il dato
non è pronto o se l'upstream viola il contratto. Le risposte grounded portano
evidence e caveat espliciti; nessun telefono, log dispatch o dato raw entra nel
contratto.

La UI rende direttamente `answer`, `caveats` ed `evidence`; non calcola
readiness, forecast, ammissione delle card o testo alternativo nel browser.
