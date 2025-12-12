# 🛡️ Production Hardening Guide

**Football Club Platform - Enterprise-Grade Configuration**

This guide covers all production hardening features implemented for stability, reliability, and high availability.

---

## 📋 Table of Contents

1. [Automated Backups](#1-automated-backups)
2. [Monitoring & Alerting](#2-monitoring--alerting)
3. [Pre-commit Hooks](#3-pre-commit-hooks)
4. [Load Testing](#4-load-testing)
5. [High Availability](#5-high-availability)
6. [Security Checklist](#6-security-checklist)
7. [Deployment Checklist](#7-deployment-checklist)

---

## 1️⃣ Automated Backups

### Overview

Automated daily backups with:
- ✅ 30-day retention policy
- ✅ Compression (gzip)
- ✅ Metadata tracking
- ✅ Optional S3/MinIO upload
- ✅ Health monitoring

### Configuration

**File**: `docker-compose.prod.yml` (db-backup service)

```yaml
db-backup:
  environment:
    RETENTION_DAYS: 30
    S3_BUCKET: football-backups  # Optional
```

### Usage

#### Manual Backup

```bash
# Create backup now
docker-compose exec db-backup /usr/local/bin/backup_database.sh

# List backups
docker-compose exec db-backup ls -lh /backups/

# View backup metadata
docker-compose exec db-backup cat /backups/backup_*.json
```

#### Restore from Backup

```bash
# Restore from latest
docker-compose exec db-backup /usr/local/bin/restore_database.sh latest

# Restore from specific file
docker-compose exec db-backup /usr/local/bin/restore_database.sh /backups/backup_20251120_030000.sql.gz
```

#### Access Backups

Backups are stored in Docker volume `backup_data`:

```bash
# Copy backup to host
docker cp football_club_platform_backup:/backups/latest.sql.gz ./backup.sql.gz

# Upload to S3 manually
aws s3 cp ./backup.sql.gz s3://my-backup-bucket/
```

### Monitoring

- **Health Check**: Verifies backup ran in last 24h
- **Grafana Alert**: Fires if backup hasn't run successfully

### Schedule

- **Frequency**: Daily at 3:00 AM (via cron)
- **Retention**: 30 days
- **Location**: `/backups` in container, volume `backup_data`

---

## 2️⃣ Monitoring & Alerting

### Grafana Dashboards

#### Database Health Dashboard

**File**: `infra/grafana-dashboards/database-health.json`

**Panels**:
1. **SQL Error Rate**: Errors per second
2. **Database Connections**: Pool usage
3. **SQL Error Types**: Breakdown by error
4. **Query Performance**: p95/p99 latency
5. **Schema Validation**: Failures count
6. **Backup Status**: Time since last backup

**Access**: http://localhost:3003/dashboards

### Alert Rules

**File**: `infra/grafana-alerts/alert-rules.yaml`

| Alert | Condition | Severity | For |
|-------|-----------|----------|-----|
| High SQL Error Rate | > 5 errors/sec | Critical | 5m |
| Slow Queries | p95 > 1s | Warning | 5m |
| Connection Pool Exhausted | > 90% full | Warning | 2m |
| Backup Failed | > 24h since last | Critical | 1h |
| Schema Validation Failed | Any failure | Critical | 1m |
| High API Error Rate | > 10 5xx/sec | Critical | 5m |

### Alert Notifications

Configure in Grafana:
1. Go to **Alerting** → **Contact points**
2. Add channels:
   - Slack webhook
   - Email (SMTP)
   - PagerDuty
   - Discord/Teams

### Metrics Exposed

```
# SQLAlchemy
sqlalchemy_pool_size
sqlalchemy_pool_checked_out
sqlalchemy_query_duration_seconds

# Application
api_errors_total{error_type="sqlalchemy"}
schema_validation_failures_total
backup_last_success_timestamp

# HTTP
http_requests_total
http_request_duration_seconds
```

---

## 3️⃣ Pre-commit Hooks

### Installation

```bash
# Install pre-commit
pip install pre-commit

# Run installation script
bash backend/scripts/install_hooks.sh

# Or manually
pre-commit install
pre-commit install --hook-type commit-msg
```

### Configured Hooks

#### Automatic Formatting
- **Black**: Python code formatting
- **isort**: Import sorting
- **Prettier**: Frontend formatting

#### Linting
- **Ruff**: Python linter
- **ESLint**: JavaScript/TypeScript linter
- **mypy**: Type checking

#### Security
- **detect-secrets**: Prevents committing secrets
- **bandit**: Security vulnerability scanner

#### Database Validation
- **schema-validation**: Checks models match DB
- **migration-check**: Validates Alembic migrations

#### Commit Message
- **Conventional Commits**: Enforces format

### Commit Message Format

```
<type>([scope]): <description>

[optional body]

[optional footer]
```

**Types**: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `revert`

**Examples**:
```
feat: add user authentication
fix(api): resolve database connection issue
docs: update installation guide
refactor(models): optimize player queries
```

### Bypass Hooks (Use Sparingly!)

```bash
# Skip all hooks
git commit --no-verify -m "emergency hotfix"

# Skip specific hook
SKIP=schema-validation git commit -m "update docs"
```

### Run Manually

```bash
# Run on all files
pre-commit run --all-files

# Run specific hook
pre-commit run black --all-files

# Auto-update hooks
pre-commit autoupdate
```

---

## 4️⃣ Load Testing

### Test Suite

Located in `tests/k6/`:

| Test | Purpose | Duration | Users | When |
|------|---------|----------|-------|------|
| **smoke.js** | Quick sanity check | 30s | 5-10 | After every deploy |
| **load.js** | Normal & peak load | 30m | 10→200 | Weekly |
| **stress.js** | Find breaking point | 30m | 50→800 | Monthly |
| **spike.js** | Sudden traffic spike | 5m | 10→500 | Before events |
| **soak.js** | Memory leaks | 4h+ | 50 | Quarterly |

### Installation

```bash
# macOS
brew install k6

# Linux
sudo apt-get install k6

# Windows
choco install k6
```

### Usage

```bash
# Smoke test (quick)
k6 run tests/k6/smoke.js

# Load test
k6 run tests/k6/load.js

# With custom config
k6 run --vus 100 --duration 10m tests/k6/load.js

# Output to file
k6 run --out json=results.json tests/k6/load.js

# Send to InfluxDB (for Grafana)
k6 run --out influxdb=http://localhost:8086/k6 tests/k6/load.js
```

### CI/CD Integration

Already configured in `.github/workflows/ci.yml`:

```yaml
- name: Run k6 smoke test
  run: k6 run tests/k6/smoke.js --vus 5 --duration 20s
```

### Performance Targets

| Metric | Target | Acceptable | Unacceptable |
|--------|--------|------------|--------------|
| p95 Response Time | < 1s | < 2s | > 3s |
| p99 Response Time | < 2s | < 3s | > 5s |
| Error Rate | < 0.1% | < 1% | > 5% |
| Throughput | > 100 req/s | > 50 req/s | < 20 req/s |

### Interpreting Results

```
✓ http_req_duration..............: avg=234ms  p(95)=456ms  p(99)=789ms
✓ http_req_failed................: 0.23%
✗ http_reqs......................: 45.3/s (threshold: 50/s)
```

- ✓ = Pass
- ✗ = Fail (investigate!)

---

## 5️⃣ High Availability

### Architecture

```
                    ┌─────────────────┐
                    │    HAProxy DB   │
                    │   Load Balancer │
                    └────────┬────────┘
                             │
                ┌────────────┴────────────┐
                │                         │
        ┌───────▼───────┐        ┌───────▼───────┐
        │   PgBouncer   │        │   PgBouncer   │
        │ Conn. Pooler  │        │ Conn. Pooler  │
        └───────┬───────┘        └───────┬───────┘
                │                         │
        ┌───────▼───────┐        ┌───────▼───────┐
        │  PostgreSQL   │────────│  PostgreSQL   │
        │   Primary     │ Repl.  │   Standby     │
        │  (Read/Write) │───────▶│  (Read Only)  │
        └───────────────┘        └───────────────┘
```

### Components

1. **PostgreSQL Primary**: Read/write operations
2. **PostgreSQL Standby**: Read replica (streaming replication)
3. **PgBouncer**: Connection pooling (1000 → 50 connections)
4. **HAProxy**: Load balancing & health checks

### Usage

#### Start HA Setup

```bash
# Start with HA
docker-compose -f docker-compose.prod.yml -f docker-compose.ha.yml up -d

# Check replication status
docker-compose exec db psql -U app -d football_club_platform -c "SELECT * FROM pg_stat_replication;"

# Check standby status
docker-compose exec db-standby psql -U app -d football_club_platform -c "SELECT pg_is_in_recovery();"
```

#### Connection Endpoints

- **Port 5432**: Direct to primary (Write)
- **Port 5433**: HAProxy → Primary + Standby (Read, Round-robin)
- **Port 6432**: PgBouncer → Primary (Pooled)
- **Port 8404**: HAProxy stats page

#### Application Configuration

```python
# Use PgBouncer for connection pooling
DATABASE_URL = "postgresql+asyncpg://app:pass@pgbouncer:5432/football_club_platform"

# Or use HAProxy for read/write split
WRITE_DB_URL = "postgresql+asyncpg://app:pass@haproxy-db:5432/football_club_platform"
READ_DB_URL = "postgresql+asyncpg://app:pass@haproxy-db:5433/football_club_platform"
```

### Failover

#### Automatic Failover (Manual Promotion)

If primary fails:

1. **Promote standby to primary**:
   ```bash
   docker-compose exec db-standby pg_ctl promote
   ```

2. **Update HAProxy config** to point writes to new primary

3. **Fix old primary** and set it up as new standby

#### Monitoring Replication

```bash
# Replication lag
docker-compose exec db psql -U app -d football_club_platform -c \
  "SELECT EXTRACT(EPOCH FROM (now() - pg_last_xact_replay_timestamp())) AS lag_seconds;"

# Replication slot status
docker-compose exec db psql -U app -d football_club_platform -c \
  "SELECT * FROM pg_replication_slots;"
```

### PgBouncer Configuration

**Settings** (in `docker-compose.ha.yml`):
- `POOL_MODE`: transaction
- `MAX_CLIENT_CONN`: 1000
- `DEFAULT_POOL_SIZE`: 25
- `MAX_DB_CONNECTIONS`: 50

**Benefits**:
- Reduces DB connections from 1000 → 50
- Improves performance under high load
- Faster connection establishment

---

## 6️⃣ Security Checklist

### Before Production

- [ ] Change default passwords
  ```bash
  # .env
  POSTGRES_PASSWORD=<strong-password>
  GRAFANA_PASSWORD=<strong-password>
  JWT_SECRET=<random-64-char-string>
  ```

- [ ] Enable HTTPS
  - [ ] SSL certificates in `infra/nginx/ssl/`
  - [ ] Update nginx config for SSL

- [ ] Disable debug mode
  ```bash
  DEBUG=false
  APP_ENV=production
  ```

- [ ] Enable authentication
  ```bash
  SKIP_AUTH=false
  ```

- [ ] Configure CORS properly
  ```python
  # backend/app/main.py
  allow_origins=["https://yourdomain.com"]
  ```

- [ ] Set up firewall rules
  - Only expose ports 80, 443
  - Restrict DB access to backend only

- [ ] Enable rate limiting
  ```python
  # Already configured in backend/app/main.py
  RATE_LIMIT=100/minute
  ```

- [ ] Run security scan
  ```bash
  # Bandit
  bandit -r backend/app/

  # Trivy
  trivy image football-club-platform-backend:latest
  ```

- [ ] Review secrets
  ```bash
  # Check for committed secrets
  pre-commit run detect-secrets --all-files
  ```

---

## 7️⃣ Deployment Checklist

### Pre-Deployment

- [ ] Run schema validation
  ```bash
  docker-compose exec backend python scripts/check_schema.py
  ```

- [ ] Run all tests
  ```bash
  docker-compose exec backend pytest
  ```

- [ ] Run k6 smoke test
  ```bash
  k6 run tests/k6/smoke.js
  ```

- [ ] Check migrations
  ```bash
  docker-compose exec backend alembic current
  docker-compose exec backend alembic check
  ```

- [ ] Review recent commits
  ```bash
  git log --oneline -10
  ```

- [ ] Tag release
  ```bash
  git tag -a v1.0.0 -m "Release v1.0.0"
  git push origin v1.0.0
  ```

### Deployment

- [ ] Create backup
  ```bash
  docker-compose exec db-backup /usr/local/bin/backup_database.sh
  ```

- [ ] Pull latest code
  ```bash
  git pull origin main
  ```

- [ ] Run migrations
  ```bash
  docker-compose exec backend alembic upgrade head
  ```

- [ ] Rebuild images
  ```bash
  docker-compose build --no-cache
  ```

- [ ] Rolling restart (zero downtime)
  ```bash
  # Scale up
  docker-compose up -d --scale backend=2

  # Wait for health check
  sleep 30

  # Remove old container
  docker-compose up -d --scale backend=1
  ```

- [ ] Verify health
  ```bash
  curl http://localhost:8000/healthz
  curl http://localhost:8000/readyz
  ```

- [ ] Check logs
  ```bash
  docker-compose logs -f backend --tail=100
  ```

### Post-Deployment

- [ ] Run smoke test
  ```bash
  k6 run tests/k6/smoke.js
  ```

- [ ] Monitor metrics in Grafana
  - Response times
  - Error rates
  - Database performance

- [ ] Check alerts
  - No new alerts fired?

- [ ] Verify features
  - Spot-check key functionality
  - Test critical user flows

- [ ] Document deployment
  ```bash
  echo "$(date): Deployed v1.0.0" >> CHANGELOG.md
  ```

### Rollback Plan

If deployment fails:

```bash
# 1. Stop new version
docker-compose down

# 2. Restore from backup
docker-compose exec db-backup /usr/local/bin/restore_database.sh latest

# 3. Checkout previous version
git checkout <previous-tag>

# 4. Start old version
docker-compose up -d

# 5. Verify
curl http://localhost:8000/healthz
```

---

## 📊 Monitoring URLs

| Service | URL | Credentials |
|---------|-----|-------------|
| Grafana | http://localhost:3003 | admin / ${GRAFANA_PASSWORD} |
| Prometheus | http://localhost:9090 | - |
| HAProxy Stats | http://localhost:8404 | admin / admin |
| Backend API | http://localhost:8000 | - |
| Frontend | http://localhost:3000 | - |

---

## 🆘 Troubleshooting

### Backup Not Running

```bash
# Check backup container logs
docker-compose logs db-backup

# Check cron
docker-compose exec db-backup crontab -l

# Run manually
docker-compose exec db-backup /usr/local/bin/backup_database.sh
```

### Replication Lag

```bash
# Check replication status
docker-compose exec db psql -U app -d football_club_platform -c \
  "SELECT * FROM pg_stat_replication;"

# Check standby lag
docker-compose exec db-standby psql -U app -d football_club_platform -c \
  "SELECT pg_last_wal_receive_lsn(), pg_last_wal_replay_lsn();"
```

### High Load

```bash
# Check connections
docker-compose exec db psql -U app -d football_club_platform -c \
  "SELECT count(*) FROM pg_stat_activity;"

# Check slow queries
docker-compose exec db psql -U app -d football_club_platform -c \
  "SELECT query, calls, mean_exec_time FROM pg_stat_statements ORDER BY mean_exec_time DESC LIMIT 10;"
```

---

## 📚 Additional Resources

- [Platform Stability Guide](./PLATFORM_STABILITY_GUIDE.md)
- [Architecture Guide](./ARCHITECTURE_GUIDE.md)
- [k6 Load Testing](../tests/k6/README.md)

---

**Last Updated**: 2025-11-20
**Version**: 2.0
**Maintained by**: Platform Team
