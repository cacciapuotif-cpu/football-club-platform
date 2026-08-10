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
- `GET /api/v1/questionnaires/dispatch-summary?team_id=...&window=7d`.

`/metrics` usa la forma uniforme `current/baseline_mean/baseline_sd/z/
vs_normal/baseline_ready` per wellness, sRPE, sprint e ACWR EWMA.

## Gate e stati onesti

- Readiness e fattori sono calcolati nel servizio, mai dal client.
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
`session_id` nel log append-only. Il riepilogo raggruppa per target distinto:

`(athlete_id, questionnaire_id, session_date, session_id)`.

Retry e reissue dello stesso target contano una sola volta. Il numeratore conta
i target con risposta unica; il denominatore tutti i target distinti nella
finestra. Le righe legacy senza `session_date` sono escluse dal rapporto e
riportate in `unattributed`.

`delivered` è `null` finché non viene implementato un callback affidabile del
provider: non viene ricavato artificialmente da `sent`.
