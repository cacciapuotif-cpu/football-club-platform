"""
Tests for Sync Monitor Service.
"""

import pytest
from datetime import datetime, timedelta
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.sync_monitor import (
    SyncMonitor,
    SyncOperation,
    SyncOperationType,
    SyncOperationStatus,
)


@pytest.mark.asyncio
async def test_record_sync_success(db_session: AsyncSession):
    """Test recording a successful sync operation."""
    tenant_id = uuid4()
    source_id = uuid4()
    target_id = uuid4()

    operation = await SyncMonitor.record_sync_success(
        db=db_session,
        operation_type=SyncOperationType.PLAYER_TO_ATHLETE,
        tenant_id=tenant_id,
        source_id=source_id,
        target_id=target_id,
        duration_ms=150.5,
        metadata={"test": "data"},
    )

    assert operation.id is not None
    assert operation.tenant_id == tenant_id
    assert operation.operation_type == SyncOperationType.PLAYER_TO_ATHLETE
    assert operation.status == SyncOperationStatus.SUCCESS
    assert operation.source_id == source_id
    assert operation.target_id == target_id
    assert operation.duration_ms == 150.5
    assert operation.error_message is None


@pytest.mark.asyncio
async def test_record_sync_failure(db_session: AsyncSession):
    """Test recording a failed sync operation."""
    tenant_id = uuid4()
    source_id = uuid4()
    error_message = "Connection timeout"

    operation = await SyncMonitor.record_sync_failure(
        db=db_session,
        operation_type=SyncOperationType.WELLNESS_TO_READINGS,
        tenant_id=tenant_id,
        source_id=source_id,
        error_message=error_message,
        duration_ms=2000.0,
    )

    assert operation.id is not None
    assert operation.tenant_id == tenant_id
    assert operation.operation_type == SyncOperationType.WELLNESS_TO_READINGS
    assert operation.status == SyncOperationStatus.FAILURE
    assert operation.source_id == source_id
    assert operation.target_id is None
    assert operation.duration_ms == 2000.0
    assert operation.error_message == error_message


@pytest.mark.asyncio
async def test_calculate_sync_rates_empty(db_session: AsyncSession):
    """Test calculating rates with no operations."""
    tenant_id = uuid4()

    rates = await SyncMonitor.calculate_sync_rates(db=db_session, tenant_id=tenant_id)

    assert rates["success_rate"] == 0.0
    assert rates["failure_rate"] == 0.0
    assert rates["total_operations"] == 0


@pytest.mark.asyncio
async def test_calculate_sync_rates_with_data(db_session: AsyncSession):
    """Test calculating rates with mixed success/failure operations."""
    tenant_id = uuid4()

    # Create 8 successful operations
    for _ in range(8):
        await SyncMonitor.record_sync_success(
            db=db_session,
            operation_type=SyncOperationType.PLAYER_TO_ATHLETE,
            tenant_id=tenant_id,
        )

    # Create 2 failed operations
    for _ in range(2):
        await SyncMonitor.record_sync_failure(
            db=db_session,
            operation_type=SyncOperationType.WELLNESS_TO_READINGS,
            tenant_id=tenant_id,
            error_message="Test error",
        )

    await db_session.commit()

    rates = await SyncMonitor.calculate_sync_rates(db=db_session, tenant_id=tenant_id)

    assert rates["success_rate"] == 0.8
    assert rates["failure_rate"] == 0.2
    assert rates["total_operations"] == 10
    assert rates["success_count"] == 8
    assert rates["failure_count"] == 2


@pytest.mark.asyncio
async def test_calculate_sync_rates_with_date_filter(db_session: AsyncSession):
    """Test calculating rates with date filtering."""
    tenant_id = uuid4()

    # Create operations with different timestamps
    now = datetime.utcnow()

    # Old operation (10 days ago) - should be excluded
    old_op = await SyncMonitor.record_sync_success(
        db=db_session,
        operation_type=SyncOperationType.PLAYER_TO_ATHLETE,
        tenant_id=tenant_id,
    )
    # Manually update timestamp
    from sqlalchemy import update
    update_stmt = (
        update(SyncOperation)
        .where(SyncOperation.id == old_op.id)
        .values(created_at=now - timedelta(days=10))
    )
    await db_session.execute(update_stmt)

    # Recent operation (1 day ago) - should be included
    await SyncMonitor.record_sync_success(
        db=db_session,
        operation_type=SyncOperationType.PLAYER_TO_ATHLETE,
        tenant_id=tenant_id,
    )

    await db_session.commit()

    # Calculate rates for last 7 days
    start_date = now - timedelta(days=7)
    rates = await SyncMonitor.calculate_sync_rates(
        db=db_session,
        tenant_id=tenant_id,
        start_date=start_date,
    )

    assert rates["total_operations"] == 1


@pytest.mark.asyncio
async def test_get_daily_stats(db_session: AsyncSession):
    """Test getting daily statistics."""
    tenant_id = uuid4()

    # Create operations for today
    for _ in range(5):
        await SyncMonitor.record_sync_success(
            db=db_session,
            operation_type=SyncOperationType.PLAYER_TO_ATHLETE,
            tenant_id=tenant_id,
            duration_ms=100.0,
        )

    for _ in range(2):
        await SyncMonitor.record_sync_failure(
            db=db_session,
            operation_type=SyncOperationType.WELLNESS_TO_READINGS,
            tenant_id=tenant_id,
            error_message="Test error",
            duration_ms=200.0,
        )

    await db_session.commit()

    stats = await SyncMonitor.get_daily_stats(db=db_session, tenant_id=tenant_id, days=7)

    assert len(stats) > 0

    # Check that we have stats for today
    today_stats = [s for s in stats if s["date"] == datetime.utcnow().date().isoformat()]
    assert len(today_stats) > 0


@pytest.mark.asyncio
async def test_get_recent_operations(db_session: AsyncSession):
    """Test getting recent operations."""
    tenant_id = uuid4()

    # Create 10 operations
    for i in range(10):
        await SyncMonitor.record_sync_success(
            db=db_session,
            operation_type=SyncOperationType.PLAYER_TO_ATHLETE,
            tenant_id=tenant_id,
        )

    await db_session.commit()

    operations = await SyncMonitor.get_recent_operations(
        db=db_session,
        tenant_id=tenant_id,
        limit=5,
    )

    assert len(operations) == 5
    assert all(op["tenant_id"] == str(tenant_id) for op in operations)


@pytest.mark.asyncio
async def test_get_recent_operations_with_filters(db_session: AsyncSession):
    """Test getting recent operations with filters."""
    tenant_id = uuid4()

    # Create mixed operations
    for _ in range(3):
        await SyncMonitor.record_sync_success(
            db=db_session,
            operation_type=SyncOperationType.PLAYER_TO_ATHLETE,
            tenant_id=tenant_id,
        )

    for _ in range(2):
        await SyncMonitor.record_sync_failure(
            db=db_session,
            operation_type=SyncOperationType.WELLNESS_TO_READINGS,
            tenant_id=tenant_id,
            error_message="Test error",
        )

    await db_session.commit()

    # Filter by operation type
    player_ops = await SyncMonitor.get_recent_operations(
        db=db_session,
        tenant_id=tenant_id,
        operation_type=SyncOperationType.PLAYER_TO_ATHLETE,
    )
    assert len(player_ops) == 3

    # Filter by status
    failures = await SyncMonitor.get_recent_operations(
        db=db_session,
        tenant_id=tenant_id,
        status=SyncOperationStatus.FAILURE,
    )
    assert len(failures) == 2


@pytest.mark.asyncio
async def test_export_metrics(db_session: AsyncSession):
    """Test exporting comprehensive metrics."""
    tenant_id = uuid4()

    # Create some operations
    for _ in range(5):
        await SyncMonitor.record_sync_success(
            db=db_session,
            operation_type=SyncOperationType.PLAYER_TO_ATHLETE,
            tenant_id=tenant_id,
            duration_ms=100.0,
        )

    await db_session.commit()

    metrics = await SyncMonitor.export_metrics(db=db_session, tenant_id=tenant_id)

    assert "overall_rates" in metrics
    assert "daily_stats" in metrics
    assert "operation_counts" in metrics
    assert "avg_durations_ms" in metrics
    assert "timestamp" in metrics

    assert metrics["overall_rates"]["total_operations"] == 5
    assert metrics["overall_rates"]["success_rate"] == 1.0


@pytest.mark.asyncio
async def test_get_failure_summary(db_session: AsyncSession):
    """Test getting failure summary."""
    tenant_id = uuid4()

    # Create some failures
    for i in range(3):
        await SyncMonitor.record_sync_failure(
            db=db_session,
            operation_type=SyncOperationType.WELLNESS_TO_READINGS,
            tenant_id=tenant_id,
            error_message=f"Error {i}",
        )

    await db_session.commit()

    summary = await SyncMonitor.get_failure_summary(
        db=db_session,
        tenant_id=tenant_id,
        hours=24,
    )

    assert summary["failure_count"] == 3
    assert summary["hours"] == 24
    assert len(summary["recent_failures"]) == 3


@pytest.mark.asyncio
async def test_tenant_isolation(db_session: AsyncSession):
    """Test that operations are properly isolated by tenant."""
    tenant_a = uuid4()
    tenant_b = uuid4()

    # Create operations for tenant A
    for _ in range(5):
        await SyncMonitor.record_sync_success(
            db=db_session,
            operation_type=SyncOperationType.PLAYER_TO_ATHLETE,
            tenant_id=tenant_a,
        )

    # Create operations for tenant B
    for _ in range(3):
        await SyncMonitor.record_sync_success(
            db=db_session,
            operation_type=SyncOperationType.PLAYER_TO_ATHLETE,
            tenant_id=tenant_b,
        )

    await db_session.commit()

    # Check tenant A
    rates_a = await SyncMonitor.calculate_sync_rates(db=db_session, tenant_id=tenant_a)
    assert rates_a["total_operations"] == 5

    # Check tenant B
    rates_b = await SyncMonitor.calculate_sync_rates(db=db_session, tenant_id=tenant_b)
    assert rates_b["total_operations"] == 3
