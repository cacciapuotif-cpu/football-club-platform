"""Replace test questionnaire definitions with the two production instruments.

Revision ID: 0009_seed_real_questionnaires
Revises: 0008_external_load_forecast
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0009_seed_real_questionnaires"
down_revision: str | None = "0008_external_load_forecast"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # The legacy catalog is not an alternate source of truth. Refuse to remove
    # any non-canonical definition once it has collected answers, then reduce
    # the empty catalog to the exact two production instruments below.
    op.execute(
        """
        DO $$
        BEGIN
          IF EXISTS (
            SELECT 1
            FROM core.questionnaire AS questionnaire
            JOIN core.questionnaire_response AS response
              ON response.questionnaire_id = questionnaire.id
            WHERE (questionnaire.code, questionnaire.version) NOT IN (
              ('daily_wellness', 'v1'), ('srpe', 'v1')
            )
          ) THEN
            RAISE EXCEPTION
              'non-canonical questionnaire has responses; refusing catalog cleanup';
          END IF;
        END
        $$
        """
    )

    op.execute(
        """
        DELETE FROM core.questionnaire AS questionnaire
        WHERE (questionnaire.code, questionnaire.version) NOT IN (
          ('daily_wellness', 'v1'), ('srpe', 'v1')
        )
        """
    )

    # A definition cannot be replaced underneath collected raw responses.
    # Production was verified empty before this migration was introduced; the
    # guard keeps future deployments fail-closed if that assumption changes.
    op.execute(
        """
        DO $$
        BEGIN
          IF EXISTS (
            SELECT 1
            FROM core.questionnaire AS questionnaire
            JOIN core.questionnaire_response AS response
              ON response.questionnaire_id = questionnaire.id
            WHERE questionnaire.code IN ('daily_wellness', 'srpe')
              AND questionnaire.version = 'v1'
          ) THEN
            RAISE EXCEPTION
              'canonical questionnaire v1 has responses; refusing definition replacement';
          END IF;
        END
        $$
        """
    )

    op.execute(
        """
        INSERT INTO core.questionnaire (code, name, type, version, is_active)
        VALUES
          ('daily_wellness', 'Wellness giornaliero',
           'daily_wellness'::core.questionnaire_type, 'v1', true),
          ('srpe', 'sRPE post-sessione',
           'srpe'::core.questionnaire_type, 'v1', true)
        ON CONFLICT (code, version) DO UPDATE
        SET name = EXCLUDED.name,
            type = EXCLUDED.type,
            is_active = true
        """
    )

    op.execute(
        """
        DELETE FROM core.question AS question
        USING core.questionnaire AS questionnaire
        WHERE question.questionnaire_id = questionnaire.id
          AND questionnaire.code IN ('daily_wellness', 'srpe')
          AND questionnaire.version = 'v1'
        """
    )

    op.execute(
        """
        INSERT INTO core.question
          (questionnaire_id, code, text, scale, min, max,
           reverse_scored, instrument_ref, ord)
        SELECT questionnaire.id, seed.code, seed.text,
               seed.scale::core.scale_type, seed.min, seed.max,
               seed.reverse_scored, NULL, seed.ord
        FROM core.questionnaire AS questionnaire
        JOIN (
          VALUES
            ('daily_wellness', 'sleep_quality',
             'Come valuti la qualità del sonno dell’ultima notte?',
             'likert5', 1, 5, false, 1),
            ('daily_wellness', 'fatigue',
             'Quanto ti senti affaticato oggi?',
             'likert5', 1, 5, true, 2),
            ('daily_wellness', 'muscle_soreness',
             'Quanto indolenzimento muscolare senti oggi?',
             'likert5', 1, 5, true, 3),
            ('daily_wellness', 'stress',
             'Quanto stress percepisci oggi?',
             'likert5', 1, 5, true, 4),
            ('daily_wellness', 'mood',
             'Come valuti il tuo umore oggi?',
             'likert5', 1, 5, false, 5),
            ('srpe', 'rpe',
             'Quanto è stata impegnativa? Scegli 0 (per nulla)–10 (massima intensità).',
             'cr10', 0, 10, false, 1)
        ) AS seed(questionnaire_code, code, text, scale, min, max,
                  reverse_scored, ord)
          ON questionnaire.code = seed.questionnaire_code
         AND questionnaire.version = 'v1'
        """
    )


def downgrade() -> None:
    # Never cascade-delete collected answers during a rollback. Seeded
    # definitions are removed only while still unused.
    op.execute(
        """
        DELETE FROM core.questionnaire AS questionnaire
        WHERE questionnaire.code IN ('daily_wellness', 'srpe')
          AND questionnaire.version = 'v1'
          AND NOT EXISTS (
            SELECT 1
            FROM core.questionnaire_response AS response
            WHERE response.questionnaire_id = questionnaire.id
          )
        """
    )
