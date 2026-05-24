# NextGoal Mobile Executive Audit

_Date: 2026-05-14_

## Goal

Derive a realistic mobile delivery path from the current `football-club-platform` codebase.

This audit focuses on:

- backend surfaces already exposed by FastAPI
- tenant, auth, and contract consistency
- MVP flows that can safely move to mobile
- platform backlog required before production mobile rollout

## Executive Summary

The platform is close to supporting a mobile MVP, but not through the current API surface as-is.

The main blocker is not the absence of endpoints. The blocker is contract inconsistency:

- several routers are protected globally, but still use demo or weak tenant resolution
- some write endpoints trust `organization_id` from the client body
- some staff endpoints do not scope queries by the authenticated organization
- the web frontend already depends on a mixed surface of modern ML, transitional analytics, and legacy routes

Conclusion:

- mobile MVP is feasible now as a scaffold and product track
- production mobile rollout requires a dedicated `mobile-safe` contract
- tenant isolation and auth refresh semantics must be fixed before beta

## Current Surface Inventory

### Strong candidates for mobile

- `POST /api/v1/auth/login`
- `GET /api/v1/auth/me`
- `GET /api/v1/wellness`
- `POST /api/v1/wellness`
- `GET /api/v1/ml/wellness/status`
- `GET /api/v1/ml/wellness/{player_id}`
- `GET /api/v1/ml/wellness/history/{player_id}`
- `GET /api/v1/sessions`
- `GET /api/v1/sessions/{session_id}`
- `POST /api/v1/quick/wellness`
- `GET /api/v1/questionnaires/public/{token}`
- `POST /api/v1/questionnaires/public/{token}/submit`

### Transitional surfaces already used by web and potentially reusable for mobile

- `GET /api/v1/players/{player_id}/overview`
- `GET /api/v1/players/{player_id}/progress`
- `GET /api/v1/players/{player_id}/training-load`
- `GET /api/v1/players/{player_id}/readiness`
- `GET /api/v1/players/{player_id}/match-summary`
- `GET /api/v1/alerts/today`
- `GET /api/v1/alerts/player/{player_id}`

### Legacy or non-mobile-safe surfaces

- `analytics/*` legacy contracts
- `ml/predict/*` LightGBM and demo-like paths
- `progress-ml/*`
- `ml_progress.py` demo routes gated by config

## Findings

### P0 - Tenant isolation and auth correctness

1. `backend/app/routers/players.py`
   The router is mounted with auth, but internally still resolves the organization through `get_demo_org_id()` and comments say `no auth`.
   Impact:
   - authenticated mobile users do not reliably see their own tenant data
   - first-organization fallback is unacceptable for production mobile

2. `backend/app/routers/teams.py`
   The router is mounted with global auth dependencies, but endpoints do not consume `current_user`.
   Impact:
   - list endpoints accept `organization_id` as query input
   - create/update payloads can operate outside the authenticated tenant unless DB rules block them

3. `backend/app/routers/quick_input.py`
   Mobile-oriented write endpoints trust `organization_id` from the request body.
   Impact:
   - client-controlled tenant writes
   - impossible to treat these endpoints as production-safe mobile APIs

4. `backend/app/routers/progress.py`
   Endpoints are auth-protected at mount level but do not scope reads by `current_user.organization_id`.
   Impact:
   - player analytics can leak across tenants if IDs are known

5. `backend/app/routers/alerts.py`
   Staff alert queries do not filter by organization.
   Impact:
   - `today` and player alert views are not tenant-safe for staff dashboards

6. `backend/app/routers/auth.py` and `frontend/lib/http.ts`
   Refresh token semantics are inconsistent:
   - backend expects `refresh_token` as a function argument
   - frontend posts JSON `{ refresh_token }`
   Impact:
   - refresh flow is brittle
   - mobile secure-session handling cannot rely on this contract

### P1 - Contract and DTO inconsistency

1. `players`, `progress`, `wellness`, `quick`, `questionnaires`, and `sessions` expose different payload styles.
   Impact:
   - mobile app would need endpoint-by-endpoint adapters instead of one coherent client

2. The same product concepts are available through multiple routes:
   - wellness raw data
   - readiness analytics
   - ML wellness prediction
   Impact:
   - no single mobile source of truth for "player state"

3. Public questionnaire flow is good for athlete self-service, but staff-side assignment and mobile inbox concepts are missing.

### P2 - Product and UX gaps

1. No dedicated mobile dashboard aggregation endpoint exists.
2. No assigned questionnaires endpoint exists for the logged athlete.
3. No notification inbox contract exists for mobile.
4. Existing `mobile/` app is an isolated UI prototype, not an API-backed MVP architecture.

## Mobile-Safe Assessment

### Safe after P0 fixes

- auth login / me / refresh
- player list and player detail
- player state summary
- raw wellness history
- ML wellness prediction
- sessions list/detail
- public questionnaire submission

### Safe after P1 mobile contract layer

- role-based dashboard
- assigned questionnaires
- alerts inbox
- coach team snapshot
- player check-in flow

## Recommended Platform Backlog

### P0 - Required before internal mobile beta

- Replace all `get_demo_org_id()` usage in authenticated routes with `current_user.organization_id`.
- Remove client-provided `organization_id` from `quick/*` write payloads.
- Scope `alerts`, `progress`, `teams`, and `players` queries by authenticated tenant.
- Normalize `POST /auth/refresh` to a typed JSON body.
- Add a single auth response used by web and mobile:
  - `access_token`
  - `refresh_token`
  - `expires_in`
  - `user`
  - `organization`

### P1 - Required before external pilot

- Create dedicated mobile DTOs under `/api/v1/mobile/*`.
- Add aggregated dashboard endpoint for coach/staff and player roles.
- Add player detail summary endpoint that merges:
  - profile
  - latest readiness
  - latest wellness
  - active alerts
  - recent trend
- Add questionnaire assignments endpoint for authenticated users.
- Add server-side notification feed and push registration endpoints.

### P2 - Recommended after MVP stabilization

- Centralize feature flags for legacy analytics visibility.
- Add cache strategy for dashboard and player snapshots.
- Add explicit provenance fields:
  - `source_type: ml | analytics | heuristic`
  - `model_version`
  - `updated_at`
- Add OpenAPI tags and examples specifically for mobile consumers.

## MVP Scope Recommendation

Initial mobile MVP should cover only:

- login
- role-based dashboard
- player list
- player detail
- readiness and wellness snapshot
- questionnaire completion
- alerts inbox

Keep web-first for now:

- data ingestion
- admin setup
- advanced analytics
- heavy planning and reporting
- ML admin and retraining tools

## Output of This Audit

This audit drives two concrete follow-ups:

1. `docs/mobile/MOBILE_API_CONTRACT_V1.md`
   Proposed dedicated mobile contract

2. `mobile/`
   Expo MVP scaffold aligned to the proposed contract instead of the old standalone concept prototype
