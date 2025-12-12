# PostgreSQL Failover Testing Guide

## 🎯 Objective

Test PostgreSQL failover mechanism to ensure:
- Standby can be promoted to primary
- Application can reconnect to new primary
- Zero data loss during failover
- Documented recovery procedures

## 📋 Prerequisites

- HA environment running (`docker-compose.ha.yml`)
- Both primary and standby databases healthy
- Backup created before testing

## 🧪 Test Scenarios

### Scenario 1: Planned Failover (Maintenance)

**Purpose**: Simulate planned maintenance window

**Steps**:

1. **Verify replication is working**:
   ```bash
   # Check replication status on primary
   docker-compose exec db psql -U app -d football_club_platform -c \
     "SELECT * FROM pg_stat_replication;"

   # Check standby status
   docker-compose exec db-standby psql -U app -d football_club_platform -c \
     "SELECT pg_is_in_recovery();"
   ```

   Expected: `pg_is_in_recovery()` returns `t` (true)

2. **Create test data**:
   ```bash
   docker-compose exec db psql -U app -d football_club_platform -c \
     "CREATE TABLE failover_test (id serial, created_at timestamp DEFAULT now());"

   docker-compose exec db psql -U app -d football_club_platform -c \
     "INSERT INTO failover_test DEFAULT VALUES RETURNING *;"
   ```

3. **Stop primary gracefully**:
   ```bash
   docker-compose stop db
   ```

4. **Promote standby to primary**:
   ```bash
   docker-compose exec db-standby pg_ctl promote -D /var/lib/postgresql/data/pgdata
   ```

   Expected output: `server promoting`

5. **Verify promotion**:
   ```bash
   # Should return 'f' (false) - no longer in recovery
   docker-compose exec db-standby psql -U app -d football_club_platform -c \
     "SELECT pg_is_in_recovery();"

   # Verify test data is present
   docker-compose exec db-standby psql -U app -d football_club_platform -c \
     "SELECT * FROM failover_test;"
   ```

6. **Test write to new primary**:
   ```bash
   docker-compose exec db-standby psql -U app -d football_club_platform -c \
     "INSERT INTO failover_test DEFAULT VALUES RETURNING *;"
   ```

   Expected: Insert succeeds

7. **Update application config**:
   ```yaml
   # docker-compose.yml
   backend:
     environment:
       DATABASE_URL: postgresql+asyncpg://app:changeme@db-standby:5432/football_club_platform
   ```

8. **Restart backend**:
   ```bash
   docker-compose restart backend
   ```

9. **Verify application works**:
   ```bash
   curl http://localhost:8000/healthz
   curl http://localhost:8000/api/v1/players?limit=5
   ```

### Scenario 2: Unexpected Failure (Crash)

**Purpose**: Simulate primary database crash

**Steps**:

1. **Kill primary database immediately**:
   ```bash
   docker-compose kill -s SIGKILL db
   ```

2. **Verify standby detects failure**:
   ```bash
   docker-compose logs db-standby | grep -i "replication\|connection"
   ```

3. **Promote standby** (same as Scenario 1, step 4-9)

### Scenario 3: Network Partition (Split Brain)

**Purpose**: Test behavior during network issues

**Steps**:

1. **Simulate network partition**:
   ```bash
   # Block network between primary and standby
   docker network disconnect football_club_platform_network db
   ```

2. **Observe standby behavior**:
   ```bash
   docker-compose logs db-standby
   ```

   Expected: Standby detects disconnection

3. **Reconnect network**:
   ```bash
   docker network connect football_club_platform_network db
   ```

4. **Verify replication resumes**:
   ```bash
   docker-compose exec db psql -U app -d football_club_platform -c \
     "SELECT * FROM pg_stat_replication;"
   ```

## 🔄 Recovery After Failover

### Rebuild Old Primary as New Standby

1. **Stop old primary**:
   ```bash
   docker-compose down db
   ```

2. **Clean old primary data**:
   ```bash
   docker volume rm football_club_platform_postgres_primary_data
   ```

3. **Rebuild from new primary**:
   ```bash
   # Update docker-compose.ha.yml
   # Swap db and db-standby configurations
   ```

4. **Start new standby**:
   ```bash
   docker-compose up -d db
   ```

5. **Verify replication**:
   ```bash
   docker-compose exec db-standby psql -U app -d football_club_platform -c \
     "SELECT * FROM pg_stat_replication;"
   ```

## ✅ Checklist

- [ ] Backup created before testing
- [ ] Replication lag < 1s before failover
- [ ] Standby promotion successful
- [ ] Zero data loss verified
- [ ] Application reconnects to new primary
- [ ] Write operations work on new primary
- [ ] HAProxy updated (if used)
- [ ] Old primary rebuilt as standby
- [ ] Replication re-established
- [ ] Documented any issues

## 📊 Metrics to Track

| Metric | Target | How to Measure |
|--------|--------|----------------|
| Failover Time | < 30 seconds | Time from primary down to standby promoted |
| Data Loss | 0 transactions | Compare last transaction before/after |
| Application Downtime | < 2 minutes | Time until API responds |
| Replication Lag | < 100ms | `pg_stat_replication.replay_lag` |

## 🚨 Rollback Plan

If failover fails:

1. **Restore from backup**:
   ```bash
   docker-compose exec db-backup /usr/local/bin/restore_database.sh latest
   ```

2. **Restart original primary**:
   ```bash
   docker-compose up -d db
   ```

3. **Verify data integrity**:
   ```bash
   docker-compose exec db psql -U app -d football_club_platform -c \
     "SELECT COUNT(*) FROM players;"
   ```

## 📝 Documentation Template

After each failover test, document:

```markdown
## Failover Test - [Date]

**Scenario**: [Planned/Unplanned/Network Partition]
**Duration**: [X minutes]
**Data Loss**: [None/X transactions]
**Issues Encountered**: [List any problems]
**Lessons Learned**: [What we learned]
**Action Items**: [Follow-up tasks]
```

## 🔗 References

- [PostgreSQL Replication Documentation](https://www.postgresql.org/docs/current/warm-standby.html)
- [HAProxy Health Checks](http://www.haproxy.org/download/2.9/doc/configuration.txt)
- [PgBouncer Failover](https://www.pgbouncer.org/faq.html)
