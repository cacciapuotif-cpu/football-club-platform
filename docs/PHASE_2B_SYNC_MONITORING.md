# PHASE 2B — Sync Monitoring & Optimization

## Overview

Phase 2B extends the sync layer (System A ↔ System B) with comprehensive monitoring, background processing, bulk migration capabilities, and performance optimizations.

## Components Delivered

### 1. Sync Monitoring Service

**File**: `backend/app/services/sync_monitor.py`

Provides comprehensive tracking of sync operations:

- **SyncOperation Model**: Tracks individual sync operations with:
  - Operation type (player, wellness, session, bulk)
  - Status (success, failure, in_progress)
  - Duration in milliseconds
  - Error messages for failures
  - Source and target IDs
  - Tenant isolation

- **Core Functions**:
  - `record_sync_success()`: Log successful operations
  - `record_sync_failure()`: Log failures with error details
  - `calculate_sync_rates()`: Compute success/failure percentages
  - `get_daily_stats()`: Aggregate statistics by day
  - `get_recent_operations()`: Query recent sync history
  - `export_metrics()`: Prometheus-style metrics export
  - `get_failure_summary()`: Failure analysis for alerting

### 2. Background Worker

**File**: `backend/app/workers/sync_worker.py`

Asynchronous job processing for sync operations:

- **Features**:
  - Async queue-based processing
  - Exponential backoff retry logic (configurable)
  - Error handling and logging
  - Support for all sync operation types
  - Batch processing capabilities

- **Usage**:
  ```python
  from app.workers.sync_worker import get_sync_worker

  worker = get_sync_worker()
  await worker.enqueue_player_sync(player_id, tenant_id)
  await worker.enqueue_wellness_sync(wellness_id, tenant_id)
  await worker.enqueue_session_sync(session_id, tenant_id)
  ```

### 3. Bulk Migration Script

**File**: `backend/scripts/bulk_sync_migration.py`

One-time or batch migration tool:

- **Features**:
  - Migrates all existing data from System A to System B
  - Idempotent design (safe to re-run)
  - Batch processing for memory efficiency
  - Progress logging
  - Dry-run mode for testing
  - Detailed statistics reporting

- **Usage**:
  ```bash
  # Dry run (test without changes)
  python backend/scripts/bulk_sync_migration.py \
    --tenant-id <UUID> \
    --dry-run

  # Full migration
  python backend/scripts/bulk_sync_migration.py \
    --tenant-id <UUID> \
    --batch-size 100
  ```

### 4. Monitoring API Endpoints

**File**: `backend/app/routers/sync.py`

RESTful API for sync monitoring:

- **Endpoints**:
  - `GET /api/v1/sync/metrics` - Comprehensive metrics
  - `GET /api/v1/sync/rates` - Success/failure rates
  - `GET /api/v1/sync/daily-stats` - Daily aggregates
  - `GET /api/v1/sync/recent-operations` - Recent sync history
  - `GET /api/v1/sync/failures` - Failure summary for alerting
  - `GET /api/v1/sync/health` - Overall health status

### 5. Monitoring Dashboard

**File**: `frontend/app/sync-monitoring/page.tsx`

Real-time monitoring interface:

- **Features**:
  - Success/failure rate cards
  - Daily operations timeline chart
  - Operations breakdown by type
  - Recent operations table (last 100)
  - Auto-refresh every 5 seconds
  - Error display with details

- **Access**: Navigate to `/sync-monitoring` in the frontend

### 6. Demo Data Seeding

**File**: `backend/scripts/seed_sync_operations.py`

Generate realistic sync operation data for testing:

- **Usage**:
  ```bash
  python backend/scripts/seed_sync_operations.py \
    --tenant-id <UUID> \
    --days 7 \
    --operations-per-day 50 \
    --success-rate 0.95
  ```

## Database Schema

### sync_operations Table

```sql
CREATE TABLE sync_operations (
    id UUID PRIMARY KEY,
    tenant_id UUID,
    operation_type VARCHAR(100) NOT NULL,
    status VARCHAR(50) NOT NULL,
    source_id UUID,
    target_id UUID,
    duration_ms FLOAT,
    error_message TEXT,
    metadata TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
```

### Indexes for Performance

```sql
-- Individual indexes
CREATE INDEX ix_sync_operations_tenant_id ON sync_operations(tenant_id);
CREATE INDEX ix_sync_operations_operation_type ON sync_operations(operation_type);
CREATE INDEX ix_sync_operations_status ON sync_operations(status);
CREATE INDEX ix_sync_operations_created_at ON sync_operations(created_at);

-- Composite indexes for common query patterns
CREATE INDEX ix_sync_operations_tenant_created ON sync_operations(tenant_id, created_at);
CREATE INDEX ix_sync_operations_tenant_type ON sync_operations(tenant_id, operation_type);
CREATE INDEX ix_sync_operations_tenant_status ON sync_operations(tenant_id, status);
```

## Performance Optimizations

### 1. Query Optimization

- Composite indexes on frequently queried columns
- Efficient date range filtering
- Proper use of LIMIT for pagination
- Tenant-based partitioning ready

### 2. Batch Processing

- Configurable batch sizes in bulk migration
- Memory-efficient streaming for large datasets
- Progress tracking and incremental commits

### 3. Async Processing

- Non-blocking queue-based worker
- Concurrent job processing
- Retry logic with exponential backoff

### 4. Idempotency

- Safe re-execution of sync operations
- Duplicate detection and handling
- Consistent state across retries

## Testing

### Test Coverage

- **test_sync_monitor.py**: 14 tests covering all SyncMonitor functions
- **test_sync_worker.py**: 12 tests for worker operations and retry logic
- **test_bulk_sync_migration.py**: 10 tests for migration scenarios

### Running Tests

```bash
# Run all sync tests
pytest backend/tests/test_sync_monitor.py -v
pytest backend/tests/test_sync_worker.py -v
pytest backend/tests/test_bulk_sync_migration.py -v

# Run with coverage
pytest backend/tests/test_sync*.py --cov=app.services.sync_monitor --cov=app.workers.sync_worker
```

## Migration Steps

### 1. Apply Database Migration

```bash
cd backend
alembic upgrade head
```

### 2. Run Bulk Migration (if needed)

```bash
# Get your tenant_id (organization UUID)
TENANT_ID="your-tenant-uuid"

# Dry run first
python backend/scripts/bulk_sync_migration.py \
  --tenant-id $TENANT_ID \
  --dry-run

# Run actual migration
python backend/scripts/bulk_sync_migration.py \
  --tenant-id $TENANT_ID \
  --batch-size 100
```

### 3. Seed Demo Data for Dashboard

```bash
python backend/scripts/seed_sync_operations.py \
  --tenant-id $TENANT_ID \
  --days 7 \
  --operations-per-day 50 \
  --success-rate 0.95
```

### 4. Verify Dashboard

Navigate to: http://localhost:3000/sync-monitoring

## Monitoring and Alerting

### Health Metrics

The `/api/v1/sync/health` endpoint provides:

- **healthy**: Success rate ≥ 95%, failures < 10 in 24h
- **degraded**: Success rate ≥ 85%
- **unhealthy**: Success rate < 85% or many failures

### Integration with Prometheus

Use `/api/v1/sync/metrics` to export metrics:

```python
# Example metrics structure
{
  "overall_rates": {
    "success_rate": 0.98,
    "failure_rate": 0.02,
    "total_operations": 1000
  },
  "operation_counts": {
    "player_to_athlete_success": 450,
    "wellness_to_readings_success": 400,
    "session_to_session_failure": 10
  },
  "avg_durations_ms": {
    "player_to_athlete": 125.5,
    "wellness_to_readings": 85.3
  }
}
```

### Alerting Rules

Recommended alerts:

1. **High Failure Rate**: failure_rate > 0.1 for 5 minutes
2. **Slow Operations**: avg_duration_ms > 1000 for any operation type
3. **No Operations**: total_operations = 0 for 1 hour (may indicate sync stopped)

## Best Practices

### 1. Use Background Workers for Real-time Sync

```python
# In your endpoint
from app.workers.sync_worker import enqueue_player_sync

@router.post("/players/")
async def create_player(...):
    # Create player
    player = Player(...)
    db.add(player)
    await db.commit()

    # Queue sync (non-blocking)
    await enqueue_player_sync(player.id, tenant_id)

    return player
```

### 2. Monitor Regularly

- Check `/sync-monitoring` dashboard daily
- Set up alerts for high failure rates
- Review error messages in failure summary

### 3. Run Bulk Migration During Off-Peak Hours

```bash
# Schedule for 2 AM
0 2 * * * /path/to/bulk_sync_migration.py --tenant-id <UUID>
```

### 4. Maintain Idempotency

All sync operations are idempotent by design. Safe to retry or re-run.

## Troubleshooting

### High Failure Rate

1. Check recent failures: `GET /api/v1/sync/failures`
2. Review error messages
3. Verify System A and System B connectivity
4. Check for missing foreign keys or data integrity issues

### Slow Performance

1. Review `avg_durations_ms` metrics
2. Check database query performance
3. Ensure indexes are created: `\d+ sync_operations` in psql
4. Consider increasing batch sizes for bulk operations

### Dashboard Not Loading

1. Verify backend API is running: `curl http://localhost:8000/api/v1/sync/metrics`
2. Check CORS settings in backend
3. Verify authentication token in browser localStorage
4. Check browser console for errors

## Future Enhancements

- **Automatic Retries**: Scheduler to retry failed operations
- **Webhooks**: Notify external systems on sync events
- **Advanced Filtering**: Dashboard filters by date range, operation type
- **Sync Conflicts Resolution**: UI for manual conflict resolution
- **Performance Analytics**: Detailed performance breakdown by entity type

## Summary

Phase 2B delivers:

✅ Complete monitoring infrastructure
✅ Background job processing
✅ Bulk migration capabilities
✅ Real-time dashboard
✅ Performance optimizations
✅ Comprehensive test coverage
✅ Production-ready deployment
