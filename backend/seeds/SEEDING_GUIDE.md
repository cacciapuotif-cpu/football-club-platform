# Seeding Guide — Football Club Platform

## 🎯 Overview

Il sistema di seeding supporta **due modalità**:
1. **Production Minimal** - Solo dati essenziali per setup iniziale
2. **Development Demo** - Dataset completo DEMO_10x10 per testing

---

## 🏭 Production Seed (Nuovo Deployment)

### Quando Usare
- **Prima installazione** su ambiente production
- Setup **minimo** senza dati demo
- Creazione **tenant iniziale** e admin

### Esecuzione
```bash
# 1. Esegui migrazioni database
poetry run alembic -c backend/alembic.ini upgrade head

# 2. Seed production minimal
SEED_MODE=prod poetry run python backend/seeds/seed_production_minimal.py
```

### Cosa Crea
- ✅ 1 Organization (Football Club Demo)
- ✅ 1 Admin user (admin@example.com / admin123)
- ✅ 1 Team (Prima Squadra)
- ❌ NO demo players
- ❌ NO demo sessions
- ❌ NO fake data

### ⚠️ Azioni Post-Seed
1. **Cambia password admin** immediatamente
2. Configura dati organizzazione (logo, colori, etc)
3. Aggiungi giocatori manualmente o via import CSV

---

## 🧪 Development Seed (DEMO_10x10)

### Quando Usare
- **Ambiente di sviluppo** locale
- **Testing** funzionalità
- **Demo** per stakeholder

### Esecuzione
```bash
# 1. Esegui migrazioni database
poetry run alembic -c backend/alembic.ini upgrade head

# 2. Seed DEMO_10x10 completo
export SEED_PROFILE=DEMO_10x10  # Linux/Mac
# oppure
$env:SEED_PROFILE="DEMO_10x10"  # Windows PowerShell

poetry run python backend/seeds/seed_all.py
```

### Cosa Crea (DEMO_10x10)
- ✅ 2 Organizations (demo-fc, aurora-academy)
- ✅ 10+ giocatori per organization
- ✅ 10+ sessioni per giocatore (90 giorni)
- ✅ Dati wellness completi
- ✅ ML predictions e features
- ✅ Alert e readiness tracking
- ✅ Match stats e training load

### Dataset Disponibili
- `demo` - Dataset base ridotto
- `DEMO_10x10` - Dataset completo (raccomandato)
- Custom - Vedi `seed_all.py`

---

## 📋 Sessioni & Wellness (Enrichment)

### Seed Avanzato Wellness
Genera dati wellness dettagliati per **90 giorni**:

```bash
poetry run python backend/seeds/seed_wellness_sessions.py
```

### Cosa Aggiunge
- 32 atleti per tenant (con info tutore per minori)
- 90 giorni di dati per atleta:
  - **Sessions** (training, match, recovery patterns)
  - **Participation** (RPE, load)
  - **Wellness** (sleep, HRV, fatigue, mood)
  - **Feature store** (ACR, HRV baseline, sleep debt, readiness)
  - **Predictions** con drivers
  - **Alert** (≥12 per tenant)

### Idempotenza
- UUID deterministici (`uuid5`)
- Upsert su chiavi composite
- ✅ **Safe to run multiple times**

---

## 🔧 Validazione

### 1. Great Expectations (Data Quality)
```bash
GE_DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/football_club \
poetry run great_expectations --config-file great_expectations/great_expectations.yml \
  checkpoint run ingest_contract
```

### 2. dbt Tests
```bash
cd dbt
dbt deps
dbt run --profiles-dir .
dbt test --profiles-dir .
```

### 3. Smoke Tests API
```bash
# Test endpoints
curl http://localhost:8000/api/v1/sessions
curl http://localhost:8000/api/v1/wellness/teams/{teamId}/heatmap
curl http://localhost:8000/api/v1/wellness/athletes/{athleteId}/readiness
```

---

## 🗂️ File Seed (Nuova Struttura)

### File Attivi
```
backend/seeds/
├── seed_all.py                      # ✅ Development DEMO_10x10
├── seed_production_minimal.py       # ✅ Production minimal (NUOVO)
├── seed_wellness_sessions.py        # ✅ Enrichment 90 giorni
├── utils.py                         # Utility functions
├── config.py                        # Configuration
├── SEEDING_GUIDE.md                 # Questa guida
└── deprecated/                      # ⚠️ File legacy (NON USARE)
    ├── seed_data.py
    ├── seed_demo_players.py
    ├── seed_giovani.py
    └── ... (12+ file deprecati)
```

### ⚠️ File Deprecati
I file in `backend/seeds/deprecated/` sono **legacy** e verranno rimossi in v2.0.0.
**Non utilizzare** questi file. Tutta la funzionalità è stata consolidata in:
- `seed_all.py` (dev)
- `seed_production_minimal.py` (prod)

---

## 🔐 Troubleshooting

### RLS Errors
**Problema**: `relation "X" violates row-level security policy`
**Soluzione**:
```bash
# Opzione 1: Disable RLS durante seed
export SKIP_AUTH=true
poetry run python backend/seeds/seed_all.py

# Opzione 2: Il seed usa set_rls_context automaticamente
```

### Duplicate Players
**Problema**: Errore unique constraint su `external_id`
**Soluzione**:
```sql
-- Elimina giocatori duplicati
DELETE FROM players WHERE external_id LIKE 'DEMO_%';
```

### Performance Lenta
**Problema**: Seed impiega >60 secondi
**Soluzione**:
- I seed usano batch insert
- Tempo atteso: 20-30 secondi per DEMO_10x10
- Verifica connessione DB e hardware

### Database Non Raggiungibile
**Problema**: `could not connect to server`
**Soluzione**:
```bash
# Verifica database running
docker compose ps db
docker compose logs db

# Riavvia se necessario
docker compose up -d db
```

---

## 📚 Prerequisiti

### Software
- ✅ PostgreSQL 15+ running
- ✅ Poetry environment installato
- ✅ `.env` configurato correttamente

### Verifica Setup
```bash
# Check database
docker compose up -d db
docker compose exec db pg_isready -U app

# Check environment
cat .env | grep DATABASE_URL

# Check poetry
poetry env info
```

---

## 🚀 Quick Start

### Development (Prima Volta)
```bash
# 1. Setup database
docker compose up -d db

# 2. Migrazioni
poetry run alembic -c backend/alembic.ini upgrade head

# 3. Seed DEMO
export SEED_PROFILE=DEMO_10x10
poetry run python backend/seeds/seed_all.py

# 4. Verifica
curl http://localhost:8000/api/v1/players | jq
```

### Production (Prima Volta)
```bash
# 1. Migrazioni
alembic upgrade head

# 2. Seed minimal
SEED_MODE=prod python backend/seeds/seed_production_minimal.py

# 3. Login e configurazione
# Email: admin@example.com
# Password: admin123 (CAMBIARE SUBITO!)
```

---

## 📝 Note Importanti

### Ambiente Variables
```bash
# Development
SEED_PROFILE=DEMO_10x10          # Dataset demo completo
SEED_MODE=dev                     # Modalità dev (default)

# Production
SEED_MODE=prod                    # Modalità production
SKIP_DEMO_DATA=true               # Non caricare dati demo
```

### Sicurezza
- ⚠️ **Mai** usare password demo in production
- ⚠️ **Cambia** admin password dopo seed production
- ⚠️ **Disabilita** seed demo in production

### Multi-Tenancy
- Tutti i seed rispettano RLS (Row Level Security)
- Ogni organization è isolata
- `set_rls_context` applicato automaticamente

---

## 🆘 Support

Per problemi o domande:
1. Consulta `TROUBLESHOOTING.md`
2. Verifica logs: `docker compose logs backend`
3. Crea issue su GitHub

---

**Last Updated**: 2025-12-12
**Version**: 2.0.0 (Refactored)
