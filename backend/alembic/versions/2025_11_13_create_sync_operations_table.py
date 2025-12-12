"""create sync_operations table

Revision ID: 2025_11_13_sync_ops
Revises: 2025_11_09_add_player_fk_and_policies, c66004d33570
Create Date: 2025-11-13 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '2025_11_13_sync_ops'
down_revision: Union[str, Sequence[str], None] = ('2025_11_09_add_player_fk_and_policies', 'c66004d33570')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create sync_operations table
    op.create_table(
        'sync_operations',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('operation_type', sa.String(length=100), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False),
        sa.Column('source_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('target_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('duration_ms', sa.Float(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('metadata', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )

    # Create indexes for performance
    # Index on tenant_id for filtering
    op.create_index(
        'ix_sync_operations_tenant_id',
        'sync_operations',
        ['tenant_id'],
        unique=False
    )

    # Index on operation_type for filtering by type
    op.create_index(
        'ix_sync_operations_operation_type',
        'sync_operations',
        ['operation_type'],
        unique=False
    )

    # Index on status for filtering by status
    op.create_index(
        'ix_sync_operations_status',
        'sync_operations',
        ['status'],
        unique=False
    )

    # Index on created_at for time-based queries and sorting
    op.create_index(
        'ix_sync_operations_created_at',
        'sync_operations',
        ['created_at'],
        unique=False
    )

    # Composite index for common query patterns (tenant + created_at)
    op.create_index(
        'ix_sync_operations_tenant_created',
        'sync_operations',
        ['tenant_id', 'created_at'],
        unique=False
    )

    # Composite index for filtering by tenant + operation_type
    op.create_index(
        'ix_sync_operations_tenant_type',
        'sync_operations',
        ['tenant_id', 'operation_type'],
        unique=False
    )

    # Composite index for filtering by tenant + status
    op.create_index(
        'ix_sync_operations_tenant_status',
        'sync_operations',
        ['tenant_id', 'status'],
        unique=False
    )


def downgrade() -> None:
    # Drop indexes
    op.drop_index('ix_sync_operations_tenant_status', table_name='sync_operations')
    op.drop_index('ix_sync_operations_tenant_type', table_name='sync_operations')
    op.drop_index('ix_sync_operations_tenant_created', table_name='sync_operations')
    op.drop_index('ix_sync_operations_created_at', table_name='sync_operations')
    op.drop_index('ix_sync_operations_status', table_name='sync_operations')
    op.drop_index('ix_sync_operations_operation_type', table_name='sync_operations')
    op.drop_index('ix_sync_operations_tenant_id', table_name='sync_operations')

    # Drop table
    op.drop_table('sync_operations')
