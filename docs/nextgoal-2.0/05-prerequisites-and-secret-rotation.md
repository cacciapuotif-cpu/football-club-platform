# Prerequisiti pre-Fase 1

## Identità

La platform conia UUID e il servizio questionari usa lo stesso `athlete_id`.
`PUT /internal/provisioning/athletes/{athlete_id}` accetta esclusivamente UUID
atleta, UUID squadra, anno di nascita e stato. L'upsert non legge né scrive
`restricted`, non crea consensi e trasforma una rimozione dalla rosa in
`active=false`. Le mutazioni della rosa inviano l'evento; l'endpoint admin
`POST /api/v1/questionnaires/provisioning/teams/{team_id}` riconcilia una rosa
completa in modo idempotente dopo un'indisponibilità temporanea.

## Registry forecast

`core.forecast_validation` espone l'ultimo backtest per `(target, model)`.
L'API sceglie l'esito più recente del target e serve la generazione più recente
di `core.forecast_point` soltanto se `passed=true`. Un nuovo esito negativo
rende il target `unvalidated` con `points=[]` senza interventi frontend. Il job
P0 che esegue i backtest deve inserire ogni esito, anche i fallimenti, in
`core.forecast_backtest`; non deve aggiornare o cancellare la cronologia.

## Secret ZimaOS e rotazione

I file `.env` della platform e del servizio questionari sono il backing store
locale del deploy Compose su ZimaOS: sono ignorati da Git e hanno permessi 600.
Il BFF conserva soltanto due credenziali applicative:

- `QUESTIONNAIRE_BFF_READ_API_KEY`, valida solo sulle letture aggregate/auditate;
- `QUESTIONNAIRE_PROVISIONING_API_KEY`, valida solo sull'upsert pseudonimo.

Il token staff del servizio questionari non viene più copiato nel BFF. Per una
rotazione coordinata di ruoli DB, token staff e token inter-servizio:

```bash
./scripts/rotate_nextgoal_service_secrets.sh
cd nextgoal-questionnaires
/usr/lib/docker/cli-plugins/docker-compose up -d --build --force-recreate
cd ..
/usr/lib/docker/cli-plugins/docker-compose up -d --build --force-recreate backend
./scripts/check_nextgoal_secret_store.sh
```

La procedura genera valori casuali, cambia le password dei ruoli PostgreSQL,
aggiorna atomicamente solo i file ambiente ignorati e non stampa i valori. La
rotazione è coordinata e può causare una breve indisponibilità tra i due
restart. Su un'installazione ZimaOS configurata tramite UI, gli stessi nomi
vanno memorizzati nel secret/environment store dell'app invece che nei file;
il codice e i Compose non richiedono modifiche.
