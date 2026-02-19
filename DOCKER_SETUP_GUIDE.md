# Football Club Platform - Docker Setup Guide

## Struttura Unificata

Il progetto ora utilizza un **singolo `docker-compose.yml`** che consolida tutti i servizi:

### Servizi Core (sempre attivi)
- **PostgreSQL** (porta 5432) - Database unico per tutto il progetto
- **Redis** (porta 6379) - Cache e code unificate
- **MinIO** (porte 9000-9001) - Storage S3-compatible
- **MLflow** (porta 5000) - ML tracking
- **Backend API** (porta 8000) - FastAPI
- **Frontend** (porta 3000) - Next.js
- **Worker** - RQ background jobs
- **Beat** - Celery scheduled tasks

### Stack Osservabilità (opzionale)
I seguenti servizi sono disponibili tramite il profile `observability`:
- **Grafana** (porta 3003) - Dashboard e monitoring
- **Prometheus** (porta 9090) - Metrics storage
- **Tempo** (porta 3200) - Distributed tracing
- **OTEL Collector** (porte 4317-4318) - Telemetry pipeline

## Comandi Principali

### Avvio Base (senza monitoring)
```bash
docker-compose up -d
```

### Avvio con Monitoring
```bash
docker-compose --profile observability up -d
```

### Stop e Rimozione
```bash
docker-compose down
```

### Stop con rimozione volumi (ATTENZIONE: cancella i dati)
```bash
docker-compose down -v
```

### Rebuild servizi
```bash
docker-compose up -d --build
```

### Logs
```bash
# Tutti i servizi
docker-compose logs -f

# Servizio specifico
docker-compose logs -f backend
docker-compose logs -f frontend
```

### Status
```bash
docker-compose ps
```

## Migrazione dai Vecchi Setup

### 1. Backup già effettuato
I backup sono stati salvati in `backups/backup_YYYYMMDD_HHMMSS/`:
- `football_club_platform_db_5432.sql` (database principale)
- `football_club_platform-db_5435.sql` (database infra)

### 2. Fermare i vecchi container
```bash
# Fermare container dal vecchio docker-compose
docker stop football_club_platform-db football_club_platform-redis
docker stop football_club_platform_grafana football_club_platform_prometheus football_club_platform_tempo football_club_platform_otel

# Opzionale: rimuovere i container vecchi
docker rm football_club_platform-db football_club_platform-redis
docker rm football_club_platform_grafana football_club_platform_prometheus football_club_platform_tempo football_club_platform_otel
```

### 3. Avviare la nuova configurazione
```bash
# Avvio base
docker-compose up -d

# O con monitoring
docker-compose --profile observability up -d
```

### 4. Verificare che tutto funzioni
```bash
# Check status
docker-compose ps

# Check logs
docker-compose logs -f backend
docker-compose logs -f frontend

# Test API
curl http://localhost:8000/healthz
```

## Restore Database (se necessario)

Se hai bisogno di ripristinare i dati dal backup:

```bash
# Restore database principale (5432)
docker exec -i football_club_platform_db psql -U app -d football_club_platform < backups/backup_YYYYMMDD_HHMMSS/football_club_platform_db_5432.sql

# O restore completo (tutti i DB)
docker exec -i football_club_platform_db psql -U app < backups/backup_YYYYMMDD_HHMMSS/football_club_platform-db_5435.sql
```

## Vantaggi del Nuovo Setup

1. **Un solo PostgreSQL** - Tutti i database in un'unica istanza
2. **Un solo Redis** - Cache e code unificate
3. **Monitoring opzionale** - Avvia Grafana/Prometheus solo quando serve
4. **Configurazione più pulita** - Un solo file docker-compose.yml
5. **Meno risorse** - Meno container = meno overhead
6. **Più facile da mantenere** - Configurazione centralizzata

## Porte Utilizzate

| Servizio | Porta | URL |
|----------|-------|-----|
| Frontend | 3000 | http://localhost:3000 |
| Backend API | 8000 | http://localhost:8000 |
| PostgreSQL | 5432 | localhost:5432 |
| Redis | 6379 | localhost:6379 |
| MLflow | 5000 | http://localhost:5000 |
| MinIO Console | 9001 | http://localhost:9001 |
| MinIO API | 9000 | http://localhost:9000 |
| Grafana* | 3003 | http://localhost:3003 |
| Prometheus* | 9090 | http://localhost:9090 |
| Tempo* | 3200 | http://localhost:3200 |

\* Solo con profile `observability`

## File Archiviati

I vecchi file di configurazione sono stati salvati con estensione `.backup`:
- `docker-compose.yml.backup`
- `docker-compose.prod.yml.backup`
- `infra/docker-compose.yml.backup`

Puoi eliminarli se tutto funziona correttamente.

## Troubleshooting

### Errore "port already in use"
Se ricevi errori sulle porte già in uso, verifica e ferma i vecchi container:
```bash
docker ps -a | grep football_club_platform
docker stop <container_name>
```

### Database non si avvia
```bash
# Check logs
docker-compose logs db

# Restart
docker-compose restart db
```

### MLflow continua a restartare
MLflow dipende da PostgreSQL e MinIO. Assicurati che entrambi siano healthy:
```bash
docker-compose ps
docker-compose logs mlflow
```

### Worker non processa i job
```bash
# Check worker logs
docker-compose logs worker

# Restart worker
docker-compose restart worker
```

## Prossimi Passi

1. Testare tutte le funzionalità dell'applicazione
2. Verificare che i worker processino i job correttamente
3. Se necessario, avviare lo stack di monitoring con `--profile observability`
4. Eliminare i vecchi container e volumi se tutto funziona
