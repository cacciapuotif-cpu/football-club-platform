"""Treat the current 18-year birth cohort conservatively as minors.

Revision ID: 0003_conservative_minor_boundary
Revises: 0002_audit_dispatch_logs
Create Date: 2026-08-08
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0003_conservative_minor_boundary"
down_revision: str | None = "0002_audit_dispatch_logs"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _replace_enforce_consent(*, conservative_boundary: bool) -> None:
    minor_operator = ">=" if conservative_boundary else ">"
    op.execute(
        f"""
        CREATE OR REPLACE FUNCTION core.enforce_consent() RETURNS trigger AS $fn$
        DECLARE
          v_is_minor   boolean;
          v_processing boolean;
          v_art9       boolean;
          v_guardian   boolean;
        BEGIN
          SELECT (birth_year {minor_operator} extract(year from now())::int - 18)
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


def upgrade() -> None:
    _replace_enforce_consent(conservative_boundary=True)


def downgrade() -> None:
    _replace_enforce_consent(conservative_boundary=False)
