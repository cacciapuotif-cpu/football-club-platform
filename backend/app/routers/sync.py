"""
Sync Monitoring API Router.

Provides endpoints for monitoring and analyzing sync operations between System A and System B.
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.dependencies import get_current_user
from app.models.user import User
from app.services.sync_monitor import SyncMonitor

router = APIRouter()


@router.get("/metrics")
async def get_sync_metrics(
    tenant_id: Optional[UUID] = Query(None, description="Filter by tenant ID"),
    days: int = Query(7, ge=1, le=90, description="Number of days for daily stats"),
    db: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """
    Get comprehensive sync metrics including success rates, daily stats, and recent operations.

    Returns:
    - overall_rates: Success and failure rates
    - daily_stats: Daily statistics for the past N days
    - operation_counts: Counts by operation type and status
    - avg_durations_ms: Average duration by operation type
    - recent_operations: Last 100 sync operations
    """
    # Export all metrics
    metrics = await SyncMonitor.export_metrics(db, tenant_id)

    # Add recent operations
    recent_operations = await SyncMonitor.get_recent_operations(
        db=db,
        tenant_id=tenant_id,
        limit=100,
    )

    return {
        "success_rate": metrics["overall_rates"]["success_rate"],
        "failure_rate": metrics["overall_rates"]["failure_rate"],
        "total_operations": metrics["overall_rates"]["total_operations"],
        "daily_stats": metrics["daily_stats"],
        "operation_counts": metrics["operation_counts"],
        "avg_durations_ms": metrics["avg_durations_ms"],
        "recent_operations": recent_operations,
        "timestamp": metrics["timestamp"],
    }


@router.get("/rates")
async def get_sync_rates(
    tenant_id: Optional[UUID] = Query(None, description="Filter by tenant ID"),
    days: int = Query(7, ge=1, le=90, description="Days to calculate rates for"),
    db: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """
    Get success and failure rates for sync operations.

    Returns:
    - success_rate: Percentage of successful operations
    - failure_rate: Percentage of failed operations
    - total_operations: Total number of operations
    - success_count: Number of successful operations
    - failure_count: Number of failed operations
    """
    from datetime import datetime, timedelta

    start_date = datetime.utcnow() - timedelta(days=days) if days else None

    rates = await SyncMonitor.calculate_sync_rates(
        db=db,
        tenant_id=tenant_id,
        start_date=start_date,
    )

    return rates


@router.get("/daily-stats")
async def get_daily_stats(
    tenant_id: Optional[UUID] = Query(None, description="Filter by tenant ID"),
    days: int = Query(7, ge=1, le=90, description="Number of days to retrieve"),
    db: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """
    Get daily statistics for sync operations.

    Returns a list of daily statistics including:
    - date: Date of the stats
    - operation_type: Type of operation
    - status: Success or failure
    - count: Number of operations
    - avg_duration_ms: Average duration in milliseconds
    """
    stats = await SyncMonitor.get_daily_stats(
        db=db,
        tenant_id=tenant_id,
        days=days,
    )

    return {"daily_stats": stats, "days": days}


@router.get("/recent-operations")
async def get_recent_operations(
    tenant_id: Optional[UUID] = Query(None, description="Filter by tenant ID"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records"),
    operation_type: Optional[str] = Query(None, description="Filter by operation type"),
    status: Optional[str] = Query(None, description="Filter by status (success/failure)"),
    db: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """
    Get recent sync operations with optional filters.

    Returns a list of operations with details:
    - id: Operation ID
    - tenant_id: Tenant UUID
    - operation_type: Type of operation
    - status: Success or failure
    - source_id: Source entity ID (System A)
    - target_id: Target entity ID (System B)
    - duration_ms: Operation duration in milliseconds
    - error_message: Error message if failed
    - created_at: Timestamp
    """
    operations = await SyncMonitor.get_recent_operations(
        db=db,
        tenant_id=tenant_id,
        limit=limit,
        operation_type=operation_type,
        status=status,
    )

    return {"operations": operations, "count": len(operations)}


@router.get("/failures")
async def get_failure_summary(
    tenant_id: Optional[UUID] = Query(None, description="Filter by tenant ID"),
    hours: int = Query(24, ge=1, le=168, description="Number of hours to look back"),
    db: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """
    Get summary of recent failures for alerting.

    Returns:
    - failure_count: Total number of failures
    - hours: Time window
    - recent_failures: List of recent failures with error messages
    """
    summary = await SyncMonitor.get_failure_summary(
        db=db,
        tenant_id=tenant_id,
        hours=hours,
    )

    return summary


@router.get("/health")
async def get_sync_health(
    tenant_id: Optional[UUID] = Query(None, description="Filter by tenant ID"),
    db: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """
    Get overall health status of sync operations.

    Returns:
    - status: "healthy", "degraded", or "unhealthy"
    - success_rate: Current success rate
    - recent_failures: Number of failures in last 24 hours
    - message: Human-readable status message
    """
    from datetime import datetime, timedelta

    # Get rates for last 24 hours
    start_date = datetime.utcnow() - timedelta(hours=24)
    rates = await SyncMonitor.calculate_sync_rates(
        db=db,
        tenant_id=tenant_id,
        start_date=start_date,
    )

    # Get failure count
    failures = await SyncMonitor.get_failure_summary(
        db=db,
        tenant_id=tenant_id,
        hours=24,
    )

    success_rate = rates["success_rate"]
    failure_count = failures["failure_count"]

    # Determine health status
    if success_rate >= 0.95 and failure_count < 10:
        status = "healthy"
        message = "All sync operations are functioning normally"
    elif success_rate >= 0.85:
        status = "degraded"
        message = f"Sync operations are experiencing some issues ({failure_count} failures in 24h)"
    else:
        status = "unhealthy"
        message = f"Sync operations are severely degraded ({failure_count} failures in 24h, {success_rate:.1%} success rate)"

    return {
        "status": status,
        "success_rate": success_rate,
        "failure_rate": rates["failure_rate"],
        "total_operations_24h": rates["total_operations"],
        "recent_failures": failure_count,
        "message": message,
    }
