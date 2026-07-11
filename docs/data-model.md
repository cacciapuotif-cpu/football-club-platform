# NextGoal Data Model

Ultimo aggiornamento: 2026-07-11

## Principio source-agnostic

Playermaker e una sorgente dati, non il modello dati di NextGoal. Gli adapter
normalizzano gli export verso record canonici prima di scrivere nei domini
permanenti. Domani lo stesso contratto puo ricevere Catapult, GPS vest,
Polar/Garmin, Zepp/Xiaomi, CSV manuali o tracking video proprietario senza
aggiungere campi vendor-specific al feature store.

## Modello a stella

Il flusso target e:

1. Sorgenti esterne: Playermaker, Catapult, vest GPS, wearable consumer, CSV
   manuali, tracking video.
2. Adapter semplici: ogni adapter produce `CanonicalSessionLoad` o un contratto
   canonico equivalente per la propria famiglia di dati.
3. Tabelle canoniche: `training_load` per carico/sRPE/external load di sessione,
   `wellness_data` per wellness, `injury_events` per infortuni osservati e, se
   necessario, future tabelle canoniche specialistiche.
4. Feature store: `player_features_daily`, una riga per player-giorno con feature
   ricalcolabili e non vendor-specific.
5. Decision engines: `rules-v1` oggi, futuri modelli ML versionati domani.

## Identita cross-sorgente

`player_source_keys` collega un player canonico a una chiave stabile della
sorgente: `(org_id, player_id, source, source_key)`. La chiave e unica per
`(org_id, source, source_key)`.

Per Playermaker la chiave iniziale e:

`nome normalizzato + YOB`

Il matching via `player_source_keys` ha priorita. Il matching per nome
normalizzato resta fallback controllato; in caso di ambiguita nello stesso tenant
l'importer scarta la riga e la riporta nel report.

## Dizionario metriche per sorgente

`source_metric_definitions` conserva la semantica delle metriche a soglia. Valori
iniziali Playermaker:

| source | metric | threshold | note |
| --- | --- | --- | --- |
| playermaker | hid | > 5.2 m/s | High intensity distance |
| playermaker | sprint_distance | > 6.3 m/s | Sprint distance |
| playermaker | intense_accel_decel | > 2.6 m/s^2 | Intense acceleration/deceleration actions |

## Regola feature store per metriche a soglia

Le feature basate su soglie, per esempio `acwr_hid`, si calcolano solo entro la
stessa `session_source` per lo stesso giocatore. Se un giocatore cambia sorgente,
la serie chronic per quella metrica riparte dalla nuova sorgente.

Razionale: HID, sprint distance e accelerazioni dipendono dalla definizione della
soglia, dal device e dal processing della sorgente. Mescolare HID Playermaker e
HID Catapult produrrebbe una serie apparentemente continua ma semanticamente
diversa.

`total_distance_m` puo essere usata come fallback cross-source quando serve una
metrica comparabile, dichiarando comunque la copertura dati e la sorgente.

## Feature store Fase 2

`player_features_daily` deve includere almeno:

- carico interno: `srpe_load`, acute/chronic e ACWR da sRPE quando disponibile;
- carico esterno: `total_distance_m`, `hid_m`, acute/chronic e ACWR source-safe;
- wellness: Hooper esteso e completezza dati;
- storico infortuni:
  - `days_since_last_injury` (`NULL` se mai infortunato);
  - `injuries_last_365d`;
  - `noncontact_injuries_last_365d`;
  - `is_returning_from_injury` entro 28 giorni da `date_return`.

Regola `rules-v1`: ritorno da infortunio + ACWR in salita rapida aggiunge un
fattore di rischio dedicato nei `triggered_factors`, con `explanation_it`
esplicita.

## Future feature families

### Psicologiche

Tabella futura: estensione di `wellness_data` o tabella canonica
`psychological_checkins`.

Feature generate: mood trend 7/28 giorni, stress z-score individuale,
wellbeing volatility, compliance questionari, variazioni rispetto alla baseline
personale.

### Video-derived

Tabella futura: `video_player_load_events` o estensione canonica derivata da
`video_analysis`.

Feature generate: minuti giocati da video analysis, eventi ad alta intensita
tagged, ripetizioni sprint video-derived, cambi direzione ad alta intensita,
load tecnico per ruolo.

### Device consumer

Tabella futura: `consumer_wearable_daily`.

Feature generate: HRV baseline deviation, sleep duration/quality trend, resting
heart rate z-score, recovery score source-specific, missingness e affidabilita
del device.
