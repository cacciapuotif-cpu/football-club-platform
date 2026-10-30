-- One-time cleanup for the obsolete platform questionnaire tables.
-- Canonical definitions live exclusively in nextgoal-questionnaires/core.*.
-- This script is intentionally fail-closed if any legacy definition has a
-- response. The live legacy schema has NO ACTION foreign keys, so unused
-- links/items are removed explicitly before their parent definitions.

BEGIN;

DO $$
BEGIN
  IF EXISTS (
    SELECT 1
    FROM questionnaires AS questionnaire
    JOIN questionnaire_responses AS response
      ON response.questionnaire_id = questionnaire.id
  ) THEN
    RAISE EXCEPTION
      'legacy platform questionnaire has responses; refusing catalog cleanup';
  END IF;
END
$$;

DELETE FROM questionnaire_links;
DELETE FROM questionnaire_items;
DELETE FROM questionnaires;

COMMIT;
