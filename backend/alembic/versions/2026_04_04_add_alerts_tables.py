"""Add alerts, alert_preferences, alert_channels, push_subscriptions tables

Revision ID: 2026_04_04_alerts
Revises: 2026_03_03_playermaker
Create Date: 2026-04-04
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '2026_04_04_alerts'
down_revision = '2026_03_03_playermaker'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # player_alerts
    op.create_table(
        'player_alerts',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('player_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('players.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('date', sa.Date, nullable=False, index=True),
        sa.Column('type', sa.String(50), nullable=False),
        sa.Column('level', sa.String(20), nullable=False, server_default='info'),
        sa.Column('message', sa.Text, nullable=False),
        sa.Column('resolved', sa.Boolean, nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    )

    # alert_preferences
    op.create_table(
        'alert_preferences',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('player_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('players.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('team_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('metric', sa.String(100), nullable=False),
        sa.Column('threshold_min', sa.Numeric(10, 4), nullable=True),
        sa.Column('threshold_max', sa.Numeric(10, 4), nullable=True),
        sa.Column('level', sa.String(20), nullable=False, server_default='warning'),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), onupdate=sa.text('now()'), nullable=False),
    )

    # alert_channels
    op.create_table(
        'alert_channels',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('player_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('players.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('channel', sa.String(50), nullable=False),
        sa.Column('address', sa.String(255), nullable=False),
        sa.Column('active', sa.Boolean, nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    )

    # push_subscriptions
    op.create_table(
        'push_subscriptions',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column('endpoint', sa.Text, nullable=False),
        sa.Column('p256dh', sa.Text, nullable=False),
        sa.Column('auth', sa.Text, nullable=False),
        sa.Column('active', sa.Boolean, nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    )

    # View vw_alerts_monthly
    op.execute("""
        CREATE OR REPLACE VIEW vw_alerts_monthly AS
        SELECT
            pa.player_id,
            date_trunc('month', pa.date) AS month,
            COUNT(*) AS total_alerts,
            COUNT(*) FILTER (WHERE pa.level = 'critical') AS critical_count,
            COUNT(*) FILTER (WHERE pa.level = 'warning') AS warning_count,
            COUNT(*) FILTER (WHERE pa.level = 'info') AS info_count,
            COUNT(*) FILTER (WHERE pa.resolved = true) AS resolved_count
        FROM player_alerts pa
        GROUP BY pa.player_id, date_trunc('month', pa.date)
    """)


def downgrade() -> None:
    op.execute("DROP VIEW IF EXISTS vw_alerts_monthly")
    op.drop_table('push_subscriptions')
    op.drop_table('alert_channels')
    op.drop_table('alert_preferences')
    op.drop_table('player_alerts')
