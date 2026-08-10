"""Initial consent and questionnaire schema.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-08-08
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


CONSENT_TYPE = postgresql.ENUM(
    "processing",
    "art9_special",
    "minor_guardian",
    name="consent_type",
    schema="core",
    create_type=False,
)
QUESTIONNAIRE_TYPE = postgresql.ENUM(
    "daily_wellness",
    "srpe",
    "weekly_psych",
    "monthly",
    name="questionnaire_type",
    schema="core",
    create_type=False,
)
SCALE_TYPE = postgresql.ENUM(
    "likert5",
    "cr10",
    "numeric",
    "choice",
    name="scale_type",
    schema="core",
    create_type=False,
)
SCORE_CODE = postgresql.ENUM(
    "srpe_load",
    "wellness_z",
    "acwr_ewma",
    "readiness_flag",
    name="score_code",
    schema="core",
    create_type=False,
)
CHANNEL_TYPE = postgresql.ENUM(
    "whatsapp",
    "web",
    "manual",
    name="channel_type",
    schema="core",
    create_type=False,
)
READINESS = postgresql.ENUM(
    "green",
    "amber",
    "red",
    "baseline",
    name="readiness",
    schema="core",
    create_type=False,
)


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")

    op.execute("CREATE SCHEMA IF NOT EXISTS restricted")
    op.execute("CREATE SCHEMA IF NOT EXISTS core")

    op.execute(
        "CREATE TYPE core.consent_type "
        "AS ENUM ('processing','art9_special','minor_guardian')"
    )
    op.execute(
        "CREATE TYPE core.questionnaire_type "
        "AS ENUM ('daily_wellness','srpe','weekly_psych','monthly')"
    )
    op.execute(
        "CREATE TYPE core.scale_type AS ENUM ('likert5','cr10','numeric','choice')"
    )
    op.execute(
        "CREATE TYPE core.score_code "
        "AS ENUM ('srpe_load','wellness_z','acwr_ewma','readiness_flag')"
    )
    op.execute("CREATE TYPE core.channel_type AS ENUM ('whatsapp','web','manual')")
    op.execute("CREATE TYPE core.readiness AS ENUM ('green','amber','red','baseline')")

    op.create_table(
        "athlete_identity",
        sa.Column(
            "athlete_id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("full_name", sa.Text(), nullable=False),
        sa.Column("phone_e164", sa.Text(), nullable=False),
        sa.Column("guardian_name", sa.Text(), nullable=True),
        sa.Column("guardian_phone", sa.Text(), nullable=True),
        sa.Column("external_ref", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("athlete_id"),
        schema="restricted",
    )

    op.create_table(
        "athlete",
        sa.Column("athlete_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("team_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("position", sa.Text(), nullable=True),
        sa.Column("birth_year", sa.Integer(), nullable=False),
        sa.Column("dominant_foot", sa.Text(), nullable=True),
        sa.Column(
            "active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "birth_year BETWEEN 1950 AND extract(year from now())::int"
        ),
        sa.CheckConstraint("dominant_foot IN ('left','right','both')"),
        sa.PrimaryKeyConstraint("athlete_id"),
        schema="core",
    )

    op.create_table(
        "wearable_session",
        sa.Column(
            "session_id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("athlete_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("session_date", sa.Date(), nullable=False),
        sa.Column("source_device", sa.Text(), nullable=False),
        sa.Column("duration_min", sa.Numeric(), nullable=True),
        sa.Column("total_distance", sa.Numeric(), nullable=True),
        sa.Column("hsr_distance", sa.Numeric(), nullable=True),
        sa.Column("sprint_distance", sa.Numeric(), nullable=True),
        sa.Column("accel_count", sa.Integer(), nullable=True),
        sa.Column("decel_count", sa.Integer(), nullable=True),
        sa.Column("player_load", sa.Numeric(), nullable=True),
        sa.Column("peak_speed", sa.Numeric(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["athlete_id"],
            ["core.athlete.athlete_id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("session_id"),
        schema="core",
    )

    op.create_table(
        "questionnaire",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("code", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("type", QUESTIONNAIRE_TYPE, nullable=False),
        sa.Column("version", sa.Text(), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code", "version"),
        schema="core",
    )

    op.create_table(
        "question",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("questionnaire_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("code", sa.Text(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("scale", SCALE_TYPE, nullable=False),
        sa.Column("min", sa.Numeric(), nullable=True),
        sa.Column("max", sa.Numeric(), nullable=True),
        sa.Column(
            "reverse_scored",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column("instrument_ref", sa.Text(), nullable=True),
        sa.Column("ord", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.CheckConstraint("min IS NULL OR max IS NULL OR min < max"),
        sa.ForeignKeyConstraint(
            ["questionnaire_id"],
            ["core.questionnaire.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("questionnaire_id", "code"),
        schema="core",
    )

    op.create_table(
        "magic_link_token",
        sa.Column("token", sa.Text(), nullable=False),
        sa.Column("athlete_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("questionnaire_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("session_date", sa.Date(), nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "issued_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["athlete_id"],
            ["core.athlete.athlete_id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["questionnaire_id"],
            ["core.questionnaire.id"],
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["core.wearable_session.session_id"],
        ),
        sa.PrimaryKeyConstraint("token"),
        schema="core",
    )

    op.create_table(
        "questionnaire_response",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("athlete_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("questionnaire_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("version", sa.Text(), nullable=False),
        sa.Column("session_date", sa.Date(), nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "submitted_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "channel",
            CHANNEL_TYPE,
            server_default=sa.text("'whatsapp'::core.channel_type"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["athlete_id"],
            ["core.athlete.athlete_id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["questionnaire_id"],
            ["core.questionnaire.id"],
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["core.wearable_session.session_id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        schema="core",
    )

    op.create_table(
        "response_item",
        sa.Column("response_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("question_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("value_num", sa.Numeric(), nullable=True),
        sa.Column("value_text", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(
            ["question_id"],
            ["core.question.id"],
        ),
        sa.ForeignKeyConstraint(
            ["response_id"],
            ["core.questionnaire_response.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("response_id", "question_id"),
        schema="core",
    )

    op.create_table(
        "derived_score",
        sa.Column("athlete_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("code", SCORE_CODE, nullable=False),
        sa.Column("value", sa.Numeric(), nullable=True),
        sa.Column("readiness", READINESS, nullable=True),
        sa.Column(
            "baseline_ready",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column("pipeline_version", sa.Text(), nullable=False),
        sa.Column(
            "computed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["athlete_id"],
            ["core.athlete.athlete_id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("athlete_id", "date", "code"),
        schema="core",
    )

    op.create_table(
        "consent",
        sa.Column(
            "consent_id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("athlete_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("type", CONSENT_TYPE, nullable=False),
        sa.Column("version", sa.Text(), nullable=False),
        sa.Column(
            "granted_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("withdrawn_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["athlete_id"],
            ["core.athlete.athlete_id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("consent_id"),
        sa.UniqueConstraint("athlete_id", "type", "version"),
        schema="core",
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION core.enforce_consent() RETURNS trigger AS $fn$
        DECLARE
          v_is_minor   boolean;
          v_processing boolean;
          v_art9       boolean;
          v_guardian   boolean;
        BEGIN
          SELECT (birth_year > extract(year from now())::int - 18)
            INTO v_is_minor FROM core.athlete WHERE athlete_id = NEW.athlete_id;
          SELECT bool_or(type='processing'), bool_or(type='art9_special'),
                 bool_or(type='minor_guardian')
            INTO v_processing, v_art9, v_guardian
          FROM core.consent
          WHERE athlete_id = NEW.athlete_id AND withdrawn_at IS NULL;
          IF NOT COALESCE(v_processing,false) OR NOT COALESCE(v_art9,false) THEN
            RAISE EXCEPTION 'Consenso mancante (processing/art9) per athlete %',
              NEW.athlete_id;
          END IF;
          IF v_is_minor AND NOT COALESCE(v_guardian,false) THEN
            RAISE EXCEPTION 'Consenso genitoriale mancante per minore %',
              NEW.athlete_id;
          END IF;
          RETURN NEW;
        END;
        $fn$ LANGUAGE plpgsql
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_enforce_consent
        BEFORE INSERT ON core.questionnaire_response
        FOR EACH ROW EXECUTE FUNCTION core.enforce_consent()
        """
    )

    op.execute(
        "CREATE INDEX ix_consent_valid ON core.consent(athlete_id) "
        "WHERE withdrawn_at IS NULL"
    )
    op.execute(
        "CREATE INDEX ix_token_open ON core.magic_link_token(athlete_id) "
        "WHERE used_at IS NULL"
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_resp_daily ON "
        "core.questionnaire_response(athlete_id, questionnaire_id, session_date) "
        "WHERE session_id IS NULL"
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_resp_session ON "
        "core.questionnaire_response(athlete_id, questionnaire_id, session_id) "
        "WHERE session_id IS NOT NULL"
    )
    op.execute(
        "CREATE INDEX ix_resp_athlete_date ON "
        "core.questionnaire_response(athlete_id, session_date)"
    )
    op.execute(
        "CREATE INDEX ix_session_athlete_date ON "
        "core.wearable_session(athlete_id, session_date)"
    )

    op.execute("GRANT USAGE ON SCHEMA core TO app_role")
    op.execute(
        "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA core TO app_role"
    )
    op.execute("GRANT USAGE ON SCHEMA restricted TO identity_service_role")
    op.execute(
        "GRANT SELECT ON restricted.athlete_identity TO identity_service_role"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS core.ix_session_athlete_date")
    op.execute("DROP INDEX IF EXISTS core.ix_resp_athlete_date")
    op.execute("DROP INDEX IF EXISTS core.uq_resp_session")
    op.execute("DROP INDEX IF EXISTS core.uq_resp_daily")
    op.execute("DROP INDEX IF EXISTS core.ix_token_open")
    op.execute("DROP INDEX IF EXISTS core.ix_consent_valid")

    op.execute(
        "DROP TRIGGER IF EXISTS trg_enforce_consent ON core.questionnaire_response"
    )
    op.execute("DROP FUNCTION IF EXISTS core.enforce_consent()")

    op.drop_table("consent", schema="core")
    op.drop_table("derived_score", schema="core")
    op.drop_table("response_item", schema="core")
    op.drop_table("questionnaire_response", schema="core")
    op.drop_table("magic_link_token", schema="core")
    op.drop_table("question", schema="core")
    op.drop_table("questionnaire", schema="core")
    op.drop_table("wearable_session", schema="core")
    op.drop_table("athlete", schema="core")
    op.drop_table("athlete_identity", schema="restricted")

    op.execute("DROP TYPE IF EXISTS core.readiness")
    op.execute("DROP TYPE IF EXISTS core.channel_type")
    op.execute("DROP TYPE IF EXISTS core.score_code")
    op.execute("DROP TYPE IF EXISTS core.scale_type")
    op.execute("DROP TYPE IF EXISTS core.questionnaire_type")
    op.execute("DROP TYPE IF EXISTS core.consent_type")

    op.execute("DROP SCHEMA IF EXISTS core")
    op.execute("DROP SCHEMA IF EXISTS restricted")
    op.execute("DROP EXTENSION IF EXISTS pgcrypto")
