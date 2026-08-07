# 01 - Inventario Completo

Generato da analisi statica locale del repo. Le righe `ref` puntano al sorgente verificato.

## Albero repo a 2 livelli

| path | files | bytes |
| --- | --- | --- |
| . | 799 | 82356819 |
| .claude | 1 | 1271 |
| .github | 2 | 12678 |
| .github/workflows | 2 | 12678 |
| alembic | 3 | 5858 |
| alembic/versions | 1 | 2666 |
| assets | 1 | 617 |
| assets/templates | 1 | 617 |
| audit | 1 | 15342 |
| backend | 430 | 34497965 |
| backend/.pytest_cache | 6 | 3488 |
| backend/alembic | 14 | 148539 |
| backend/app | 156 | 4569784 |
| backend/htmlcov | 143 | 10523041 |
| backend/imports | 7 | 18553617 |
| backend/jobs | 2 | 2697 |
| backend/ml | 5 | 2281 |
| backend/models | 3 | 29274 |
| backend/scripts | 28 | 223825 |
| backend/seeds | 21 | 117554 |
| backend/storage | 0 | 0 |
| backend/tests | 21 | 143162 |
| db_migration | 4 | 25988385 |
| dbt | 14 | 8697 |
| dbt/models | 11 | 7854 |
| docker | 1 | 772 |
| docker/backup | 1 | 772 |
| docs | 63 | 341711 |
| docs/api | 3 | 35251 |
| docs/architecture | 3 | 22857 |
| docs/data | 11 | 22042 |
| docs/development | 3 | 31168 |
| docs/integrations | 1 | 1492 |
| docs/medical | 1 | 2559 |
| docs/ml | 2 | 6944 |
| docs/mobile | 3 | 15622 |
| docs/operations | 2 | 28608 |
| docs/privacy | 7 | 6529 |
| docs/product | 2 | 5408 |
| docs/release | 1 | 2606 |
| docs/reports | 5 | 59013 |
| docs/science | 2 | 6574 |
| docs/security | 1 | 3075 |
| docs/ux | 1 | 3468 |
| docs/video | 2 | 3358 |
| frontend | 129 | 1222800 |
| frontend/app | 49 | 585940 |
| frontend/components | 34 | 173630 |
| frontend/lib | 18 | 42029 |
| frontend/public | 1 | 52 |
| frontend/src | 2 | 2159 |
| frontend/tests | 4 | 19855 |
| frontend/types | 11 | 17271 |
| great_expectations | 5 | 4397 |
| great_expectations/checkpoints | 2 | 670 |
| great_expectations/expectations | 2 | 2055 |
| imports | 7 | 18553617 |
| imports/playermaker | 7 | 18553617 |
| infra | 16 | 52385 |
| infra/grafana-alerts | 3 | 8760 |
| infra/grafana-dashboards | 3 | 11045 |
| infra/haproxy | 1 | 2129 |
| infra/mlflow | 1 | 229 |
| infra/nginx | 1 | 5176 |
| infra/postgres | 1 | 1796 |
| ml | 4 | 18843 |
| ml/models | 1 | 0 |
| mobile | 36 | 458627 |
| mobile/.expo | 3 | 804 |
| mobile/app | 13 | 71826 |
| mobile/src | 11 | 50835 |
| scripts | 25 | 232312 |
| tests | 14 | 46659 |
| tests/k6 | 9 | 28120 |

## Backend - endpoint FastAPI

Prefisso API ricavato da `backend/app/main.py:296-371`. `auth=yes` include dipendenza globale o `Depends(get_current_user)` nel singolo endpoint; `no/public-token` indica endpoint pubblico con token nel path.

| router | method | path | auth | validated | ref |
| --- | --- | --- | --- | --- | --- |
| main | GET | / | no | n/a | backend/app/main.py:380 |
| advanced_analytics | POST | /api/v1/advanced-analytics/ml/ingest | yes | yes | backend/app/routers/advanced_analytics.py:740 |
| advanced_analytics | GET | /api/v1/advanced-analytics/ml/player/{player_id}/predictions | yes | yes | backend/app/routers/advanced_analytics.py:674 |
| advanced_analytics | GET | /api/v1/advanced-analytics/ml/player/{player_id}/summary | yes | yes | backend/app/routers/advanced_analytics.py:622 |
| advanced_analytics | POST | /api/v1/advanced-analytics/ml/retrain | yes | yes | backend/app/routers/advanced_analytics.py:728 |
| advanced_analytics | GET | /api/v1/advanced-analytics/players/{player_id}/analysis | yes | yes | backend/app/routers/advanced_analytics.py:128 |
| advanced_analytics | GET | /api/v1/advanced-analytics/players/{player_id}/trend | yes | yes | backend/app/routers/advanced_analytics.py:367 |
| advanced_analytics | GET | /api/v1/advanced-analytics/scouting/teams/{team_id}/recommendations | yes | yes | backend/app/routers/advanced_analytics.py:226 |
| advanced_analytics | GET | /api/v1/advanced-analytics/teams/{team_id}/analysis | yes | yes | backend/app/routers/advanced_analytics.py:285 |
| alerts | DELETE | /api/v1/alerts/channels/{channel_id} | yes | partial/no-response-model | backend/app/routers/alerts.py:686 |
| alerts | PATCH | /api/v1/alerts/channels/{channel_id}/toggle | yes | yes | backend/app/routers/alerts.py:718 |
| alerts | GET | /api/v1/alerts/channels/{player_id} | yes | yes | backend/app/routers/alerts.py:573 |
| alerts | POST | /api/v1/alerts/channels/{player_id} | yes | yes | backend/app/routers/alerts.py:619 |
| alerts | POST | /api/v1/alerts/generate | yes | partial/no-response-model | backend/app/routers/alerts.py:300 |
| alerts | GET | /api/v1/alerts/history/{player_id} | yes | yes | backend/app/routers/alerts.py:440 |
| alerts | GET | /api/v1/alerts/player/{player_id} | yes | yes | backend/app/routers/alerts.py:126 |
| alerts | GET | /api/v1/alerts/preferences/{player_id} | yes | yes | backend/app/routers/alerts.py:326 |
| alerts | POST | /api/v1/alerts/preferences/{player_id} | yes | yes | backend/app/routers/alerts.py:378 |
| alerts | POST | /api/v1/alerts/push/subscribe | yes | partial/no-response-model | backend/app/routers/alerts.py:762 |
| alerts | POST | /api/v1/alerts/push/unsubscribe | yes | partial/no-response-model | backend/app/routers/alerts.py:840 |
| alerts | POST | /api/v1/alerts/test-notification | yes | partial/no-response-model | backend/app/routers/alerts.py:490 |
| alerts | GET | /api/v1/alerts/today | yes | yes | backend/app/routers/alerts.py:190 |
| alerts | PATCH | /api/v1/alerts/{alert_id}/resolve | yes | partial/no-response-model | backend/app/routers/alerts.py:263 |
| ml_analytics | GET | /api/v1/analytics/health | yes | partial/no-response-model | backend/app/routers/ml_analytics.py:101 |
| ml_analytics | POST | /api/v1/analytics/ingest | yes | partial/no-response-model | backend/app/routers/ml_analytics.py:95 |
| ml_analytics | GET | /api/v1/analytics/player/{player_id}/predictions | yes | partial/no-response-model | backend/app/routers/ml_analytics.py:59 |
| ml_analytics | GET | /api/v1/analytics/player/{player_id}/summary | yes | yes | backend/app/routers/ml_analytics.py:17 |
| ml_analytics | GET | /api/v1/analytics/players | yes | partial/no-response-model | backend/app/routers/ml_analytics.py:107 |
| analytics | GET | /api/v1/analytics/players/{player_id}/evolution-index | yes | partial/no-response-model | backend/app/routers/analytics.py:405 |
| analytics | GET | /api/v1/analytics/players/{player_id}/injury-risk | yes | partial/no-response-model | backend/app/routers/analytics.py:325 |
| analytics | GET | /api/v1/analytics/players/{player_id}/physical-evolution | yes | partial/no-response-model | backend/app/routers/analytics.py:170 |
| analytics | GET | /api/v1/analytics/players/{player_id}/summary | yes | partial/no-response-model | backend/app/routers/analytics.py:228 |
| analytics | GET | /api/v1/analytics/players/{player_id}/training-load | yes | partial/no-response-model | backend/app/routers/analytics.py:86 |
| analytics | GET | /api/v1/analytics/players/{player_id}/wellness-trends | yes | partial/no-response-model | backend/app/routers/analytics.py:23 |
| ml_analytics | POST | /api/v1/analytics/retrain | yes | partial/no-response-model | backend/app/routers/ml_analytics.py:89 |
| auth | POST | /api/v1/auth/login | no | yes | backend/app/routers/auth.py:94 |
| auth | GET | /api/v1/auth/me | yes | partial/no-response-model | backend/app/routers/auth.py:111 |
| auth | POST | /api/v1/auth/refresh | no | yes | backend/app/routers/auth.py:123 |
| auth | POST | /api/v1/auth/signup | no | yes | backend/app/routers/auth.py:55 |
| data_ingestion | POST | /api/v1/data-ingestion/csv | yes | partial/file-form | backend/app/routers/data_ingestion.py:35 |
| data_ingestion | GET | /api/v1/data-ingestion/jobs | yes | yes | backend/app/routers/data_ingestion.py:109 |
| data_ingestion | GET | /api/v1/data-ingestion/jobs/{job_id} | yes | yes | backend/app/routers/data_ingestion.py:149 |
| data_ingestion | POST | /api/v1/data-ingestion/playermaker | yes | partial/file-form | backend/app/routers/data_ingestion.py:202 |
| matches | GET | /api/v1/matches | yes | yes | backend/app/routers/matches.py:43 |
| matches | POST | /api/v1/matches | yes | yes | backend/app/routers/matches.py:152 |
| matches | POST | /api/v1/matches/attendance | yes | yes | backend/app/routers/matches.py:363 |
| matches | DELETE | /api/v1/matches/attendance/{attendance_id} | yes | partial/no-response-model | backend/app/routers/matches.py:487 |
| matches | PUT | /api/v1/matches/attendance/{attendance_id} | yes | yes | backend/app/routers/matches.py:441 |
| matches | GET | /api/v1/matches/teams/{team_id}/stats | yes | yes | backend/app/routers/matches.py:605 |
| matches | DELETE | /api/v1/matches/{match_id} | yes | partial/no-response-model | backend/app/routers/matches.py:261 |
| matches | GET | /api/v1/matches/{match_id} | yes | yes | backend/app/routers/matches.py:120 |
| matches | PUT | /api/v1/matches/{match_id} | yes | yes | backend/app/routers/matches.py:201 |
| matches | GET | /api/v1/matches/{match_id}/attendance | yes | yes | backend/app/routers/matches.py:308 |
| matches | GET | /api/v1/matches/{match_id}/stats | yes | yes | backend/app/routers/matches.py:532 |
| metrics | GET | /api/v1/metrics/player/{player_id}/latest | yes | yes | backend/app/routers/metrics.py:83 |
| metrics | GET | /api/v1/metrics/player/{player_id}/summary | yes | yes | backend/app/routers/metrics.py:27 |
| metrics | POST | /api/v1/metrics/recalculate | yes | partial/no-response-model | backend/app/routers/metrics.py:128 |
| ml_reports | GET | /api/v1/ml/explain/feature-importance | yes | yes | backend/app/routers/ml_reports.py:406 |
| ml_reports | GET | /api/v1/ml/health | yes | partial/no-response-model | backend/app/routers/ml_reports.py:426 |
| ml_predict | GET | /api/v1/ml/predict/health | yes | partial/no-response-model | backend/app/routers/ml_predict.py:133 |
| ml_reports | GET | /api/v1/ml/predict/injury-risk/{player_id} | yes | yes | backend/app/routers/ml_reports.py:187 |
| ml_reports | GET | /api/v1/ml/predict/performance/{player_id} | yes | yes | backend/app/routers/ml_reports.py:101 |
| ml_predict | POST | /api/v1/ml/predict_frame | yes | partial/file-form | backend/app/routers/ml_predict.py:36 |
| ml_readiness | POST | /api/v1/ml/readiness/predict | yes | yes | backend/app/routers/ml_readiness.py:48 |
| ml_readiness | GET | /api/v1/ml/readiness/{player_id} | yes | yes | backend/app/routers/ml_readiness.py:67 |
| ml_reports | GET | /api/v1/ml/report/{player_id} | yes | yes | backend/app/routers/ml_reports.py:272 |
| ml_wellness | POST | /api/v1/ml/wellness/batch | yes | yes | backend/app/routers/ml_wellness.py:210 |
| ml_wellness | GET | /api/v1/ml/wellness/history/{player_id} | yes | yes | backend/app/routers/ml_wellness.py:174 |
| ml_wellness | GET | /api/v1/ml/wellness/status | yes | yes | backend/app/routers/ml_wellness.py:81 |
| ml_wellness | GET | /api/v1/ml/wellness/{player_id} | yes | yes | backend/app/routers/ml_wellness.py:107 |
| mobile | GET | /api/v1/mobile/alerts | yes | yes | backend/app/routers/mobile.py:799 |
| mobile | POST | /api/v1/mobile/auth/login | no | yes | backend/app/routers/mobile.py:435 |
| mobile | POST | /api/v1/mobile/auth/refresh | no | yes | backend/app/routers/mobile.py:413 |
| mobile | POST | /api/v1/mobile/checkins/wellness | yes | yes | backend/app/routers/mobile.py:940 |
| mobile | GET | /api/v1/mobile/dashboard | yes | yes | backend/app/routers/mobile.py:475 |
| mobile | GET | /api/v1/mobile/me | yes | yes | backend/app/routers/mobile.py:453 |
| mobile | GET | /api/v1/mobile/players | yes | yes | backend/app/routers/mobile.py:563 |
| mobile | GET | /api/v1/mobile/players/{player_id} | yes | yes | backend/app/routers/mobile.py:612 |
| mobile | GET | /api/v1/mobile/players/{player_id}/ml-insight | yes | yes | backend/app/routers/mobile.py:761 |
| mobile | GET | /api/v1/mobile/players/{player_id}/trend | yes | yes | backend/app/routers/mobile.py:709 |
| mobile | GET | /api/v1/mobile/teams | yes | yes | backend/app/routers/mobile.py:848 |
| mobile | GET | /api/v1/mobile/teams/{team_id} | yes | yes | backend/app/routers/mobile.py:892 |
| performance | GET | /api/v1/performance/health | yes | yes | backend/app/routers/performance.py:167 |
| performance | POST | /api/v1/performance/health | yes | yes | backend/app/routers/performance.py:153 |
| performance | GET | /api/v1/performance/psychological | yes | yes | backend/app/routers/performance.py:131 |
| performance | POST | /api/v1/performance/psychological | yes | yes | backend/app/routers/performance.py:117 |
| performance | GET | /api/v1/performance/tactical | yes | yes | backend/app/routers/performance.py:97 |
| performance | POST | /api/v1/performance/tactical | yes | yes | backend/app/routers/performance.py:83 |
| performance | GET | /api/v1/performance/technical | yes | yes | backend/app/routers/performance.py:63 |
| performance | POST | /api/v1/performance/technical | yes | yes | backend/app/routers/performance.py:40 |
| plans | GET | /api/v1/plans | yes | yes | backend/app/routers/plans.py:45 |
| plans | POST | /api/v1/plans | yes | yes | backend/app/routers/plans.py:169 |
| plans | POST | /api/v1/plans/adherence | yes | yes | backend/app/routers/plans.py:524 |
| plans | POST | /api/v1/plans/generate | yes | yes | backend/app/routers/plans.py:595 |
| plans | POST | /api/v1/plans/tasks | yes | yes | backend/app/routers/plans.py:381 |
| plans | DELETE | /api/v1/plans/tasks/{task_id} | yes | partial/no-response-model | backend/app/routers/plans.py:479 |
| plans | PUT | /api/v1/plans/tasks/{task_id} | yes | yes | backend/app/routers/plans.py:433 |
| plans | DELETE | /api/v1/plans/{plan_id} | yes | partial/no-response-model | backend/app/routers/plans.py:280 |
| plans | GET | /api/v1/plans/{plan_id} | yes | yes | backend/app/routers/plans.py:114 |
| plans | PUT | /api/v1/plans/{plan_id} | yes | yes | backend/app/routers/plans.py:227 |
| plans | GET | /api/v1/plans/{plan_id}/adherence | yes | yes | backend/app/routers/plans.py:674 |
| plans | GET | /api/v1/plans/{plan_id}/tasks | yes | yes | backend/app/routers/plans.py:327 |
| players | GET | /api/v1/players | yes | yes | backend/app/routers/players.py:72 |
| players | POST | /api/v1/players | yes | yes | backend/app/routers/players.py:43 |
| players | DELETE | /api/v1/players/{player_id} | yes | partial/no-response-model | backend/app/routers/players.py:172 |
| players | GET | /api/v1/players/{player_id} | yes | yes | backend/app/routers/players.py:101 |
| players | PATCH | /api/v1/players/{player_id} | yes | yes | backend/app/routers/players.py:126 |
| progress | GET | /api/v1/players/{player_id}/alerts | yes | yes | backend/app/routers/progress.py:1263 |
| progress | GET | /api/v1/players/{player_id}/match-metrics | yes | yes | backend/app/routers/progress.py:948 |
| progress | GET | /api/v1/players/{player_id}/match-summary | yes | yes | backend/app/routers/progress.py:1010 |
| players | GET | /api/v1/players/{player_id}/metrics | yes | yes | backend/app/routers/players.py:483 |
| players | POST | /api/v1/players/{player_id}/metrics | yes | partial/no-response-model | backend/app/routers/players.py:599 |
| progress | GET | /api/v1/players/{player_id}/overview | yes | yes | backend/app/routers/progress.py:599 |
| players | GET | /api/v1/players/{player_id}/profile | yes | yes | backend/app/routers/players.py:240 |
| players | PUT | /api/v1/players/{player_id}/profile | yes | yes | backend/app/routers/players.py:299 |
| progress | GET | /api/v1/players/{player_id}/progress | yes | yes | backend/app/routers/progress.py:213 |
| progress | GET | /api/v1/players/{player_id}/readiness | yes | yes | backend/app/routers/progress.py:1131 |
| players | GET | /api/v1/players/{player_id}/report | yes | yes | backend/app/routers/players.py:665 |
| players | GET | /api/v1/players/{player_id}/sessions | yes | yes | backend/app/routers/players.py:201 |
| progress | GET | /api/v1/players/{player_id}/training-load | yes | yes | backend/app/routers/progress.py:468 |
| progress | GET | /api/v1/players/{player_id}/training-metrics | yes | yes | backend/app/routers/progress.py:919 |
| players | POST | /api/v1/players/{player_id}/weight | yes | yes | backend/app/routers/players.py:368 |
| players | GET | /api/v1/players/{player_id}/weights | yes | yes | backend/app/routers/players.py:431 |
| predictions | GET | /api/v1/predictions/{player_id} | yes | yes | backend/app/routers/predictions.py:36 |
| predictions | GET | /api/v1/predictions/{player_id}/features | yes | yes | backend/app/routers/predictions.py:97 |
| prescriptions | GET | /api/v1/prescriptions/{player_id} | yes | yes | backend/app/routers/prescriptions.py:33 |
| progress_ml | GET | /api/v1/progress-ml/players/{player_id}/performance-trends | yes | yes | backend/app/routers/progress_ml.py:272 |
| progress_ml | POST | /api/v1/progress-ml/players/{player_id}/predict-risk | yes | yes | backend/app/routers/progress_ml.py:49 |
| questionnaires | GET | /api/v1/questionnaires | yes | yes | backend/app/routers/questionnaires.py:86 |
| questionnaires | POST | /api/v1/questionnaires | yes | yes | backend/app/routers/questionnaires.py:50 |
| questionnaires | POST | /api/v1/questionnaires/links | yes | yes | backend/app/routers/questionnaires.py:206 |
| questionnaires | GET | /api/v1/questionnaires/public/{token} | no/public-token | yes | backend/app/routers/questionnaires.py:260 |
| questionnaires | POST | /api/v1/questionnaires/public/{token}/submit | no/public-token | yes | backend/app/routers/questionnaires.py:296 |
| questionnaires | GET | /api/v1/questionnaires/{questionnaire_id} | yes | yes | backend/app/routers/questionnaires.py:113 |
| questionnaires | PATCH | /api/v1/questionnaires/{questionnaire_id} | yes | yes | backend/app/routers/questionnaires.py:149 |
| quick_input | POST | /api/v1/quick/bulk | yes | yes | backend/app/routers/quick_input.py:441 |
| quick_input | POST | /api/v1/quick/injury | yes | yes | backend/app/routers/quick_input.py:271 |
| quick_input | POST | /api/v1/quick/match-feedback | yes | yes | backend/app/routers/quick_input.py:348 |
| quick_input | POST | /api/v1/quick/training | yes | yes | backend/app/routers/quick_input.py:212 |
| quick_input | POST | /api/v1/quick/wellness | yes | yes | backend/app/routers/quick_input.py:140 |
| reports | GET | /api/v1/reports | yes | yes | backend/app/routers/reports.py:53 |
| reports | POST | /api/v1/reports/generate/player | yes | yes | backend/app/routers/reports.py:254 |
| reports | POST | /api/v1/reports/generate/staff-weekly | yes | yes | backend/app/routers/reports.py:417 |
| reports | POST | /api/v1/reports/generate/team | yes | yes | backend/app/routers/reports.py:336 |
| reports | DELETE | /api/v1/reports/{report_id} | yes | partial/no-response-model | backend/app/routers/reports.py:201 |
| reports | GET | /api/v1/reports/{report_id} | yes | yes | backend/app/routers/reports.py:118 |
| reports | GET | /api/v1/reports/{report_id}/download | yes | partial/no-response-model | backend/app/routers/reports.py:150 |
| sessions | GET | /api/v1/sessions | yes | yes | backend/app/routers/sessions.py:136 |
| sessions | POST | /api/v1/sessions | yes | yes | backend/app/routers/sessions.py:86 |
| sessions | GET | /api/v1/sessions/{session_id} | yes | yes | backend/app/routers/sessions.py:199 |
| sessions | PATCH | /api/v1/sessions/{session_id} | yes | yes | backend/app/routers/sessions.py:231 |
| sessions | GET | /api/v1/sessions/{session_id}/wellness_snapshot | yes | yes | backend/app/routers/sessions.py:270 |
| sync | GET | /api/v1/sync/daily-stats | yes | partial/no-response-model | backend/app/routers/sync.py:91 |
| sync | GET | /api/v1/sync/failures | yes | partial/no-response-model | backend/app/routers/sync.py:151 |
| sync | GET | /api/v1/sync/health | yes | partial/no-response-model | backend/app/routers/sync.py:175 |
| sync | GET | /api/v1/sync/metrics | yes | partial/no-response-model | backend/app/routers/sync.py:22 |
| sync | GET | /api/v1/sync/rates | yes | partial/no-response-model | backend/app/routers/sync.py:61 |
| sync | GET | /api/v1/sync/recent-operations | yes | partial/no-response-model | backend/app/routers/sync.py:117 |
| teams | GET | /api/v1/teams | yes | yes | backend/app/routers/teams.py:89 |
| teams | POST | /api/v1/teams | yes | yes | backend/app/routers/teams.py:200 |
| teams | GET | /api/v1/teams/seasons | yes | yes | backend/app/routers/teams.py:484 |
| teams | POST | /api/v1/teams/seasons | yes | yes | backend/app/routers/teams.py:530 |
| teams | PUT | /api/v1/teams/seasons/{season_id} | yes | yes | backend/app/routers/teams.py:578 |
| teams | DELETE | /api/v1/teams/{team_id} | yes | partial/no-response-model | backend/app/routers/teams.py:291 |
| teams | GET | /api/v1/teams/{team_id} | yes | yes | backend/app/routers/teams.py:166 |
| teams | PUT | /api/v1/teams/{team_id} | yes | yes | backend/app/routers/teams.py:245 |
| teams | GET | /api/v1/teams/{team_id}/players | yes | yes | backend/app/routers/teams.py:348 |
| teams | GET | /api/v1/teams/{team_id}/stats | yes | yes | backend/app/routers/teams.py:391 |
| advanced_tracking | GET | /api/v1/tracking/goals | yes | yes | backend/app/routers/advanced_tracking.py:181 |
| advanced_tracking | POST | /api/v1/tracking/goals | yes | yes | backend/app/routers/advanced_tracking.py:149 |
| advanced_tracking | GET | /api/v1/tracking/goals/{goal_id} | yes | yes | backend/app/routers/advanced_tracking.py:208 |
| advanced_tracking | PATCH | /api/v1/tracking/goals/{goal_id} | yes | yes | backend/app/routers/advanced_tracking.py:229 |
| advanced_tracking | GET | /api/v1/tracking/insights | yes | yes | backend/app/routers/advanced_tracking.py:486 |
| advanced_tracking | POST | /api/v1/tracking/insights | yes | yes | backend/app/routers/advanced_tracking.py:472 |
| advanced_tracking | DELETE | /api/v1/tracking/insights/{insight_id} | yes | partial/no-response-model | backend/app/routers/advanced_tracking.py:572 |
| advanced_tracking | GET | /api/v1/tracking/insights/{insight_id} | yes | yes | backend/app/routers/advanced_tracking.py:522 |
| advanced_tracking | PATCH | /api/v1/tracking/insights/{insight_id} | yes | yes | backend/app/routers/advanced_tracking.py:543 |
| advanced_tracking | GET | /api/v1/tracking/match-stats | yes | yes | backend/app/routers/advanced_tracking.py:290 |
| advanced_tracking | POST | /api/v1/tracking/match-stats | yes | yes | backend/app/routers/advanced_tracking.py:265 |
| advanced_tracking | GET | /api/v1/tracking/match-stats/{stats_id} | yes | yes | backend/app/routers/advanced_tracking.py:314 |
| advanced_tracking | PATCH | /api/v1/tracking/match-stats/{stats_id} | yes | yes | backend/app/routers/advanced_tracking.py:335 |
| advanced_tracking | GET | /api/v1/tracking/readiness | yes | yes | backend/app/routers/advanced_tracking.py:392 |
| advanced_tracking | POST | /api/v1/tracking/readiness | yes | yes | backend/app/routers/advanced_tracking.py:367 |
| advanced_tracking | GET | /api/v1/tracking/readiness/{readiness_id} | yes | yes | backend/app/routers/advanced_tracking.py:419 |
| advanced_tracking | PATCH | /api/v1/tracking/readiness/{readiness_id} | yes | yes | backend/app/routers/advanced_tracking.py:440 |
| advanced_tracking | GET | /api/v1/tracking/snapshots | yes | yes | backend/app/routers/advanced_tracking.py:72 |
| advanced_tracking | POST | /api/v1/tracking/snapshots | yes | yes | backend/app/routers/advanced_tracking.py:47 |
| advanced_tracking | GET | /api/v1/tracking/snapshots/{snapshot_id} | yes | yes | backend/app/routers/advanced_tracking.py:96 |
| advanced_tracking | PATCH | /api/v1/tracking/snapshots/{snapshot_id} | yes | yes | backend/app/routers/advanced_tracking.py:117 |
| training | GET | /api/v1/training/players/{player_id}/weekly-load | yes | yes | backend/app/routers/training.py:111 |
| training | POST | /api/v1/training/rpe | yes | yes | backend/app/routers/training.py:37 |
| training | POST | /api/v1/training/sessions/{session_id}/attendance:batch-upsert | yes | yes | backend/app/routers/training.py:217 |
| video_analysis | GET | /api/v1/video-analysis/players/{player_id}/clips | yes | yes | backend/app/routers/video_analysis.py:502 |
| video_analysis | GET | /api/v1/video-analysis/videos | yes | yes | backend/app/routers/video_analysis.py:69 |
| video_analysis | POST | /api/v1/video-analysis/videos | yes | yes | backend/app/routers/video_analysis.py:47 |
| video_analysis | GET | /api/v1/video-analysis/videos/{video_id} | yes | yes | backend/app/routers/video_analysis.py:118 |
| video_analysis | GET | /api/v1/video-analysis/videos/{video_id}/clips | yes | yes | backend/app/routers/video_analysis.py:459 |
| video_analysis | POST | /api/v1/video-analysis/videos/{video_id}/clips | yes | yes | backend/app/routers/video_analysis.py:354 |
| video_analysis | GET | /api/v1/video-analysis/videos/{video_id}/events | yes | yes | backend/app/routers/video_analysis.py:310 |
| video_analysis | POST | /api/v1/video-analysis/videos/{video_id}/events | yes | yes | backend/app/routers/video_analysis.py:277 |
| video_analysis | GET | /api/v1/video-analysis/videos/{video_id}/heatmap | yes | yes | backend/app/routers/video_analysis.py:197 |
| video_analysis | GET | /api/v1/video-analysis/videos/{video_id}/tracking | yes | yes | backend/app/routers/video_analysis.py:146 |
| wellness | GET | /api/v1/wellness | yes | yes | backend/app/routers/wellness.py:126 |
| wellness | POST | /api/v1/wellness | yes | yes | backend/app/routers/wellness.py:162 |
| wellness | POST | /api/v1/wellness/alerts/{alert_id}/ack | yes | partial/no-response-model | backend/app/routers/wellness.py:731 |
| wellness | GET | /api/v1/wellness/athletes/{athlete_id}/context | yes | yes | backend/app/routers/wellness.py:478 |
| wellness | GET | /api/v1/wellness/athletes/{athlete_id}/readiness | yes | yes | backend/app/routers/wellness.py:414 |
| wellness | GET | /api/v1/wellness/policies | yes | yes | backend/app/routers/wellness.py:644 |
| wellness | POST | /api/v1/wellness/policies | yes | yes | backend/app/routers/wellness.py:620 |
| wellness | DELETE | /api/v1/wellness/policies/{policy_id} | yes | partial/no-response-model | backend/app/routers/wellness.py:709 |
| wellness | GET | /api/v1/wellness/policies/{policy_id} | yes | yes | backend/app/routers/wellness.py:660 |
| wellness | PATCH | /api/v1/wellness/policies/{policy_id} | yes | yes | backend/app/routers/wellness.py:680 |
| wellness | GET | /api/v1/wellness/teams/{team_id}/heatmap | yes | yes | backend/app/routers/wellness.py:214 |
| wellness | GET | /api/v1/wellness/{entry_id} | yes | yes | backend/app/routers/wellness.py:341 |
| wellness | PATCH | /api/v1/wellness/{entry_id} | yes | yes | backend/app/routers/wellness.py:361 |
| youth_ml | GET | /api/v1/youth-ml/model-status | yes | partial/no-response-model | backend/app/ml/api/endpoints.py:151 |
| youth_ml | GET | /api/v1/youth-ml/player-insights/{player_id} | yes | partial/no-response-model | backend/app/ml/api/endpoints.py:69 |
| youth_ml | POST | /api/v1/youth-ml/predict-performance/{player_id} | yes | partial/no-response-model | backend/app/ml/api/endpoints.py:28 |
| youth_ml | POST | /api/v1/youth-ml/train-model | yes | partial/no-response-model | backend/app/ml/api/endpoints.py:124 |
| main | GET | /healthz | no | n/a | backend/app/main.py:156 |
| main | GET | /metrics | no | n/a | backend/app/main.py:240 |
| ml_progress | GET | /ml/model-card | no | yes | backend/app/routers/ml_progress.py:202 |
| ml_progress | GET | /ml/predict | no | yes | backend/app/routers/ml_progress.py:320 |
| ml_progress | GET | /ml/progress | no | yes | backend/app/routers/ml_progress.py:231 |
| ml_player_progress | GET | /player-progress/health | no | partial/no-response-model | backend/app/routers/ml_player_progress.py:25 |
| ml_player_progress | GET | /player-progress/history/{player_id} | no | partial/no-response-model | backend/app/routers/ml_player_progress.py:226 |
| ml_player_progress | GET | /player-progress/{player_id} | no | partial/no-response-model | backend/app/routers/ml_player_progress.py:81 |
| main | GET | /readyz | no | n/a | backend/app/main.py:162 |
| ml_player_progress | POST | /seed-demo-data | no | partial/no-response-model | backend/app/routers/ml_player_progress.py:101 |

## Frontend - route Next.js

`design_system=yes` significa presenza di classi `ng-*`; `hardcoded_styles=yes` segnala colori hex, inline style o Tailwind legacy nel file.

| route | design_system | hardcoded_styles | mock | ref |
| --- | --- | --- | --- | --- |
| /alerts | yes | yes | yes | frontend/app/alerts/page.tsx:1 |
| /athletes/[athleteId] | yes | yes | no | frontend/app/athletes/[athleteId]/page.tsx:1 |
| /data | yes | yes | no | frontend/app/data/page.tsx:1 |
| /data/player/[id] | yes | yes | no | frontend/app/data/player/[id]/page.tsx:1 |
| /data-hub/csv | yes | yes | no | frontend/app/data-hub/csv/page.tsx:1 |
| /data-hub/jobs | yes | yes | no | frontend/app/data-hub/jobs/page.tsx:1 |
| /data-hub | yes | yes | no | frontend/app/data-hub/page.tsx:1 |
| /forms/[token] | yes | yes | no | frontend/app/forms/[token]/page.tsx:1 |
| /ml-predictive | yes | yes | no | frontend/app/ml-predictive/page.tsx:1 |
| / | yes | yes | no | frontend/app/page.tsx:1 |
| /players/[id]/dashboard | yes | yes | no | frontend/app/players/[id]/dashboard/page.tsx:1 |
| /players/[id]/edit | no | yes | no | frontend/app/players/[id]/edit/page.tsx:1 |
| /players/[id]/load | yes | yes | no | frontend/app/players/[id]/load/page.tsx:1 |
| /players/[id] | yes | yes | no | frontend/app/players/[id]/page.tsx:1 |
| /players/[id]/profile | no | yes | no | frontend/app/players/[id]/profile/page.tsx:1 |
| /players/[id]/progress | no | yes | no | frontend/app/players/[id]/progress/page.tsx:1 |
| /players/[id]/wellness | yes | yes | no | frontend/app/players/[id]/wellness/page.tsx:1 |
| /players/new | yes | yes | no | frontend/app/players/new/page.tsx:1 |
| /players | yes | yes | no | frontend/app/players/page.tsx:1 |
| /q/[token] | yes | yes | no | frontend/app/q/[token]/page.tsx:1 |
| /questionnaires/[id]/edit | yes | yes | no | frontend/app/questionnaires/[id]/edit/page.tsx:1 |
| /questionnaires/[id] | no | yes | no | frontend/app/questionnaires/[id]/page.tsx:1 |
| /questionnaires/new | yes | yes | no | frontend/app/questionnaires/new/page.tsx:1 |
| /questionnaires | yes | yes | no | frontend/app/questionnaires/page.tsx:1 |
| /report | yes | yes | yes | frontend/app/report/page.tsx:1 |
| /report/player/[id] | no | yes | no | frontend/app/report/player/[id]/page.tsx:1 |
| /sessions/[id]/edit | no | yes | no | frontend/app/sessions/[id]/edit/page.tsx:1 |
| /sessions/[id] | yes | yes | no | frontend/app/sessions/[id]/page.tsx:1 |
| /sessions/new | yes | yes | no | frontend/app/sessions/new/page.tsx:1 |
| /sessions | yes | yes | no | frontend/app/sessions/page.tsx:1 |
| /sync-monitoring | yes | yes | no | frontend/app/sync-monitoring/page.tsx:1 |
| /teams/[id]/edit | yes | yes | no | frontend/app/teams/[id]/edit/page.tsx:1 |
| /teams/new | yes | yes | no | frontend/app/teams/new/page.tsx:1 |
| /teams | yes | yes | no | frontend/app/teams/page.tsx:1 |
| /video-analysis | yes | yes | no | frontend/app/video-analysis/page.tsx:1 |
| /wellness/[id]/edit | yes | yes | no | frontend/app/wellness/[id]/edit/page.tsx:1 |
| /wellness/[id] | no | yes | no | frontend/app/wellness/[id]/page.tsx:1 |
| /wellness/new | yes | yes | no | frontend/app/wellness/new/page.tsx:1 |
| /wellness | yes | yes | no | frontend/app/wellness/page.tsx:1 |

## Mobile Expo - schermate

| screen | api_calls | mock_data | ref |
| --- | --- | --- | --- |
| /_layout | no | no | mobile/app/(tabs)/_layout.tsx:1 |
| /alerts | yes | yes | mobile/app/(tabs)/alerts.tsx:1 |
| /check-in | yes | yes | mobile/app/(tabs)/check-in.tsx:1 |
| /dashboard | yes | yes | mobile/app/(tabs)/dashboard.tsx:1 |
| /players | yes | yes | mobile/app/(tabs)/players.tsx:1 |
| /profile | yes | yes | mobile/app/(tabs)/profile.tsx:1 |
| /_layout | no | no | mobile/app/_layout.tsx:1 |
| / | no | no | mobile/app/index.tsx:1 |
| /login | yes | no | mobile/app/login.tsx:1 |
| /modules/[slug] | no | no | mobile/app/modules/[slug].tsx:1 |
| /players/[id] | yes | yes | mobile/app/players/[id].tsx:1 |
| /teams/[id] | yes | yes | mobile/app/teams/[id].tsx:1 |
| /teams/ | yes | yes | mobile/app/teams/index.tsx:1 |

## Database - modelli e migrations

- Modelli SQLAlchemy trovati: 6

- `legacy_matches` via `LegacyMatch` at backend/app/models/analytics.py:13
- `legacy_training_sessions` via `LegacyTrainingSession` at backend/app/models/analytics.py:29
- `legacy_player_match_stats` via `LegacyPlayerMatchStat` at backend/app/models/analytics.py:44
- `legacy_player_training_load` via `LegacyPlayerTrainingLoad` at backend/app/models/analytics.py:69
- `player_features_daily` via `PlayerFeatureDaily` at backend/app/models/analytics.py:88
- `player_predictions` via `PlayerPrediction` at backend/app/models/analytics.py:103

### Alembic backend

- backend/alembic/versions/2025_11_05_eav_refactor.py:1
- backend/alembic/versions/2025_11_08_init_sessions_wellness.py:1
- backend/alembic/versions/2025_11_09_add_player_fk_and_policies.py:1
- backend/alembic/versions/2025_11_13_create_sync_operations_table.py:1
- backend/alembic/versions/2025_11_16_create_data_import_jobs.py:1
- backend/alembic/versions/2025_11_16_create_questionnaires.py:1
- backend/alembic/versions/2026_03_03_add_playermaker_metrics.py:1
- backend/alembic/versions/2026_04_04_add_alerts_tables.py:1
- backend/alembic/versions/26557e0037df_initial_schema.py:1
- backend/alembic/versions/2e2270ca0b2f_add_unique_constraints_for_players.py:1
- backend/alembic/versions/ad129d225dab_add_complete_metric_catalog.py:1
- backend/alembic/versions/c66004d33570_add_foto_url_to_players.py:1

### Alembic root separato

- alembic/versions/001_enable_rls_multi_tenant.py:1

Nota: presenza di due alberi Alembic (`alembic/` e `backend/alembic/`) da riconciliare: `alembic/versions/001_enable_rls_multi_tenant.py:1` e `backend/alembic/versions/26557e0037df_initial_schema.py:1`.


## Docker

- docker-compose.yml:1: images=['postgres:16-alpine', 'redis:7-alpine', 'minio/minio:latest', 'minio/mc:latest', 'football-club-platform-mlflow:latest', 'football-club-platform-backend:latest', 'football-club-platform-worker:latest', 'football-club-platform-frontend:latest'], ports=['5432:5432', '6379:6379', '9000:9000', '9001:9001', '5000:5000', '8000:8000', '3000:3000', '4317:4317', '4318:4318', '8888:8888', '9090:9090', '3200:3200', '3003:3000'], healthcheck=10, restart=12, volume-like entries=33
- docker-compose.prod.yml:1: images=['postgres:16-alpine', 'redis:7-alpine', 'minio/minio:latest', 'minio/mc:latest', 'football-club-platform-mlflow:latest', 'otel/opentelemetry-collector-contrib:0.92.0', 'prom/prometheus:v2.48.1', 'grafana/grafana:10.2.3'], ports=['5432:5432', '6379:6379', '9000:9000', '9001:9001', '5000:5000', '4317:4317', '4318:4318', '8888:8888', '9090:9090', '3003:3000', '3200:3200', '8000:8000', '80:80', '443:443'], healthcheck=6, restart=13, volume-like entries=35
- infra/docker-compose.yml:1: images=['postgres:15-alpine', 'redis:7-alpine', 'mlflow/mlflow:2.10.2', 'minio/minio:latest', 'otel/opentelemetry-collector-contrib:0.100.0', 'grafana/tempo:2.4.1', 'prom/prometheus:v2.51.2', 'grafana/grafana:10.4.2'], ports=['5435:5432', '6381:6379', '8000:8000', '5000:5000', '3010:3000', '9000:9000', '9001:9001', '4317:4317', '4318:4318', '8888:8888', '8889:8889', '3200:3200', '9090:9090', '3002:3000'], healthcheck=9, restart=11, volume-like entries=36
- Dockerfile:1: images=[], ports=[], healthcheck=0, restart=0, volume-like entries=0
- backend/Dockerfile:1: images=[], ports=[], healthcheck=0, restart=0, volume-like entries=0
- frontend/Dockerfile:1: images=[], ports=[], healthcheck=0, restart=0, volume-like entries=0

## Dipendenze

- backend/requirements.txt:1: 70 requirements; non-`==` pinned: 14 (fastapi>=0.115,<0.116, uvicorn[standard]>=0.30,<0.31, psycopg[binary]>=3.2,<4, asyncpg>=0.29,<0.30, alembic>=1.13,<1.14, pydantic>=2.8,<3, pydantic-settings>=2.4,<3, tenacity>=8.2,<9.0, shap>=0.45,<1.0, torch>=2.1.0,<2.2.0, torchvision>=0.16.0,<0.17.0, orjson>=3.9,<4.0...)
- pyproject.toml:1 present
- frontend/package.json:1: 28 deps; loose ranges: 26 (react@^18.2.0, react-dom@^18.2.0, @radix-ui/react-dialog@^1.0.5, @radix-ui/react-dropdown-menu@^2.0.6, @radix-ui/react-label@^2.0.2, @radix-ui/react-select@^2.0.0, @radix-ui/react-slot@^1.0.2, @radix-ui/react-tabs@^1.0.4, axios@^1.6.3, class-variance-authority@^0.7.0, clsx@^2.1.0, lucide-react@^0.302.0...)
- mobile/package.json:1: 15 deps; loose ranges: 12 (@tanstack/react-query@^5.59.0, expo@^54.0.0, expo-constants@~18.0.13, expo-linking@~8.0.12, expo-router@~6.0.23, expo-secure-store@~15.0.8, expo-status-bar@~3.0.9, react-native-safe-area-context@~5.6.0, react-native-screens@~4.16.0, zod@^3.23.8, @types/react@~19.1.10, typescript@~5.9.2)

## Evidenze chiave fase 1

- FastAPI registra router protetti globalmente in `backend/app/main.py:300-371`, ma `mobile.router` non ha dipendenza globale e protegge solo alcuni endpoint a livello funzione (`backend/app/main.py:303`, `backend/app/routers/mobile.py:452`).
- `players.router` e altri router sono protetti dal main, ma `players.py` continua a usare una demo organization hardcoded (`backend/app/routers/players.py:33`, `backend/app/routers/players.py:49`).
- Questionnaires è montato senza protezione globale per supportare public token (`backend/app/main.py:370-371`); le route CRUD usano `get_current_user` ma richiamano ancora `get_demo_org_id` (`backend/app/routers/questionnaires.py:49`, `backend/app/routers/questionnaires.py:60`).
- Mobile ha schermate native ma molte partono da mock/fallback (`mobile/src/lib/api.ts:148`, `mobile/app/(tabs)/dashboard.tsx:17`, `mobile/app/teams/index.tsx:10`).
- Docker espone porte di infrastruttura in compose; dettagli nella sezione Docker generata da `docker-compose.yml:1` e `docker-compose.prod.yml:1`.
