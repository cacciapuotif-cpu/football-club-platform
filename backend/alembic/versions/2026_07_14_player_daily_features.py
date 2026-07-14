"""player_daily_features view: unified player x day feature store

Joins PlayerMaker session metrics (training_metrics via training_attendance),
real wellness (wellness_data, synthetic excluded) and computed daily metrics
(player_metrics_daily) into one queryable surface for analytics and ML.

Revision ID: 2026_07_14_pdf_view
Revises: 2026_07_14_synth_flag
Create Date: 2026-07-14
"""

from alembic import op

revision = "2026_07_14_pdf_view"
down_revision = "2026_07_14_synth_flag"
branch_labels = None
depends_on = None

VIEW_SQL = """
CREATE OR REPLACE VIEW player_daily_features AS
WITH pm_att AS (
    -- attendance aggregated alone: joining metrics first would fan out minutes/rpe
    SELECT
        ta.player_id,
        ts.session_date::date AS date,
        SUM(ta.minutes) AS session_minutes,
        AVG(ta.rpe_post)::float AS rpe_post
    FROM training_attendance ta
    JOIN training_sessions ts ON ts.id = ta.training_session_id
    GROUP BY ta.player_id, ts.session_date::date
),
pm AS (
    SELECT
        ta.player_id,
        ts.session_date::date AS date,
        SUM(tm.metric_value) FILTER (WHERE tm.metric_key = 'total_distance') AS total_distance,
        MAX(tm.metric_value) FILTER (WHERE tm.metric_key = 'top_speed') AS top_speed,
        SUM(tm.metric_value) FILTER (WHERE tm.metric_key = 'pm_sprint_distance') AS sprint_distance,
        SUM(tm.metric_value) FILTER (WHERE tm.metric_key = 'sprint_count') AS sprint_count,
        SUM(tm.metric_value) FILTER (WHERE tm.metric_key = 'accel_count') AS accel_count,
        SUM(tm.metric_value) FILTER (WHERE tm.metric_key = 'hsr') AS hsr,
        AVG(tm.metric_value) FILTER (WHERE tm.metric_key = 'pm_work_rate') AS work_rate,
        SUM(tm.metric_value) FILTER (WHERE tm.metric_key = 'pm_total_touches') AS total_touches,
        AVG(tm.metric_value) FILTER (WHERE tm.metric_key = 'pm_touches_per_min') AS touches_per_min,
        SUM(tm.metric_value) FILTER (WHERE tm.metric_key = 'pm_touches_left') AS touches_left,
        SUM(tm.metric_value) FILTER (WHERE tm.metric_key = 'pm_touches_right') AS touches_right,
        SUM(tm.metric_value) FILTER (WHERE tm.metric_key = 'pm_releases') AS releases,
        SUM(tm.metric_value) FILTER (WHERE tm.metric_key = 'pm_releases_left') AS releases_left,
        SUM(tm.metric_value) FILTER (WHERE tm.metric_key = 'pm_releases_right') AS releases_right,
        MAX(tm.metric_value) FILTER (WHERE tm.metric_key = 'pm_release_velocity_max') AS release_velocity_max
    FROM training_attendance ta
    JOIN training_sessions ts ON ts.id = ta.training_session_id
    JOIN training_metrics tm
        ON tm.training_attendance_id = ta.id AND tm.validity = 'valid'
    GROUP BY ta.player_id, ts.session_date::date
),
wd AS (
    SELECT
        player_id,
        date,
        AVG(sleep_hours)::float AS sleep_hours,
        AVG(sleep_quality)::float AS sleep_quality,
        AVG(fatigue_rating)::float AS fatigue,
        AVG(stress_rating)::float AS stress,
        AVG(mood_rating)::float AS mood,
        AVG(doms_rating)::float AS doms,
        AVG(hrv_ms)::float AS hrv_ms,
        AVG(srpe)::float AS srpe,
        SUM(training_load)::float AS wellness_training_load
    FROM wellness_data
    WHERE is_synthetic = false
    GROUP BY player_id, date
)
SELECT
    COALESCE(pm_att.player_id, wd.player_id) AS player_id,
    COALESCE(pm_att.date, wd.date) AS date,
    pm_att.session_minutes,
    pm_att.rpe_post,
    CASE
        WHEN pm_att.rpe_post IS NOT NULL AND pm_att.session_minutes IS NOT NULL
        THEN pm_att.rpe_post * pm_att.session_minutes
    END AS session_load,
    pm.total_distance,
    pm.top_speed,
    pm.sprint_distance,
    pm.sprint_count,
    pm.accel_count,
    pm.hsr,
    pm.work_rate,
    pm.total_touches,
    pm.touches_per_min,
    pm.touches_left,
    pm.touches_right,
    CASE
        WHEN COALESCE(pm.touches_left, 0) + COALESCE(pm.touches_right, 0) > 0
        THEN pm.touches_left / (pm.touches_left + pm.touches_right)
    END AS touch_symmetry_left_ratio,
    pm.releases,
    pm.releases_left,
    pm.releases_right,
    CASE
        WHEN COALESCE(pm.releases_left, 0) + COALESCE(pm.releases_right, 0) > 0
        THEN pm.releases_left / (pm.releases_left + pm.releases_right)
    END AS release_symmetry_left_ratio,
    pm.release_velocity_max,
    wd.sleep_hours,
    wd.sleep_quality,
    wd.fatigue,
    wd.stress,
    wd.mood,
    wd.doms,
    wd.hrv_ms,
    wd.srpe,
    wd.wellness_training_load,
    pmd.acwr,
    pmd.monotony,
    pmd.strain,
    pmd.readiness
FROM pm_att
LEFT JOIN pm ON pm.player_id = pm_att.player_id AND pm.date = pm_att.date
FULL OUTER JOIN wd ON wd.player_id = pm_att.player_id AND wd.date = pm_att.date
LEFT JOIN player_metrics_daily pmd
    ON pmd.player_id = COALESCE(pm_att.player_id, wd.player_id)
    AND pmd.date = COALESCE(pm_att.date, wd.date)
"""


def upgrade() -> None:
    op.execute(VIEW_SQL)


def downgrade() -> None:
    op.execute("DROP VIEW IF EXISTS player_daily_features")
