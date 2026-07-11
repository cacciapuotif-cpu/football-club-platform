# NextGoal ML Architecture

Ultimo aggiornamento: 2026-07-11

## Principio a due stadi

La pipeline readiness usa due stadi separati.

Stadio 1: feature engineering scientifico e permanente. Questo strato prepara
feature giornaliere da wellness, carico interno, carico esterno e storico
infortuni. La specifica Fase 2 include `days_since_last_injury`,
`injuries_last_365d`, `noncontact_injuries_last_365d` e
`is_returning_from_injury`. Le feature devono essere osservabili, ricalcolabili e indipendenti
dal motore decisionale.

Stadio 2: decision engine dietro contratto stabile. Oggi il motore atteso e
`rules-v1`; domani un modello `ml-vX` potra sostituirlo senza cambiare il
contratto API di readiness.


## Ingestion source-agnostic

Gli importer di carico esterno implementano `BaseLoadImporter` e producono
`CanonicalSessionLoad`. `playermaker.py` e la prima implementazione permanente;
`generic_csv.py` permette import CSV tramite mapping YAML colonne-campi.

Le definizioni metriche source-specific sono in `source_metric_definitions`. Il
feature store non deve copiare soglie vendor-specific: usa nomi canonici e
calcola metriche a soglia solo entro la stessa sorgente.

`player_source_keys` risolve identita cross-sorgente prima del fallback per nome.
Per Playermaker la chiave registrata e nome normalizzato + anno di nascita.

## Data foundation

Le injury reali sono registrate in `injury_events`. Le sessioni di carico sono
registrate in `training_load`.

Per il carico interno manuale, `srpe_load = duration_min * rpe`.

Per dati esterni Playermaker, `rpe` e `srpe_load` restano `NULL` quando il file
non li contiene. Non si stimano RPE o wellness da distance, sprint o accelerazioni.

## Readiness e soglie

Le soglie operative previste per `rules-v1` sono:

- ACWR > 1.5: rischio elevato.
- ACWR < 0.8: sottocarico, rischio moderato.
- Weekly load change > +15%: flag incremento carico.
- Monotony > 2.0: flag monotonia alta.
- Strain nel top decile del player: flag strain alto.
- Hooper index > baseline + 1.5 SD: flag wellness peggiorato.
- Data completeness < 0.5: `insufficient_data`.

Il motore deve dichiarare nei `triggered_factors` il segnale usato. In `rules-v1`, ritorno da infortunio entro 28 giorni + ACWR in salita rapida aggiunge un fattore dedicato con `explanation_it`. Quando il
carico interno non e disponibile, deve usare il miglior carico esterno
disponibile, ad esempio distanza totale Playermaker, senza cambiare il contratto
di risposta.

## Import da Playermaker

L'importer permanente si trova in `backend/app/importers/playermaker.py`.

Comando:

```bash
python -m app.importers.playermaker --file <path.xlsx> --org <org_id> [--pseudonymize] [--dry-run]
```

Il file atteso e un export XLSX Playermaker con foglio `Raw Data Dump`.
L'importer legge solo le colonne necessarie e usa lettura streaming per evitare
di caricare in memoria file da decine di MB.

### Regole di granularita

Il Raw Data Dump contiene righe a granularita `player x Session Id x Phase Id`.
Le righe `Full Training` e `Full Match` sono i totali di sessione e sono le sole
righe usate come carico principale.

Le fasi `Opposed`, `Unopposed`, `1st`, `2nd`, `3rd`, `3th`, `4th` si
sovrappongono ai totali e vengono scartate per evitare doppio conteggio.

Fallback match: se per un player-sessione match non esiste `Full Match` ma
esistono i tempi, l'importer somma i tempi e salva
`aggregated_from_phases=true`.

### Mapping campi

`training_load` riceve:

- `duration_min`: Player Participation Time.
- `session_type`: `Training` o `Match`, normalizzato da `Session Type`.
- `session_source`: `playermaker`.
- `external_session_id`: `Session Id`, usato per idempotenza.
- `total_distance_m`: distanza totale.
- `work_rate_m_min`: work rate.
- `hid_m`: high intensity distance > 5.2 m/s, se presente.
- `sprint_distance_m`: sprint distance > 6.3 m/s, se presente.
- `sprint_count`: numero sprint.
- `top_speed_ms`: top speed.
- `intense_accel_count`: Intense Speed Changes.
- `high_accel_efforts`: accelerazioni > 3 m/s2.
- `high_decel_efforts`: decelerazioni < -3 m/s2.

`rpe` e `srpe_load` restano `NULL`.

### Player matching

Il matching avviene per nome normalizzato dentro la singola organizzazione.
Se il player non esiste, viene creato con `age_group`, `position`, DOB quando
disponibile, `external_ref` e `is_minor` derivato da age group o DOB.

Se due player nello stesso tenant hanno lo stesso nome normalizzato, la riga e
scartata e riportata come `ambiguous_player_name`. L'importer non indovina.

### GDPR minori

Il flag `--pseudonymize` sostituisce i nomi con `Player-<hash breve stabile>`.
La pseudonimizzazione e deterministica per organizzazione e nome normalizzato,
quindi run successive fanno match sugli stessi player.

Il report indica quanti minori sono stati importati.

### Report

Ogni run stampa e salva un report JSON in `data/imports/reports/` con:

- righe lette;
- righe totali usate;
- righe sotto-fase scartate;
- sessioni create, aggiornate e invariate;
- player creati e matchati;
- righe scartate con motivo;
- range date coperto;
- breakdown per age group.

### Idempotenza

L'idempotenza usa l'indice univoco parziale su:

`(player_id, date, external_session_id)` dove `external_session_id IS NOT NULL`.

Importare due volte lo stesso export deve produrre zero nuove sessioni e, se i
valori sono identici, zero aggiornamenti.

## Primo training ML

Il primo training ML non deve partire finche non esistono abbastanza infortuni
non-contact etichettati. Il guardrail previsto e `MIN_INJURY_EVENTS=30`.

Dataset target: feature del giorno D -> injury non-contact nei successivi 7
giorni, escludendo giorni in cui il player e gia infortunato.

Metriche accettate: AUC-PR primaria, AUC-ROC, sensitivity a specificity 0.80 e
calibrazione. Accuracy non e una metrica sufficiente per promuovere il modello.
