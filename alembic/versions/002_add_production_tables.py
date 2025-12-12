"""add production tables for wellness source, whatsapp, and device sync

Revision ID: 002_add_production_tables
Revises: 001_enable_rls_multi_tenant
Create Date: 2025-12-12 16:30:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
import uuid

# revision identifiers, used by Alembic.
revision = '002_add_production_tables'
down_revision = '001_enable_rls_multi_tenant'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Add 'source' field to wellness_data table
    op.add_column('wellness_data', sa.Column(
        'source',
        sa.String(length=20),
        nullable=False,
        server_default='manual',
        comment='Data source: manual, whatsapp, device, app'
    ))

    # Create index on source for filtering
    op.create_index(
        'ix_wellness_data_source',
        'wellness_data',
        ['source']
    )

    # 2. Create whatsapp_messages table
    op.create_table(
        'whatsapp_messages',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('player_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('direction', sa.String(length=10), nullable=False, comment='inbound or outbound'),
        sa.Column('message_type', sa.String(length=20), nullable=False, comment='wellness_prompt, wellness_response, alert, report'),
        sa.Column('phone_number', sa.String(length=20), nullable=False),
        sa.Column('message_content', sa.Text(), nullable=True),
        sa.Column('conversation_state', sa.String(length=30), nullable=True, comment='awaiting_wellness, awaiting_sleep, awaiting_soreness, complete'),
        sa.Column('whatsapp_message_id', sa.String(length=100), nullable=True),
        sa.Column('status', sa.String(length=20), nullable=True, comment='sent, delivered, read, failed'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['tenant_id'], ['organizations.id'], ),
        sa.ForeignKeyConstraint(['player_id'], ['players.id'], ),
    )

    # Create indexes for whatsapp_messages
    op.create_index('ix_whatsapp_messages_tenant_id', 'whatsapp_messages', ['tenant_id'])
    op.create_index('ix_whatsapp_messages_player_id', 'whatsapp_messages', ['player_id'])
    op.create_index('ix_whatsapp_messages_created_at', 'whatsapp_messages', ['created_at'])
    op.create_index('ix_whatsapp_messages_phone', 'whatsapp_messages', ['phone_number'])

    # Add RLS policy for whatsapp_messages
    op.execute("""
        ALTER TABLE whatsapp_messages ENABLE ROW LEVEL SECURITY;

        CREATE POLICY tenant_isolation_whatsapp ON whatsapp_messages
            USING (tenant_id = current_setting('app.tenant_id', true)::uuid);
    """)

    # 3. Create device_sync_log table
    op.create_table(
        'device_sync_log',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('player_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('device_type', sa.String(length=30), nullable=False, comment='xiaomi_band, amazfit, polar, garmin, whoop, other'),
        sa.Column('device_user_id', sa.String(length=100), nullable=True, comment='User ID on device platform'),
        sa.Column('last_sync_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('sync_status', sa.String(length=20), nullable=True, comment='success, failed, pending'),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('data_points_synced', sa.Integer(), nullable=True, default=0),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['tenant_id'], ['organizations.id'], ),
        sa.ForeignKeyConstraint(['player_id'], ['players.id'], ),
    )

    # Create indexes for device_sync_log
    op.create_index('ix_device_sync_log_tenant_id', 'device_sync_log', ['tenant_id'])
    op.create_index('ix_device_sync_log_player_id', 'device_sync_log', ['player_id'])
    op.create_index('ix_device_sync_log_device_type', 'device_sync_log', ['device_type'])
    op.create_index('ix_device_sync_log_last_sync', 'device_sync_log', ['last_sync_at'])

    # Add RLS policy for device_sync_log
    op.execute("""
        ALTER TABLE device_sync_log ENABLE ROW LEVEL SECURITY;

        CREATE POLICY tenant_isolation_device_sync ON device_sync_log
            USING (tenant_id = current_setting('app.tenant_id', true)::uuid);
    """)

    # 4. Add device info to players table
    op.add_column('players', sa.Column(
        'phone',
        sa.String(length=20),
        nullable=True,
        comment='Phone number for WhatsApp integration'
    ))

    op.add_column('players', sa.Column(
        'whatsapp_opted_in',
        sa.Boolean(),
        nullable=False,
        server_default='false',
        comment='Has player opted in to WhatsApp notifications'
    ))

    op.add_column('players', sa.Column(
        'device_type',
        sa.String(length=30),
        nullable=True,
        comment='Primary device type: none, xiaomi_band, amazfit, polar, garmin, whoop, other'
    ))

    op.add_column('players', sa.Column(
        'device_user_id',
        sa.String(length=100),
        nullable=True,
        comment='User ID on device platform for sync'
    ))

    # Create index on phone for WhatsApp lookups
    op.create_index('ix_players_phone', 'players', ['phone'])

    # 5. Add subscription fields to organizations table
    op.add_column('organizations', sa.Column(
        'subscription_tier',
        sa.String(length=20),
        nullable=False,
        server_default='free',
        comment='Subscription tier: free, starter, pro, enterprise'
    ))

    op.add_column('organizations', sa.Column(
        'subscription_expires_at',
        sa.DateTime(timezone=True),
        nullable=True,
        comment='Subscription expiration date'
    ))

    op.add_column('organizations', sa.Column(
        'max_teams',
        sa.Integer(),
        nullable=False,
        server_default='1',
        comment='Maximum number of teams allowed'
    ))

    op.add_column('organizations', sa.Column(
        'max_players',
        sa.Integer(),
        nullable=False,
        server_default='25',
        comment='Maximum number of players allowed'
    ))

    op.add_column('organizations', sa.Column(
        'whatsapp_enabled',
        sa.Boolean(),
        nullable=False,
        server_default='false',
        comment='WhatsApp integration enabled'
    ))

    op.add_column('organizations', sa.Column(
        'whatsapp_phone_id',
        sa.String(length=50),
        nullable=True,
        comment='WhatsApp Business Phone Number ID'
    ))

    print("✅ Migration 002: Production tables created successfully")


def downgrade() -> None:
    # Remove organization subscription fields
    op.drop_column('organizations', 'whatsapp_phone_id')
    op.drop_column('organizations', 'whatsapp_enabled')
    op.drop_column('organizations', 'max_players')
    op.drop_column('organizations', 'max_teams')
    op.drop_column('organizations', 'subscription_expires_at')
    op.drop_column('organizations', 'subscription_tier')

    # Remove player device fields
    op.drop_index('ix_players_phone', table_name='players')
    op.drop_column('players', 'device_user_id')
    op.drop_column('players', 'device_type')
    op.drop_column('players', 'whatsapp_opted_in')
    op.drop_column('players', 'phone')

    # Drop device_sync_log table
    op.execute("DROP POLICY IF EXISTS tenant_isolation_device_sync ON device_sync_log;")
    op.drop_index('ix_device_sync_log_last_sync', table_name='device_sync_log')
    op.drop_index('ix_device_sync_log_device_type', table_name='device_sync_log')
    op.drop_index('ix_device_sync_log_player_id', table_name='device_sync_log')
    op.drop_index('ix_device_sync_log_tenant_id', table_name='device_sync_log')
    op.drop_table('device_sync_log')

    # Drop whatsapp_messages table
    op.execute("DROP POLICY IF EXISTS tenant_isolation_whatsapp ON whatsapp_messages;")
    op.drop_index('ix_whatsapp_messages_phone', table_name='whatsapp_messages')
    op.drop_index('ix_whatsapp_messages_created_at', table_name='whatsapp_messages')
    op.drop_index('ix_whatsapp_messages_player_id', table_name='whatsapp_messages')
    op.drop_index('ix_whatsapp_messages_tenant_id', table_name='whatsapp_messages')
    op.drop_table('whatsapp_messages')

    # Remove wellness source field
    op.drop_index('ix_wellness_data_source', table_name='wellness_data')
    op.drop_column('wellness_data', 'source')

    print("✅ Migration 002: Rollback completed")
