"""
Sync Monitoring Service - Track and monitor sync operations between System A and System B.

Provides:
- Success/failure tracking
- Performance metrics
- Daily statistics
- Prometheus-style metrics export
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional
from uuid import UUID, uuid4

from sqlalchemy import Column, DateTime, String, Text, Float, Integer, func, select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import Field, SQLModel


class SyncOperationType(str):
    """Types of sync operations."""
    PLAYER_TO_ATHLETE = "player_to_athlete"
    WELLNESS_TO_READINGS = "wellness_to_readings"
    SESSION_TO_SESSION = "session_to_session"
    BULK_MIGRATION = "bulk_migration"


class SyncOperationStatus(str):
    """Status of sync operations."""
    SUCCESS = "success"
    FAILURE = "failure"
    IN_PROGRESS = "in_progress"


class SyncOperation(SQLModel, table=True):
    """Tracks individual sync operations for monitoring and alerting."""

    __tablename__ = "sync_operations"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    tenant_id: Optional[UUID] = Field(default=None, index=True)
    operation_type: str = Field(sa_column=Column(String(100), nullable=False, index=True))
    status: str = Field(sa_column=Column(String(50), nullable=False, index=True))
    source_id: Optional[UUID] = Field(default=None)  # ID from System A
    target_id: Optional[UUID] = Field(default=None)  # ID from System B
    duration_ms: Optional[float] = Field(default=None)
    error_message: Optional[str] = Field(default=None, sa_column=Column(Text()))
    metadata_payload: Optional[str] = Field(
        default=None,
        sa_column=Column("metadata", Text()),
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        sa_column=Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True),
    )


class SyncMonitor:
    """Service for monitoring and tracking sync operations."""

    @staticmethod
    async def record_sync_success(
        db: AsyncSession,
        operation_type: str,
        tenant_id: Optional[UUID] = None,
        source_id: Optional[UUID] = None,
        target_id: Optional[UUID] = None,
        duration_ms: Optional[float] = None,
            metadata: Optional[Dict] = None,
    ) -> SyncOperation:
        """
        Record a successful sync operation.

        Args:
            db: Database session
            operation_type: Type of sync operation
            tenant_id: Optional tenant UUID
            source_id: Optional source entity ID (System A)
            target_id: Optional target entity ID (System B)
            duration_ms: Operation duration in milliseconds
            metadata: Optional metadata dict

        Returns:
            Created SyncOperation record
        """
        operation = SyncOperation(
            tenant_id=tenant_id,
            operation_type=operation_type,
            status=SyncOperationStatus.SUCCESS,
            source_id=source_id,
            target_id=target_id,
            duration_ms=duration_ms,
            metadata_payload=str(metadata) if metadata else None,
        )
        db.add(operation)
        await db.flush()
        return operation

    @staticmethod
    async def record_sync_failure(
        db: AsyncSession,
        operation_type: str,
        error_message: str,
        tenant_id: Optional[UUID] = None,
        source_id: Optional[UUID] = None,
        duration_ms: Optional[float] = None,
            metadata: Optional[Dict] = None,
    ) -> SyncOperation:
        """
        Record a failed sync operation.

        Args:
            db: Database session
            operation_type: Type of sync operation
            error_message: Error description
            tenant_id: Optional tenant UUID
            source_id: Optional source entity ID (System A)
            duration_ms: Operation duration in milliseconds
            metadata: Optional metadata dict

        Returns:
            Created SyncOperation record
        """
        operation = SyncOperation(
            tenant_id=tenant_id,
            operation_type=operation_type,
            status=SyncOperationStatus.FAILURE,
            source_id=source_id,
            duration_ms=duration_ms,
            error_message=error_message,
            metadata_payload=str(metadata) if metadata else None,
        )
        db.add(operation)
        await db.flush()
        return operation

    @staticmethod
    async def calculate_sync_rates(
        db: AsyncSession,
        tenant_id: Optional[UUID] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Dict[str, float]:
        """
        Calculate success and failure rates for sync operations.

        Args:
            db: Database session
            tenant_id: Optional tenant filter
            start_date: Optional start date filter
            end_date: Optional end date filter

        Returns:
            Dict with success_rate, failure_rate, total_operations
        """
        # Build query
        conditions = []
        if tenant_id:
            conditions.append(SyncOperation.tenant_id == tenant_id)
        if start_date:
            conditions.append(SyncOperation.created_at >= start_date)
        if end_date:
            conditions.append(SyncOperation.created_at <= end_date)

        # Count total operations
        total_stmt = select(func.count(SyncOperation.id))
        if conditions:
            total_stmt = total_stmt.where(and_(*conditions))
        total_result = await db.execute(total_stmt)
        total_operations = total_result.scalar() or 0

        if total_operations == 0:
            return {
                "success_rate": 0.0,
                "failure_rate": 0.0,
                "total_operations": 0,
            }

        # Count successful operations
        success_conditions = conditions + [SyncOperation.status == SyncOperationStatus.SUCCESS]
        success_stmt = select(func.count(SyncOperation.id)).where(and_(*success_conditions))
        success_result = await db.execute(success_stmt)
        success_count = success_result.scalar() or 0

        # Calculate rates
        success_rate = success_count / total_operations
        failure_rate = 1.0 - success_rate

        return {
            "success_rate": round(success_rate, 4),
            "failure_rate": round(failure_rate, 4),
            "total_operations": total_operations,
            "success_count": success_count,
            "failure_count": total_operations - success_count,
        }

    @staticmethod
    async def get_daily_stats(
        db: AsyncSession,
        tenant_id: Optional[UUID] = None,
        days: int = 7,
    ) -> List[Dict]:
        """
        Get daily statistics for sync operations.

        Args:
            db: Database session
            tenant_id: Optional tenant filter
            days: Number of days to retrieve (default 7)

        Returns:
            List of daily statistics dicts
        """
        start_date = datetime.utcnow() - timedelta(days=days)

        # Query for daily stats
        conditions = [SyncOperation.created_at >= start_date]
        if tenant_id:
            conditions.append(SyncOperation.tenant_id == tenant_id)

        stmt = select(
            func.date(SyncOperation.created_at).label("date"),
            SyncOperation.operation_type,
            SyncOperation.status,
            func.count(SyncOperation.id).label("count"),
            func.avg(SyncOperation.duration_ms).label("avg_duration_ms"),
        ).where(
            and_(*conditions)
        ).group_by(
            func.date(SyncOperation.created_at),
            SyncOperation.operation_type,
            SyncOperation.status,
        ).order_by(
            func.date(SyncOperation.created_at).desc()
        )

        result = await db.execute(stmt)
        rows = result.all()

        # Format results
        daily_stats = []
        for row in rows:
            daily_stats.append({
                "date": row.date.isoformat() if hasattr(row.date, 'isoformat') else str(row.date),
                "operation_type": row.operation_type,
                "status": row.status,
                "count": row.count,
                "avg_duration_ms": round(row.avg_duration_ms, 2) if row.avg_duration_ms else None,
            })

        return daily_stats

    @staticmethod
    async def get_recent_operations(
        db: AsyncSession,
        tenant_id: Optional[UUID] = None,
        limit: int = 100,
        operation_type: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[Dict]:
        """
        Get recent sync operations.

        Args:
            db: Database session
            tenant_id: Optional tenant filter
            limit: Maximum number of records to return
            operation_type: Optional operation type filter
            status: Optional status filter

        Returns:
            List of recent operations
        """
        conditions = []
        if tenant_id:
            conditions.append(SyncOperation.tenant_id == tenant_id)
        if operation_type:
            conditions.append(SyncOperation.operation_type == operation_type)
        if status:
            conditions.append(SyncOperation.status == status)

        stmt = select(SyncOperation).order_by(SyncOperation.created_at.desc()).limit(limit)
        if conditions:
            stmt = stmt.where(and_(*conditions))

        result = await db.execute(stmt)
        operations = result.scalars().all()

        return [
            {
                "id": str(op.id),
                "tenant_id": str(op.tenant_id) if op.tenant_id else None,
                "operation_type": op.operation_type,
                "status": op.status,
                "source_id": str(op.source_id) if op.source_id else None,
                "target_id": str(op.target_id) if op.target_id else None,
                "duration_ms": op.duration_ms,
                "error_message": op.error_message,
                "created_at": op.created_at.isoformat(),
            }
            for op in operations
        ]

    @staticmethod
    async def export_metrics(
        db: AsyncSession,
        tenant_id: Optional[UUID] = None,
    ) -> Dict[str, any]:
        """
        Export metrics in Prometheus-style format.

        Args:
            db: Database session
            tenant_id: Optional tenant filter

        Returns:
            Dict with metrics suitable for monitoring systems
        """
        # Get overall rates
        rates = await SyncMonitor.calculate_sync_rates(db, tenant_id)

        # Get daily stats for last 7 days
        daily_stats = await SyncMonitor.get_daily_stats(db, tenant_id, days=7)

        # Get counts by operation type
        conditions = []
        if tenant_id:
            conditions.append(SyncOperation.tenant_id == tenant_id)

        type_stmt = select(
            SyncOperation.operation_type,
            SyncOperation.status,
            func.count(SyncOperation.id).label("count"),
        ).group_by(
            SyncOperation.operation_type,
            SyncOperation.status,
        )
        if conditions:
            type_stmt = type_stmt.where(and_(*conditions))

        type_result = await db.execute(type_stmt)
        type_rows = type_result.all()

        operation_counts = {}
        for row in type_rows:
            key = f"{row.operation_type}_{row.status}"
            operation_counts[key] = row.count

        # Get average duration by operation type
        duration_stmt = select(
            SyncOperation.operation_type,
            func.avg(SyncOperation.duration_ms).label("avg_duration"),
        ).where(
            SyncOperation.duration_ms.isnot(None)
        ).group_by(
            SyncOperation.operation_type
        )
        if conditions:
            duration_stmt = duration_stmt.where(and_(*conditions))

        duration_result = await db.execute(duration_stmt)
        duration_rows = duration_result.all()

        avg_durations = {
            row.operation_type: round(row.avg_duration, 2) if row.avg_duration else 0
            for row in duration_rows
        }

        return {
            "overall_rates": rates,
            "daily_stats": daily_stats,
            "operation_counts": operation_counts,
            "avg_durations_ms": avg_durations,
            "timestamp": datetime.utcnow().isoformat(),
        }

    @staticmethod
    async def get_failure_summary(
        db: AsyncSession,
        tenant_id: Optional[UUID] = None,
        hours: int = 24,
    ) -> Dict[str, any]:
        """
        Get summary of failures for alerting.

        Args:
            db: Database session
            tenant_id: Optional tenant filter
            hours: Number of hours to look back

        Returns:
            Dict with failure summary and top error messages
        """
        start_time = datetime.utcnow() - timedelta(hours=hours)

        conditions = [
            SyncOperation.status == SyncOperationStatus.FAILURE,
            SyncOperation.created_at >= start_time,
        ]
        if tenant_id:
            conditions.append(SyncOperation.tenant_id == tenant_id)

        # Count failures
        count_stmt = select(func.count(SyncOperation.id)).where(and_(*conditions))
        count_result = await db.execute(count_stmt)
        failure_count = count_result.scalar() or 0

        # Get recent failures with error messages
        failure_stmt = (
            select(SyncOperation)
            .where(and_(*conditions))
            .order_by(SyncOperation.created_at.desc())
            .limit(10)
        )
        failure_result = await db.execute(failure_stmt)
        recent_failures = failure_result.scalars().all()

        return {
            "failure_count": failure_count,
            "hours": hours,
            "recent_failures": [
                {
                    "id": str(f.id),
                    "operation_type": f.operation_type,
                    "error_message": f.error_message,
                    "created_at": f.created_at.isoformat(),
                }
                for f in recent_failures
            ],
        }
