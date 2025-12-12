"""create questionnaires tables for psychological assessments

Revision ID: 2025_11_16_questionnaires
Revises: 2025_11_16_data_import
Create Date: 2025-11-16 01:00:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "2025_11_16_questionnaires"
down_revision: str | None = "2025_11_16_data_import"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    # ============================================
    # 1. QUESTIONNAIRES table
    # ============================================
    op.create_table(
        "questionnaires",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("area", sa.String(length=50), nullable=False, server_default="other"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("timezone('utc', now())"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("timezone('utc', now())"),
            nullable=False,
        ),
    )

    op.create_index("ix_questionnaires_organization_id", "questionnaires", ["organization_id"])
    op.create_index("ix_questionnaires_area", "questionnaires", ["area"])

    op.create_foreign_key(
        "fk_questionnaires_organization",
        "questionnaires",
        "organizations",
        ["organization_id"],
        ["id"],
        ondelete="CASCADE",
    )

    # Enable RLS
    op.execute("ALTER TABLE questionnaires ENABLE ROW LEVEL SECURITY;")
    op.execute(
        """
        CREATE POLICY questionnaires_tenant_isolation
        ON questionnaires
        USING (organization_id = current_setting('app.tenant_id')::uuid);
        """
    )

    # ============================================
    # 2. QUESTIONNAIRE_ITEMS table
    # ============================================
    op.create_table(
        "questionnaire_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("questionnaire_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("label", sa.String(length=500), nullable=False),
        sa.Column("code", sa.String(length=100), nullable=False),
        sa.Column("input_type", sa.String(length=50), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("help_text", sa.String(length=500), nullable=True),
        sa.Column("is_required", sa.Boolean(), nullable=False, server_default="true"),
    )

    op.create_index("ix_questionnaire_items_questionnaire_id", "questionnaire_items", ["questionnaire_id"])

    op.create_foreign_key(
        "fk_questionnaire_items_questionnaire",
        "questionnaire_items",
        "questionnaires",
        ["questionnaire_id"],
        ["id"],
        ondelete="CASCADE",
    )

    # ============================================
    # 3. QUESTIONNAIRE_LINKS table
    # ============================================
    op.create_table(
        "questionnaire_links",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("questionnaire_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("player_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("team_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("token", sa.String(length=255), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("max_uses", sa.Integer(), nullable=True),
        sa.Column("used_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("timezone('utc', now())"),
            nullable=False,
        ),
    )

    op.create_index("ix_questionnaire_links_questionnaire_id", "questionnaire_links", ["questionnaire_id"])
    op.create_index("ix_questionnaire_links_player_id", "questionnaire_links", ["player_id"])
    op.create_index("ix_questionnaire_links_team_id", "questionnaire_links", ["team_id"])
    op.create_index("ix_questionnaire_links_token", "questionnaire_links", ["token"], unique=True)

    op.create_foreign_key(
        "fk_questionnaire_links_questionnaire",
        "questionnaire_links",
        "questionnaires",
        ["questionnaire_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "fk_questionnaire_links_player",
        "questionnaire_links",
        "players",
        ["player_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "fk_questionnaire_links_team",
        "questionnaire_links",
        "teams",
        ["team_id"],
        ["id"],
        ondelete="CASCADE",
    )

    # ============================================
    # 4. QUESTIONNAIRE_RESPONSES table
    # ============================================
    op.create_table(
        "questionnaire_responses",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("questionnaire_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("player_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("link_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "submitted_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("timezone('utc', now())"),
            nullable=False,
        ),
    )

    op.create_index("ix_questionnaire_responses_questionnaire_id", "questionnaire_responses", ["questionnaire_id"])
    op.create_index("ix_questionnaire_responses_player_id", "questionnaire_responses", ["player_id"])

    op.create_foreign_key(
        "fk_questionnaire_responses_questionnaire",
        "questionnaire_responses",
        "questionnaires",
        ["questionnaire_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "fk_questionnaire_responses_player",
        "questionnaire_responses",
        "players",
        ["player_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "fk_questionnaire_responses_link",
        "questionnaire_responses",
        "questionnaire_links",
        ["link_id"],
        ["id"],
        ondelete="SET NULL",
    )

    # ============================================
    # 5. QUESTIONNAIRE_ANSWERS table
    # ============================================
    op.create_table(
        "questionnaire_answers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("response_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("item_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("value_str", sa.String(length=1000), nullable=True),
        sa.Column("value_num", sa.Float(), nullable=True),
    )

    op.create_index("ix_questionnaire_answers_response_id", "questionnaire_answers", ["response_id"])
    op.create_index("ix_questionnaire_answers_item_id", "questionnaire_answers", ["item_id"])

    op.create_foreign_key(
        "fk_questionnaire_answers_response",
        "questionnaire_answers",
        "questionnaire_responses",
        ["response_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "fk_questionnaire_answers_item",
        "questionnaire_answers",
        "questionnaire_items",
        ["item_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    # Drop in reverse order (due to foreign keys)

    # 5. Drop questionnaire_answers
    op.drop_constraint("fk_questionnaire_answers_item", "questionnaire_answers", type_="foreignkey")
    op.drop_constraint("fk_questionnaire_answers_response", "questionnaire_answers", type_="foreignkey")
    op.drop_index("ix_questionnaire_answers_item_id", table_name="questionnaire_answers")
    op.drop_index("ix_questionnaire_answers_response_id", table_name="questionnaire_answers")
    op.drop_table("questionnaire_answers")

    # 4. Drop questionnaire_responses
    op.drop_constraint("fk_questionnaire_responses_link", "questionnaire_responses", type_="foreignkey")
    op.drop_constraint("fk_questionnaire_responses_player", "questionnaire_responses", type_="foreignkey")
    op.drop_constraint("fk_questionnaire_responses_questionnaire", "questionnaire_responses", type_="foreignkey")
    op.drop_index("ix_questionnaire_responses_player_id", table_name="questionnaire_responses")
    op.drop_index("ix_questionnaire_responses_questionnaire_id", table_name="questionnaire_responses")
    op.drop_table("questionnaire_responses")

    # 3. Drop questionnaire_links
    op.drop_constraint("fk_questionnaire_links_team", "questionnaire_links", type_="foreignkey")
    op.drop_constraint("fk_questionnaire_links_player", "questionnaire_links", type_="foreignkey")
    op.drop_constraint("fk_questionnaire_links_questionnaire", "questionnaire_links", type_="foreignkey")
    op.drop_index("ix_questionnaire_links_token", table_name="questionnaire_links")
    op.drop_index("ix_questionnaire_links_team_id", table_name="questionnaire_links")
    op.drop_index("ix_questionnaire_links_player_id", table_name="questionnaire_links")
    op.drop_index("ix_questionnaire_links_questionnaire_id", table_name="questionnaire_links")
    op.drop_table("questionnaire_links")

    # 2. Drop questionnaire_items
    op.drop_constraint("fk_questionnaire_items_questionnaire", "questionnaire_items", type_="foreignkey")
    op.drop_index("ix_questionnaire_items_questionnaire_id", table_name="questionnaire_items")
    op.drop_table("questionnaire_items")

    # 1. Drop questionnaires
    op.execute("DROP POLICY IF EXISTS questionnaires_tenant_isolation ON questionnaires;")
    op.drop_constraint("fk_questionnaires_organization", "questionnaires", type_="foreignkey")
    op.drop_index("ix_questionnaires_area", table_name="questionnaires")
    op.drop_index("ix_questionnaires_organization_id", table_name="questionnaires")
    op.drop_table("questionnaires")
