# NextGoal Mobile API Contract v1

_Draft date: 2026-05-14_

## Purpose

Define a dedicated mobile contract that:

- hides legacy and transitional routing complexity
- gives iOS and Android a stable DTO layer
- avoids chatty fan-out from the app
- keeps product semantics explicit

Base prefix:

- `/api/v1/mobile`

## Auth

### `POST /api/v1/mobile/auth/login`

Request:

```json
{
  "email": "coach@club.test",
  "password": "secret"
}
```

Response:

```json
{
  "access_token": "jwt",
  "refresh_token": "jwt",
  "token_type": "bearer",
  "expires_in": 3600,
  "user": {
    "id": "uuid",
    "full_name": "Mario Rossi",
    "email": "coach@club.test",
    "role": "coach"
  },
  "organization": {
    "id": "uuid",
    "name": "NextGoal Demo",
    "slug": "nextgoal-demo"
  }
}
```

### `POST /api/v1/mobile/auth/refresh`

Request:

```json
{
  "refresh_token": "jwt"
}
```

Response:

Same schema as login.

### `GET /api/v1/mobile/me`

Response:

```json
{
  "user": {
    "id": "uuid",
    "full_name": "Mario Rossi",
    "role": "coach"
  },
  "organization": {
    "id": "uuid",
    "name": "NextGoal Demo"
  },
  "permissions": [
    "players:read",
    "wellness:write",
    "alerts:read"
  ]
}
```

## Dashboard

### `GET /api/v1/mobile/dashboard`

Query:

- `role=coach|staff|player`
- `team_id` optional for staff roles

Response:

```json
{
  "generated_at": "2026-05-14T09:10:00Z",
  "role": "coach",
  "cards": {
    "players_monitored": 28,
    "checkins_completed_pct": 71,
    "high_risk_players": 3,
    "questionnaires_pending": 8
  },
  "highlights": [
    {
      "type": "alert",
      "severity": "high",
      "title": "3 players need load review",
      "subtitle": "Latest update 08:45"
    }
  ],
  "focus_players": [
    {
      "player_id": "uuid",
      "full_name": "Luca Bianchi",
      "role": "MF",
      "team_name": "Prima Squadra",
      "readiness_score": 63,
      "status": "attention",
      "last_checkin_at": "2026-05-14T07:55:00Z",
      "top_alert": "High soreness"
    }
  ]
}
```

## Players

### `GET /api/v1/mobile/players`

Query:

- `team_id` optional
- `search` optional
- `status=all|attention|ok` optional
- `page`
- `page_size`

Response:

```json
{
  "items": [
    {
      "id": "uuid",
      "full_name": "Luca Bianchi",
      "role": "MF",
      "jersey_number": 8,
      "team_name": "Prima Squadra",
      "readiness_score": 63,
      "wellness_status": "attention",
      "last_checkin_at": "2026-05-14T07:55:00Z",
      "active_alerts": 2
    }
  ],
  "page": 1,
  "page_size": 20,
  "total": 28,
  "has_next": true
}
```

### `GET /api/v1/mobile/players/{player_id}`

Response:

```json
{
  "profile": {
    "id": "uuid",
    "full_name": "Luca Bianchi",
    "role": "MF",
    "date_of_birth": "2001-10-12",
    "team_name": "Prima Squadra"
  },
  "snapshot": {
    "readiness_score": 63,
    "readiness_source": "analytics",
    "wellness_status": "attention",
    "last_checkin_at": "2026-05-14T07:55:00Z",
    "ml_overload_probability": 0.58,
    "ml_model_version": "wellness-pytorch-1.0.0"
  },
  "alerts": [
    {
      "id": "uuid",
      "severity": "high",
      "message": "High soreness and fatigue trend"
    }
  ],
  "latest_trend": [
    {
      "date": "2026-05-10",
      "readiness_score": 72,
      "sleep_hours": 7.1,
      "fatigue": 3
    }
  ]
}
```

### `GET /api/v1/mobile/players/{player_id}/trend`

Query:

- `range=7d|28d|90d`

Response:

```json
{
  "range": "28d",
  "series": [
    {
      "date": "2026-05-10",
      "readiness_score": 72,
      "sleep_hours": 7.1,
      "fatigue": 3,
      "stress": 2
    }
  ]
}
```

## Check-in and wellness

### `POST /api/v1/mobile/checkins/wellness`

Request:

```json
{
  "player_id": "uuid",
  "date": "2026-05-14T07:55:00Z",
  "fatigue": 3,
  "mood": 4,
  "stress": 2,
  "sleep_hours": 7.5,
  "notes": "Leg stiffness after match"
}
```

Response:

```json
{
  "success": true,
  "entry_id": "uuid",
  "message": "Wellness check-in recorded",
  "snapshot": {
    "readiness_score": 68,
    "status": "attention",
    "updated_at": "2026-05-14T07:55:03Z"
  }
}
```

### `GET /api/v1/mobile/players/{player_id}/ml-insight`

Response:

```json
{
  "player_id": "uuid",
  "prediction_date": "2026-05-14T08:00:00Z",
  "expected_performance": 0.74,
  "overload_probability": 0.58,
  "risk_level": "medium",
  "model_version": "wellness-pytorch-1.0.0",
  "feature_importances": [
    {
      "feature": "fatigue_7d",
      "impact": 0.31,
      "direction": "risk"
    }
  ],
  "recommendation": "Reduce high-intensity load in next 48h."
}
```

## Questionnaires

### `GET /api/v1/mobile/questionnaires/assigned`

Response:

```json
{
  "items": [
    {
      "assignment_id": "uuid",
      "questionnaire_id": "uuid",
      "title": "Wellness morning form",
      "status": "pending",
      "expires_at": "2026-05-14T12:00:00Z"
    }
  ]
}
```

### `POST /api/v1/mobile/questionnaires/{assignment_id}/responses`

Request:

```json
{
  "answers": [
    {
      "item_id": "uuid",
      "value": 4
    }
  ]
}
```

Response:

```json
{
  "success": true,
  "submitted_at": "2026-05-14T08:03:00Z"
}
```

## Alerts

### `GET /api/v1/mobile/alerts`

Query:

- `scope=mine|team`

Response:

```json
{
  "items": [
    {
      "id": "uuid",
      "severity": "high",
      "player_id": "uuid",
      "player_name": "Luca Bianchi",
      "message": "High soreness and fatigue trend",
      "created_at": "2026-05-14T06:50:00Z",
      "resolved": false
    }
  ]
}
```

## Push and device registration

### `POST /api/v1/mobile/devices`

Request:

```json
{
  "platform": "ios",
  "push_token": "expo-token",
  "device_name": "iPhone 15"
}
```

Response:

```json
{
  "success": true,
  "device_id": "uuid"
}
```

## Mapping from current backend

The contract should be implemented by adapting existing backend surfaces, not by duplicating business logic.

- `mobile/auth/*` -> `auth.py`
- `mobile/players/*` -> `players.py` + `progress.py` + `ml_wellness.py` + `alerts.py`
- `mobile/checkins/wellness` -> `quick_input.py` or `wellness.py` after tenant hardening
- `mobile/questionnaires/*` -> `questionnaires.py`
- `mobile/alerts` -> `alerts.py`

## Rules for implementation

- never accept `organization_id` from the mobile client
- every response must include explicit provenance when a score is not raw data
- the mobile app should never fan out to more than 2-3 requests for a primary screen
- no legacy `analytics/*` route should be used by the mobile app
