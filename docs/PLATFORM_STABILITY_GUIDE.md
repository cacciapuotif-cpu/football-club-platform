# 🛡️ Guida alla Stabilità della Piattaforma

## 📋 Indice
- [Panoramica](#panoramica)
- [Cause Comuni di Instabilità](#cause-comuni-di-instabilità)
- [Prevenzione Automatica](#prevenzione-automatica)
- [Checklist Pre-Deploy](#checklist-pre-deploy)
- [Monitoraggio e Alert](#monitoraggio-e-alert)
- [Risoluzione Problemi](#risoluzione-problemi)

---

## 📖 Panoramica

Questa guida descrive come **mantenere la piattaforma stabile** e prevenire disallineamenti tra codice e database che causano errori runtime.

### ⚠️ Problema Tipico

```
sqlalchemy.exc.ProgrammingError: column players.photo_url does not exist
HINT: Perhaps you meant to reference the column "players.foto_url"
```

**Causa**: Il modello Python usa `photo_url` ma il database ha `foto_url`
**Effetto**: L'API fallisce, i dati non sono accessibili (ma non sono persi!)
**Soluzione**: Allineare modello e database

---

## 🚨 Cause Comuni di Instabilità

### 1. **Disallineamento Schema/Modello**
- ❌ Migrazione applicata al DB ma modello non aggiornato
- ❌ Modello modificato ma migrazione non creata
- ❌ Merge di branch con modifiche conflittuali

### 2. **Migrazioni Incomplete**
- ❌ File di migrazione vuoto (solo `pass`)
- ❌ Migrazioni non testate prima del merge
- ❌ Downgrade non implementato

### 3. **Modifiche Manuali al Database**
- ❌ Colonne aggiunte/rinominate manualmente via SQL
- ❌ ALTER TABLE senza migrazione corrispondente
- ❌ Hotfix direttamente in produzione

### 4. **Dipendenze Non Sincronizzate**
- ❌ requirements.txt non aggiornato
- ❌ Versioni di librerie incompatibili
- ❌ Dipendenze mancanti in Docker

---

## 🛡️ Prevenzione Automatica

### 1. **Schema Validation Script** ✅

**Script**: `backend/scripts/check_schema.py`

```bash
# Esegui localmente
docker-compose exec backend python scripts/check_schema.py

# Output atteso
======================================================================
🔍 SCHEMA VALIDATION CHECK
======================================================================
✅ players.foto_url exists (character varying)
✅ players.first_name exists (character varying)
✅ teams.name exists (character varying)
...
✅ ALL CHECKS PASSED
```

**Quando eseguirlo:**
- ✅ Prima di ogni commit con modifiche ai modelli
- ✅ Dopo aver applicato migrazioni
- ✅ Prima del push su `main` o `develop`
- ✅ Durante code review

### 2. **CI/CD Pipeline** ✅

Il workflow GitHub Actions (`.github/workflows/ci.yml`) include:

```yaml
schema-check:
  name: Database Schema Validation
  runs-on: ubuntu-latest
  needs: [test]
  steps:
    - Run migrations
    - Validate schema matches models  # ← Blocca se fallisce!
```

**Cosa fa:**
- ✅ Applica tutte le migrazioni a un DB pulito
- ✅ Verifica che modelli e schema siano allineati
- ✅ Blocca il merge se rileva disallineamenti
- ✅ Previene deployment di codice rotto

### 3. **Pre-commit Hook** (Opzionale)

Aggiungi al tuo `.git/hooks/pre-commit`:

```bash
#!/bin/bash
echo "🔍 Validating schema before commit..."
docker-compose exec -T backend python scripts/check_schema.py
if [ $? -ne 0 ]; then
    echo "❌ Schema validation failed! Fix issues before committing."
    exit 1
fi
echo "✅ Schema validation passed"
```

---

## ✅ Checklist Pre-Deploy

### Prima di Modificare un Modello

- [ ] Leggi il modello esistente: `backend/app/models/{nome}.py`
- [ ] Verifica lo schema DB attuale:
  ```sql
  \d players  -- in psql
  ```
- [ ] Fai le modifiche al modello
- [ ] Genera migrazione automatica:
  ```bash
  docker-compose exec backend alembic revision --autogenerate -m "descrizione"
  ```
- [ ] Rivedi il file di migrazione generato in `backend/alembic/versions/`
- [ ] Applica la migrazione:
  ```bash
  docker-compose exec backend alembic upgrade head
  ```
- [ ] Esegui validation script:
  ```bash
  docker-compose exec backend python scripts/check_schema.py
  ```
- [ ] Testa l'API manualmente
- [ ] Esegui test automatici:
  ```bash
  docker-compose exec backend pytest
  ```

### Prima del Commit

- [ ] Esegui validation script
- [ ] Verifica che non ci siano file di migrazione vuoti
- [ ] Controlla che `requirements.txt` sia aggiornato
- [ ] Esegui i linter:
  ```bash
  docker-compose exec backend black app tests
  docker-compose exec backend ruff check app tests
  ```

### Prima del Push

- [ ] Pull latest `main`/`develop`
- [ ] Risolvi conflitti nelle migrazioni (se presenti)
- [ ] Riesegui validation script
- [ ] Verifica che i test passino
- [ ] Push e aspetta che CI/CD passi

---

## 📊 Monitoraggio e Alert

### Health Checks

L'applicazione espone endpoint di health:

```bash
# Backend health
curl http://localhost:8000/healthz
curl http://localhost:8000/readyz

# Frontend
curl http://localhost:3000/api/health
```

### Logs da Monitorare

```bash
# Backend logs (real-time)
docker-compose logs -f backend

# Cerca errori SQL
docker-compose logs backend | grep -i "sqlalchemy.exc"

# Cerca errori di colonna
docker-compose logs backend | grep -i "does not exist"
```

### Grafana Dashboards

Accedi a Grafana: `http://localhost:3003`

**Dashboard da configurare:**
- API Error Rate (filtra per SQLAlchemy errors)
- Query Performance (identifica query lente)
- Database Connection Pool

---

## 🔧 Risoluzione Problemi

### Problema: "Column does not exist"

**Sintomo:**
```
sqlalchemy.exc.ProgrammingError: column players.photo_url does not exist
```

**Diagnosi:**
```bash
# 1. Verifica schema DB
docker-compose exec db psql -U postgres -d football_club_platform -c "\d players"

# 2. Controlla il modello
cat backend/app/models/player.py | grep photo_url
```

**Soluzione:**
```bash
# Opzione A: Aggiorna il modello per usare il nome corretto
# Edit: backend/app/models/player.py
# Cambia: photo_url → foto_url

# Opzione B: Crea migrazione per rinominare colonna DB
docker-compose exec backend alembic revision -m "rename foto_url to photo_url"
# Poi edita il file di migrazione:
# op.alter_column('players', 'foto_url', new_column_name='photo_url')

# 3. Riavvia backend
docker-compose restart backend

# 4. Valida
docker-compose exec backend python scripts/check_schema.py
```

### Problema: Migrazioni in Conflitto

**Sintomo:**
```
alembic.util.exc.CommandError: Multiple head revisions are present
```

**Soluzione:**
```bash
# 1. Visualizza le head
docker-compose exec backend alembic heads

# 2. Crea merge migration
docker-compose exec backend alembic merge -m "merge branches" head1 head2

# 3. Applica
docker-compose exec backend alembic upgrade head
```

### Problema: Database Corrotto

**Sintomo:**
- Dati mancanti o inconsistenti
- Violazioni di constraint

**Soluzione:**
```bash
# 1. Backup database
docker-compose exec db pg_dump -U postgres football_club_platform > backup.sql

# 2. Reset completo (⚠️ DISTRUTTIVO)
docker-compose down -v
docker-compose up -d db
docker-compose exec backend alembic upgrade head
docker-compose exec backend python scripts/seed_demo_data.py

# 3. Restore da backup (alternativa)
docker-compose exec -T db psql -U postgres football_club_platform < backup.sql
```

---

## 🎯 Best Practices

### ✅ DO

- ✅ Usa sempre Alembic per modifiche allo schema
- ✅ Genera migrazioni automaticamente: `alembic revision --autogenerate`
- ✅ Rivedi sempre le migrazioni generate prima di applicarle
- ✅ Testa le migrazioni su DB locale prima del push
- ✅ Implementa sia `upgrade()` che `downgrade()`
- ✅ Usa nomi di colonne coerenti (snake_case)
- ✅ Documenta migrazioni complesse
- ✅ Esegui validation script regolarmente

### ❌ DON'T

- ❌ Non modificare il database manualmente
- ❌ Non committare migrazioni vuote (solo `pass`)
- ❌ Non saltare la code review per le migrazioni
- ❌ Non fare hotfix direttamente in produzione
- ❌ Non modificare migrazioni già applicate
- ❌ Non usare `alembic downgrade` in produzione senza backup
- ❌ Non ignorare errori del validation script

---

## 📚 Risorse Aggiuntive

- [Alembic Documentation](https://alembic.sqlalchemy.org/)
- [SQLModel Documentation](https://sqlmodel.tiangolo.com/)
- [FastAPI + SQLAlchemy Best Practices](https://fastapi.tiangolo.com/tutorial/sql-databases/)
- `docs/ARCHITECTURE_GUIDE.md` - Architettura della piattaforma
- `backend/alembic/README` - Guida alle migrazioni

---

## 🆘 Supporto

Se riscontri problemi non documentati qui:

1. Controlla i logs: `docker-compose logs backend`
2. Esegui validation script: `python scripts/check_schema.py`
3. Verifica stato migrazioni: `alembic current`
4. Apri un issue su GitHub con:
   - Output dell'errore completo
   - Output di `alembic current`
   - Output di `check_schema.py`
   - Passi per riprodurre il problema

---

**Ultimo aggiornamento:** 2025-11-20
**Versione:** 1.0
