# NextGoal 2.0 — Architettura tracking autonomo

Data proposta: 2026-08-08

## Decisione raccomandata

Costruire un sistema edge-first a due livelli:

1. **NextGoal Core Pod** dorsale: GNSS 10–25 Hz, IMU 100 Hz, memoria locale,
   BLE/Wi-Fi. È l'MVP e copre carico fisico, posizione e heatmap.
2. **NextGoal Foot Nodes** sinistro/destro: IMU ad alta frequenza, introdotti
   dopo la validazione del Core Pod. Servono per parità tecnica e biomeccanica
   con Playermaker.

La modalità primaria registra sempre sul device e sincronizza a fine sessione.
Il real-time è un canale aggiuntivo: non deve essere necessario per non perdere
dati.

## Architettura end-to-end

```mermaid
flowchart LR
    subgraph Field[Campo]
        FP[Foot Nodes opzionali] -->|BLE| CP[Core Pod]
        HR[HR strap opzionale] -->|BLE RR/HR| CP
        CP -->|flash locale| RAW[Segmenti firmati]
        CP -. telemetria live .-> GW[Edge Gateway]
    end

    RAW -->|Wi-Fi/BLE post-sessione| GW
    GW -->|HTTPS resumable| API[FastAPI Tracking API]
    API --> META[(PostgreSQL metadata)]
    API --> OBJ[(MinIO raw objects)]
    API --> Q[Redis/RQ]
    Q --> PROC[Quality + metric processor]
    PROC --> TRACE[(PostGIS/tracce ridotte)]
    PROC --> METRICS[(Tracking session metrics)]
    METRICS --> CANON[CanonicalSessionLoad]
    CANON --> LOAD[(training_load)]
    LOAD --> UI[Dashboard / readiness / report]
    TRACE --> UI
```

## 1. Hardware

### Core Pod MVP

| Componente | Scelta consigliata | Motivazione |
| --- | --- | --- |
| MCU/radio | ESP32-S3 module | Wi-Fi + BLE 5, SD/MMC, USB, sufficiente DSP locale |
| GNSS | u-blox NEO-M9N o board equivalente | multi-costellazione, PVT fino a 25 Hz, protocolli UBX/RTCM |
| IMU | Bosch BMI270 o ICM-42688-P | IMU moderna, FIFO e consumi migliori del vecchio MPU6050 |
| Storage | 8–16 GB microSD industriale o eMMC | raw locale, journaling per segmenti |
| Alimentazione | LiPo 800–1,200 mAh con fuel gauge e protezioni | target 6 ore, margine per Wi-Fi sync |
| Ricarica | USB-C protetta nell'MVP; dock/pogo pin nel pilot | operatività squadra |
| Involucro | TPU/PC arrotondato, IP54 MVP -> IP67 prod | sicurezza e sudore/pioggia |
| Posizione | tasca tra le scapole in vest aderente | stabilità, antenna verso il cielo, benchmark EPTS |

Il NEO-M9N dichiara fino a 25 Hz e accuratezza PVT tipica nell'ordine dei metri;
il breakout SparkFun corrente costa circa 76,50 USD ed assorbe circa 31 mA. Il
BMI270 è progettato per wearable e dichiara 685 µA a full ODR. ESP32-S3 offre
Wi-Fi 2.4 GHz e BLE 5. Questi sono componenti da prototipo, non ancora un
prodotto certificato.

Non raccomando MPU6050 per un nuovo design: è una scelta utile per breadboard,
ma vecchia, energivora e con disponibilità/qualità meno controllabile. Va bene
solo per una prova software di pochi giorni.

### Foot Nodes per parità Playermaker

Due nodi leggeri (<15 g ciascuno), uno per piede:

- IMU 6 assi a 200–400 Hz con timestamp hardware;
- BLE verso Core Pod;
- memoria locale di fallback;
- pairing fisso left/right e calibrazione per atleta/scarpa;
- modelli versionati per touch, kick/release, piede, cadenza, contatto/volo e
  simmetrie.

Queste metriche richiedono una raccolta dati etichettata e validazione contro
video ad alto frame rate. Non vanno promesse sulla sola base del sensore.

### Cardio e HRV

Per l'MVP usare una fascia toracica esterna BLE/ANT+, non progettare subito un
sensore ECG. Polar H10 è un riferimento acquistabile intorno a 99,90 EUR e offre
BLE, ANT+ e modalità registrazione.

HRV richiede intervalli RR affidabili; il solo BPM non basta. In campo è più
robusto calcolare zone HR e training impulse. HRV va usata soprattutto in
misure a riposo/recupero con un protocollo dedicato.

### Benchmark target professionale

Catapult Vector S7 dichiara 53 g, 6 ore, 10 Hz GNSS (o 18 Hz GPS), dati inerziali
100 Hz e live UWB fino a 100 atleti. È un buon riferimento di prodotto, non una
specifica da copiare senza test.

Target NextGoal pilot:

- peso Core Pod + vest <= 60 g;
- autonomia utile >= 4 ore MVP, >= 6 ore produzione;
- start sessione senza smartphone per atleta;
- 10 Hz GNSS e 100 Hz IMU effettivi con sample completeness >= 98%;
- nessuna perdita dati se il gateway si spegne.

### Range di costo (budgetario, IVA/certificazione escluse)

| Livello | Costo indicativo | Cosa include |
| --- | ---: | --- |
| Breadboard economica | 50–100 EUR/unità | ESP32 + GNSS 10 Hz economico + MPU6050; solo prova software |
| Core Pod dev affidabile | 120–220 EUR/unità | NEO-M9N, IMU moderna, storage, batteria, enclosure/vest prototipo |
| Custom pilot 10–30 unità | 90–180 EUR/unità + 5k–20k NRE | PCB, assembly, enclosure, fixture, piccola serie |
| OEM/white-label | 150–450 EUR/unità + MOQ/licenza | hardware pronto; raw/API e branding da negoziare |
| Pro individuale pubblico | circa 250–330 EUR/unità | riferimento STATSports retail, non piattaforma squadra |
| Sistema pro squadra | 15k–60k EUR primo anno, su preventivo | 25–30 unità, dock/gateway/software/supporto |

I range custom/OEM/pro sono envelope di pianificazione, non quotazioni. Prima
di acquistare white-label va emessa una RFI che renda obbligatori: accesso raw,
schema documentato, export bulk, chiavi device, firmware update, data ownership,
assenza di cloud obbligatorio e SLA di ricambi.

## 2. Raccolta dati

### Edge-first — raccomandata per MVP

Il Core Pod registra segmenti binari append-only, per esempio 30–60 secondi:

- manifest sessione/device/firmware/schema;
- GNSS UBX normalizzato a 10 Hz;
- IMU int16 a 100 Hz;
- HR/RR opzionale;
- sequence number, monotonic timestamp, GNSS UTC quando valido;
- CRC per frame e SHA-256 per segmento;
- footer con conteggi e qualità locale.

A fine sessione il gateway rileva i pod e completa upload resumable. Se manca la
rete Internet, conserva i file localmente e sincronizza col server in seguito.

Stima per 90 minuti con formato binario compresso:

- 8–15 MB per atleta;
- 200–375 MB per 25 atleti;
- JSON raw può moltiplicare il volume di 5–10 volte e non va usato sul device.

### Real-time — fase successiva

| Mezzo | Uso corretto | Limite |
| --- | --- | --- |
| BLE | provisioning, sync vicino, HR/Foot Nodes | gestione 25 link e copertura campo |
| Wi-Fi | raw/live verso outdoor AP e gateway | potenza e congestione, serve rete campo controllata |
| LoRa 868 MHz | batteria, fix, allarmi e KPI 0.2–1 Hz | non adatto a raw IMU/GNSS multi-atleta; vincoli airtime EU |
| UWB | live professionale e possibile LPS indoor | costo, anchor/receiver e complessità |

Per live squadra raccomando Wi-Fi verso due access point outdoor e un gateway
locale, con raw sempre salvato sul pod. LoRa può essere un canale di salute, non
il trasporto primario. UWB diventa sensato solo se il requisito indoor/live
giustifica l'infrastruttura.

## 3. Pipeline software

### API nuove

```text
POST   /api/v1/tracking/devices/provision
GET    /api/v1/tracking/devices
POST   /api/v1/tracking/sessions
POST   /api/v1/tracking/sessions/{id}/assignments
POST   /api/v1/tracking/sessions/{id}/uploads/init
PUT    /api/v1/tracking/uploads/{id}/chunks/{sequence}
POST   /api/v1/tracking/uploads/{id}/complete
GET    /api/v1/tracking/sessions/{id}/quality
GET    /api/v1/tracking/sessions/{id}/metrics
GET    /api/v1/tracking/sessions/{id}/positions
GET    /api/v1/tracking/fleet/health
```

Upload deve essere tenant-scoped, idempotente e autenticato con identità device
separata dagli utenti. Il device non riceve JWT di staff.

### Nuove tabelle PostgreSQL

| Tabella | Scopo |
| --- | --- |
| `tracking_devices` | seriale, public key, hardware revision, firmware, stato |
| `tracking_device_assignments` | device/side -> player per intervallo/sessione |
| `tracking_sessions` | collega tracking a training session/match e campo |
| `tracking_uploads` | manifest, schema version, object key, hash, stato |
| `tracking_chunks` | sequence, intervallo, hash, byte, idempotenza |
| `tracking_quality_reports` | completeness, fix, accuracy, drift, warning |
| `tracking_metric_sets` | metriche aggregate + algorithm/threshold version |
| `tracking_positions` | traccia ridotta in coordinate campo, PostGIS |
| `tracking_processing_runs` | input hash, codice/config, stato, retry/audit |

Raw GNSS/IMU resta in MinIO come CBOR/Protobuf o Parquet compresso. PostgreSQL
contiene metadati, metriche e tracce ridotte. PostGIS è consigliato per pitch
coordinates e query heatmap; TimescaleDB è opzionale solo se il volume lo
richiede.

### Stati pipeline

```text
created -> recording -> uploaded -> validating -> processing
        -> ready
        -> quarantined (quality/identity/hash failure)
        -> failed_retryable / failed_terminal
```

Ogni processing run è riproducibile da `raw_object_hash + schema_version +
algorithm_version + threshold_profile_id`.

## 4. Calcolo metriche

### Preprocessing comune

1. verifica hash, sequence e monotonic clock;
2. allineamento device time con UTC GNSS e stima drift;
3. quality gate su fix, satelliti/accuracy e gap;
4. conversione WGS84 -> coordinate locali ENU del campo;
5. rimozione punti impossibili/outside boundary con flag, non cancellazione raw;
6. smoothing e resampling con parametri versionati;
7. segmentazione warm-up/training/match/pausa definita dallo staff.

### Definizioni

- **Distanza totale**: somma degli spostamenti filtrati; non integrare jitter da
  fermo. Pubblicare anche coverage e uncertainty.
- **Velocità**: preferire Doppler GNSS quando disponibile; posizione-differenza
  come fallback. `top_speed` deve essere sostenuta per una finestra minima, non
  il massimo di un singolo sample.
- **Velocità media**: distanza valida / active time e, separatamente, elapsed
  time.
- **Fasce velocità**: profilo versionato per organizzazione/età oppure percentuali
  della velocità massima individuale. Salvare i metri per zona e la definizione.
- **Sprint**: evento sopra soglia con durata minima e isteresi; fondere eventi
  separati da gap breve.
- **Accelerazioni/decelerazioni**: derivata della velocità filtrata; soglia,
  durata e recovery esplicite. Non derivare da velocità rumorosa senza filtro.
- **NextGoal Player Load**: somma delle variazioni del vettore accelerazione
  gravity-compensated, scalata in unità arbitrarie. Formula, filtro, orientamento
  e sample rate devono avere una versione; non chiamarlo equivalente a un indice
  proprietario di un altro vendor.
- **Heatmap**: dwell time su griglia/KDE in coordinate campo; separare periodi e
  direzione di gioco, escludere panchina e low-quality fixes.
- **HR**: media/max, tempo in zona, TRIMP; HRV solo da RR validi e protocollo
  dedicato.

### Quality score minimo

Ogni metrica deve includere:

- sample completeness;
- durata con fix valido;
- accuracy/satellite distribution;
- gap massimo;
- clock drift;
- percentuale outlier;
- firmware e algorithm version;
- livello `valid`, `warning`, `quarantined` e motivazioni.

## 5. Integrazione con la piattaforma

`tracking_metric_sets` è il record autorevole 2.0. Un projector crea/aggiorna
`training_load` con:

- `session_source = 'nextgoal_tracker'`;
- `external_session_id = tracking_session_id`;
- campi canonici esistenti per distanza/HID/sprint/velocità/acc-decel;
- `metrics_extra` solo come ponte per zone, player load e quality summary finché
  le API/UI non leggono direttamente il modulo tracking.

La serie cronica source-dependent riparte per `nextgoal_tracker`; non si saldano
automaticamente soglie Playermaker e NextGoal. `total_distance_m` può essere
confrontata cross-source con un'etichetta di provenienza e una fase di
calibrazione.

## 6. Sicurezza, privacy e conformità

- secure boot e firmware firmato; OTA con rollback;
- chiave per device in secure element o eFuse, rotazione e revoca;
- TLS gateway-server; cifratura raw at rest; niente PII nel filename/frame;
- tenant scoping e audit log su assegnazione device-player;
- retention differenziata: raw breve, metriche aggregate più lunga;
- consenso/tutore e informative specifiche per minori;
- DPIA prima del pilot esteso: posizione, movimento e HR su soggetti vulnerabili;
- CE/RED, EMC, RoHS e Regolamento batterie prima della vendita/distribuzione;
- test di urto/comfort e percorso FIFA EPTS se il device verrà usato in gare
  ufficiali. Il prototipo non va usato in partita senza autorizzazione.

## 7. Fonti tecniche e benchmark

- [u-blox NEO-M9N data sheet](https://content.u-blox.com/sites/default/files/NEO-M9N-00B_DataSheet_UBX-19014285.pdf)
- [SparkFun NEO-M9N product and pricing](https://www.sparkfun.com/sparkfun-gps-breakout-neo-m9n-chip-antenna-qwiic.html)
- [Espressif ESP32-S3 data sheet](https://documentation.espressif.com/esp32-s3_datasheet_en.pdf)
- [Bosch BMI270 product page](https://www.bosch-sensortec.com/en/products/motion-sensors/imus/bmi270)
- [Polar H10 official product](https://www.polar.com/en/sensors/h10-heart-rate-sensor)
- [Catapult Vector Pro specifications](https://www.catapult.com/solutions/vector-pro)
- [Catapult Vector Core specifications](https://www.catapult.com/solutions/vector-core)
- [STATSports EU shop public pricing](https://eu.shop.statsports.com/collections/apex-athlete-series)
- [FIFA EPTS Quality Programme and August 2025 manual](https://football-technology.fifa.com/innovation/standards/epts)
- [FIFA EPTS performance standard overview](https://inside.fifa.com/en/innovation/news/new-global-standard-for-epts)
- [2024 study on GNSS acceleration processing](https://www.mdpi.com/1424-8220/24/13/4383)
- [EU Radio Equipment Directive](https://single-market-economy.ec.europa.eu/sectors/electrical-and-electronic-engineering-industries-eei/radio-equipment-directive-red_en)
- [EU Batteries Regulation 2023/1542](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A32023R1542)
- [GDPR principles, Regulation 2016/679](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A32016R0679)
- [EDPB DPIA guidance](https://www.edpb.europa.eu/topics/accountability-and-compliance-tools/data-protection-impact-assessment_en)
