# NextGoal 2.0 — Roadmap MVP -> produzione

Data proposta: 2026-08-08

## Strategia

Validare prima la qualità del dato di un Core Pod su un atleta, poi la pipeline,
poi l'operatività di squadra. Il real-time e i Foot Nodes sono percorsi separati:
non devono ritardare l'MVP fisico, ma i Foot Nodes sono necessari per una vera
parità con le metriche tecniche/biomeccaniche Playermaker.

Orizzonte realistico:

- MVP singolo atleta: 8–12 settimane;
- pilot 5–10 atleti: 4–6 mesi dall'avvio;
- squadra 25–30 atleti: 6–9 mesi;
- prodotto distribuibile/certificato: 9–15 mesi;
- parità tecnica Playermaker con Foot Nodes: percorso R&D parallelo di 6–12 mesi.

## Milestone

### M0 — Contratto scientifico e baseline (settimane 1–2, P0)

Deliverable:

- metric dictionary v1 con unità, soglie, filtri e criteri evento;
- protocollo di test campo e gold/reference method;
- contratto binario raw v1 e manifest;
- ADR su storage, clock e device identity;
- inventario dei KPI Playermaker realmente usati da preparatori/coach;
- decisione “must keep / can retire” per le 93 metriche mappate.

Exit criteria:

- ogni KPI MVP ha definizione riproducibile;
- criteri di accettazione firmati dal responsabile performance;
- nessuna pretesa di parità per KPI non misurabili dal Core Pod.

### M1 — Core Pod da banco (settimane 2–5, P0)

Deliverable:

- due dev kit ESP32-S3 + NEO-M9N + BMI270 + microSD + batteria;
- firmware record/start/stop e segmenti con CRC/hash;
- tool Python locale per decodifica e grafici diagnostici;
- test autonomia, temperatura, perdita alimentazione e recovery file;
- primo enclosure sicuro, non da gara.

Exit criteria:

- GNSS >= 10 Hz e IMU >= 100 Hz reali per 120 minuti;
- completeness >= 98%;
- nessun segmento corrotto dopo power-cut test;
- autonomia >= 4 ore;
- timestamp monotoni e drift misurato.

### M2 — Tracking backend verticale (settimane 4–8, P0)

Deliverable:

- migration delle nuove tabelle tracking;
- device provisioning e assignment tenant-safe;
- upload chunked/resumable/idempotente verso MinIO;
- worker RQ con stati, retry e quarantine;
- metric processor v1;
- projector verso `CanonicalSessionLoad`/`training_load`;
- test unitari, integration e tenant isolation.

Exit criteria:

- stesso raw hash + stessa algorithm version produce gli stessi risultati;
- retry/upload duplicato non duplica sessioni o metriche;
- perdita di un chunk produce quarantine, non metriche silenziosamente parziali;
- audit completo device -> player -> session -> raw -> metriche.

### M3 — Validazione singolo atleta in campo (settimane 6–12, P0)

Protocollo minimo:

- cammino/corsa su distanze misurate;
- sprint 10/20/30 m con timing gate o video ad alta velocità;
- cambi direzione e small-sided drill;
- almeno 10 sessioni e condizioni meteo diverse;
- stesso device sullo stesso atleta per la reliability; poi confronto tra device.

Exit criteria iniziali da confermare in M0:

- errore distanza totale <= 3% su percorso misurato;
- errore velocità massima <= 0.5 m/s rispetto al riferimento;
- repeatability CV <= 5% per distanza e top speed;
- sprint/acceleration event agreement >= 90% entro tolleranza temporale;
- heatmap coerente con pitch boundary e direzione di gioco;
- nessun picco pubblicato da un singolo sample spurio.

### M4 — Pilot 5–10 atleti e dashboard (mesi 3–5, P0/P1)

Deliverable:

- 10 Core Pod revision B;
- gateway field laptop/Raspberry Pi con sync offline-first;
- fleet UI: batteria, fix, storage, firmware, assignment;
- session UI: progress upload, quality, mappa, zone, sprint, acc/decel;
- player/team comparisons e export CSV/PDF;
- osservabilità upload/processing e runbook operativo;
- DPIA e consenso/tutore aggiornati.

Exit criteria:

- 20 sessioni pilot, zero sessioni perse;
- >= 95% sessioni ready entro 10 minuti dal dock/sync;
- assignment errato rilevabile e correggibile con audit;
- preparatore completa start/sync/report senza intervento tecnico;
- metriche con quality warning non entrano nei carichi longitudinali senza flag.

### M5 — Squadra completa e parallel run (mesi 5–9, P0)

Deliverable:

- 30 pod, 5 spare, dock multi-device e inventario;
- due gateway/AP campo con copertura verificata;
- procedure consegna/ritiro/lavaggio/ricarica;
- Playermaker e NextGoal raccolti in parallelo;
- report di bias per atleta, ruolo, meteo e tipo sessione;
- calibrazione device-to-device e sostituzione unità.

Exit criteria:

- >= 100 sessioni e almeno 8–12 settimane di parallel run;
- upload success >= 99%, sample completeness mediana >= 98%;
- nessun data loss non recuperabile;
- distanza/top speed/sprint dentro i limiti concordati e senza bias sistematico
  operativo;
- feature readiness/report funzionano con `nextgoal_tracker`;
- staff sign-off e rollback Playermaker documentato.

### M6 — Real-time opzionale (mesi 6–9, P1)

Deliverable:

- Wi-Fi field telemetry con raw locale di fallback;
- live WebSocket dashboard con 1–10 Hz configurabile;
- backpressure, reconnect e store-and-forward;
- alert batteria/fix/overload e KPI live selezionati.

Exit criteria:

- perdita gateway non causa perdita raw;
- latenza p95 <= 2 s per KPI live;
- 30 device concorrenti senza impatto su recording locale;
- degraded mode evidente allo staff.

### M7 — Foot Nodes e parità tecnica (mesi 4–12, P1 strategico)

Deliverable:

- prototipo left/right foot IMU;
- dataset video-etichettato per touch, release e leg side;
- modelli event detection con versioning e confidence;
- cadenza, contact/flight e simmetrie validate;
- confronto sulle metriche Playermaker che il club decide di mantenere.

Exit criteria:

- precision/recall per evento definite per singolo KPI, non un'accuracy globale;
- stabilità cross-player, scarpa e superficie;
- false positive rate accettabile per l'uso coach;
- metriche non validate restano `experimental` e fuori dai report ufficiali.

### M8 — Industrializzazione e produzione (mesi 8–15, P0 per vendita/gara)

Deliverable:

- custom PCB revision C, DFM/DFT, serializzazione e fixture;
- enclosure e vest safety-tested;
- secure boot, signed OTA, key injection e rollback;
- CE/RED/EMC/RoHS, batteria e supply-chain dossier;
- repair/spare/RMA process;
- percorso FIFA EPTS/competition approval se richiesto;
- SLO, backup/restore, disaster recovery e penetration test.

Exit criteria:

- conformità documentata prima di distribuzione;
- autonomia >= 6 ore e ciclo operativo squadra verificato;
- test caduta, urto, sudore/pioggia e temperatura superati;
- firmware downgrade non autorizzato bloccato;
- restore dati e rollback release provati.

## Priorità backlog software

### P0

1. Consolidare le due pipeline Playermaker e rendere il Data Hub compatibile con
   il parser source-agnostic.
2. Contratto raw/schema registry e metric dictionary.
3. Device/session/upload/quality data model.
4. Chunk upload idempotente e raw MinIO.
5. Processor v1 + projector `training_load`.
6. Test scientifici e parallel run.
7. Fleet operations e sicurezza device.

### P1

1. Dashboard heatmap/zone/eventi.
2. Live Wi-Fi e gateway.
3. Foot Nodes e metriche tecniche.
4. HR/zone/TRIMP.
5. PostGIS e ottimizzazione query.

### P2

1. UWB/LPS indoor.
2. modelli predittivi avanzati su raw IMU;
3. benchmark anonimi multi-club;
4. integrazione ottica per ball/player fusion.

## Gate per dismettere Playermaker

Playermaker può essere spento solo quando tutti i gate sono verdi:

| Gate | Prova richiesta |
| --- | --- |
| Scope | lista KPI Playermaker: sostituito, ritirato o ancora necessario |
| Qualità | soglie M3/M5 superate su dataset rappresentativo |
| Affidabilità | 8–12 settimane, >=100 sessioni, nessuna perdita sistemica |
| Operazioni | 30 pod + spare, dock, ricarica, assignment e runbook |
| Software | ingestion idempotente, reprocessing, audit, backup/restore |
| Analytics | dashboard/readiness/report leggono NextGoal senza fallback nascosto |
| Sicurezza/privacy | DPIA, consenso minori, retention e access control approvati |
| Hardware | safety e conformità coerenti con allenamento/gara previsti |
| Staff | firma di preparatore, responsabile tecnico e DPO/responsabile privacy |
| Rollback | export Playermaker e adapter conservati in sola lettura per una stagione |

Non confrontare solo medie di squadra. Il gate deve includere bias per singolo
device, atleta, ruolo, superficie, meteo e intensità.

## Primo sprint consigliato — 10 giorni lavorativi

1. Workshop di 90 minuti con preparatore e analista per classificare i 93 KPI.
2. Creare `docs/tracking/metric-dictionary-v1.yaml`.
3. Definire raw frame v1 e produrre fixture sintetiche.
4. Acquistare componenti per due Core Pod, non uno: uno device under test e uno
   controllo per reliability tra unità.
5. Implementare solo firmware recorder + decoder, senza live.
6. Scrivere ADR per nuovo bounded context `tracking`.
7. Correggere il Data Hub Playermaker affinché usi l'header dinamico e il
   contratto canonico; questo riduce rischio prima dell'ingresso NextGoal.

## Team minimo

- 1 embedded engineer;
- 1 backend/data engineer Python;
- 1 frontend React part-time nelle prime milestone;
- 1 sports scientist/performance coach come product owner delle metriche;
- supporto industrial design/compliance da M4;
- DPO/privacy e responsabile minori ai gate M4–M8.

Con una sola persona full-stack l'MVP è possibile, ma hardware validation,
firmware e backend in parallelo allungano realisticamente il calendario.
