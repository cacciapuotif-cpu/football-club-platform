# Football Club Platform - Architecture Guide

**For**: Developers working on the platform
**Purpose**: Clear guidelines on system architecture and data flow
**Last Updated**: 2025-11-13

---

## Table of Contents

1. [Overview](#overview)
2. [Two-System Architecture](#two-system-architecture)
3. [When to Use System A vs System B](#when-to-use-system-a-vs-system-b)
4. [Data Models Reference](#data-models-reference)
5. [Common Patterns](#common-patterns)
6. [API Endpoints Guide](#api-endpoints-guide)
7. [Best Practices](#best-practices)
8. [Troubleshooting](#troubleshooting)

---

## Overview

The Football Club Platform uses a **two-system architecture**:

```
┌─────────────────┐         ┌──────────────────┐
│   SYSTEM A      │         │    SYSTEM B      │
│   (Primary)     │◄──────┐ │  (Analytics)     │
│                 │       │ │                  │
│ • Player CRUD   │       └─┤ • ML Predictions │
│ • Training      │  Sync   │ • Readiness      │
│ • Reports       │  Layer  │ • Privacy        │
└─────────────────┘         └──────────────────┘
```

**Why Two Systems?**

- **System A**: Optimized for day-to-day operations (CRUD, reports)
- **System B**: Optimized for analytics (ML, flexibility, multi-tenancy)

**They complement each other** - not duplicates!

---

## Two-System Architecture

### System A: Primary Operations

**Purpose**: Traditional club management

**Models**:
```python
from app.models.player import Player
from app.models.session import TrainingSession
from app.models.wellness import WellnessData
```

**Database Tables**:
- `players` - Complete player profiles
- `training_sessions` - Detailed training tracking
- `wellness_data` - Structured wellness forms

**Characteristics**:
- ✅ Rich, structured schemas
- ✅ Direct FK relationships
- ✅ Optimized for queries
- ✅ Used by 90% of endpoints
- ❌ Less flexible for analytics

**Example Usage**:
```python
# Creating a player (System A)
player = Player(
    first_name="Mario",
    last_name="Rossi",
    date_of_birth=date(2005, 3, 15),
    role_primary=PlayerRole.FW,
    organization_id=org_id,
    team_id=team_id
)
session.add(player)
```

---

### System B: ML & Analytics

**Purpose**: Advanced analytics and predictions

**Models**:
```python
from app.models.sessions_wellness import (
    Athlete,      # Privacy layer over Player
    Session,      # Generic session tracking
    WellnessReading,  # Flexible wellness data (EAV)
    Feature,      # ML feature store
    Prediction,   # ML prediction results
    Alert         # Automated alerts
)
```

**Database Tables**:
- `athletes` - Privacy abstraction (FK to players)
- `sessions` - Generic session metadata
- `wellness_readings` - Flexible metric storage (EAV pattern)
- `features` - Feature store for ML
- `predictions` - ML prediction results
- `alerts` - Automated wellness alerts

**Characteristics**:
- ✅ Multi-tenant by design (`tenant_id` everywhere)
- ✅ EAV pattern for flexibility
- ✅ Optimized for ML pipelines
- ✅ GDPR-compliant (PII tokens)
- ❌ More complex queries
- ❌ Less type-safe

**Example Usage**:
```python
# Creating athlete (System B - privacy layer)
athlete = Athlete(
    tenant_id=org_id,
    player_id=player.id,  # FK to System A!
    pii_token=f"pii-{player.id}",
    status="active"
)
session.add(athlete)

# Flexible wellness data (EAV)
reading = WellnessReading(
    tenant_id=org_id,
    athlete_id=athlete.athlete_id,
    metric="SLEEP_HOURS",  # Any metric name
    value=7.5,
    unit="h",
    event_ts=datetime.now()
)
session.add(reading)
```

---

## When to Use System A vs System B

### Use System A When:

✅ **Creating/updating player profiles**
```python
# ✅ Correct
player = Player(first_name="...", ...)
```

✅ **Recording detailed training sessions**
```python
# ✅ Correct - rich detail needed
session = TrainingSession(
    session_type=SessionType.TECHNICAL,
    distance_m=8500,
    hi_distance_m=1200,
    hr_avg_bpm=155,
    ...
)
```

✅ **Structured wellness forms**
```python
# ✅ Correct - known fields
wellness = WellnessData(
    sleep_hours=7.5,
    fatigue_rating=3,
    mood_rating=4,
    ...
)
```

✅ **Reports and PDF generation**
```python
# ✅ Correct - reports use System A data
players = session.execute(select(Player).where(...))
```

✅ **Admin CRUD operations**

---

### Use System B When:

✅ **ML predictions and readiness calculations**
```python
# ✅ Correct - ML needs System B
features = session.execute(
    select(Feature).where(
        Feature.athlete_id == athlete_id,
        Feature.feature_name == "readiness_score"
    )
)
```

✅ **Team heatmaps and analytics dashboards**
```python
# ✅ Correct - analytics endpoint
GET /api/v1/wellness/teams/{team_id}/heatmap
# → Uses System B (Athlete, Prediction, Alert)
```

✅ **Flexible metrics (don't know fields in advance)**
```python
# ✅ Correct - EAV allows any metric
for metric_name, value in dynamic_metrics.items():
    reading = WellnessReading(
        metric=metric_name,  # Can be anything!
        value=value,
        ...
    )
```

✅ **Multi-tenant privacy requirements**
```python
# ✅ Correct - Athlete provides privacy layer
athlete = await get_athlete_for_player(player_id, tenant_id)
```

✅ **Feature engineering for ML**
```python
# ✅ Correct - Feature store
feature = Feature(
    tenant_id=org_id,
    athlete_id=athlete_id,
    feature_name="acute_chronic_ratio_7_28",
    feature_value=1.35,
    event_ts=datetime.now()
)
```

---

## Data Models Reference

### Player ↔ Athlete Relationship

```
┌──────────────┐
│   Player     │ (System A)
│  id (UUID)   │
└──────┬───────┘
       │ 1:1
       │
┌──────▼───────────┐
│    Athlete       │ (System B)
│  athlete_id      │
│  player_id  ────┐│ (FK to Player.id)
│  tenant_id      ││
│  pii_token      ││
└─────────────────┘│
                   │
   Used for privacy│ & multi-tenancy
```

**Key Points**:
- Every Player **should** have an Athlete
- Athlete is a **privacy layer**, not a duplicate
- Athlete adds: `tenant_id`, `pii_token`, `status`

---

### TrainingSession vs Session

```
┌─────────────────────┐         ┌──────────────────┐
│  TrainingSession    │         │     Session      │
│   (System A)        │         │   (System B)     │
├─────────────────────┤         ├──────────────────┤
│ • Detailed metrics  │         │ • Generic type   │
│ • GPS data          │         │ • RPE/load only  │
│ • HR zones          │         │ • Multi-tenant   │
│ • Intensity levels  │         │ • For ML         │
│ • Coach notes       │         └──────────────────┘
└─────────────────────┘

Use TrainingSession for:      Use Session for:
- Recording actual training   - ML aggregations
- Reports with details        - Cross-tenant analytics
- Coach analysis              - Generic tracking
```

---

### WellnessData vs WellnessReading

```
┌─────────────────────┐         ┌────────────────────┐
│   WellnessData      │         │  WellnessReading   │
│   (System A)        │         │    (System B)      │
├─────────────────────┤         ├────────────────────┤
│ Structured:         │         │ Flexible (EAV):    │
│ • sleep_hours       │         │ • metric (string)  │
│ • fatigue_rating    │         │ • value (numeric)  │
│ • stress_rating     │         │ • unit (string)    │
│ • mood_rating       │         │ ↓ Any metric!      │
└─────────────────────┘         └────────────────────┘

Use WellnessData for:         Use WellnessReading for:
- Web forms                   - ML features
- Predefined surveys          - Custom metrics
- Quick queries               - Integration data
- Reports                     - Flexible analytics
```

---

## Common Patterns

> **📝 NOTE**: The code examples below reference `app.services.sync_service`, which **does not exist yet**.
> This sync layer will be **implemented in Phase 2** (Weeks 2-3).
> For now, patterns show the **target architecture** after sync layer implementation.
>
> **Current status**: Manual sync required (see "Current" examples)
> **Future status**: Automatic sync (see "Recommended" examples - Phase 2)

### Pattern 1: Creating a Player (with Auto-Sync)

**Current** (Manual - Use this now):
```python
# Step 1: Create player (System A)
player = Player(...)
session.add(player)
await session.flush()

# Step 2: Manually create athlete (System B)
athlete = Athlete(
    tenant_id=org_id,
    player_id=player.id,
    pii_token=f"pii-{player.id}"
)
session.add(athlete)
```

**Recommended** (With Sync Layer - Phase 2):
```python
# ⚠️ NOTE: sync_service.py will be created in Phase 2
from app.services.sync_service import sync_player_to_athlete

# Step 1: Create player
player = Player(...)
session.add(player)
await session.flush()

# Step 2: Auto-sync to athlete
athlete = await sync_player_to_athlete(
    session, player, org_id
)
# ✅ Athlete created automatically!
```

---

### Pattern 2: Recording Wellness Data

**Best Practice**: Store in **both** systems

```python
from app.services.sync_service import sync_wellness_data_to_readings

# 1. Create structured data (System A)
wellness = WellnessData(
    player_id=player_id,
    date=today,
    sleep_hours=7.5,
    fatigue_rating=3,
    mood_rating=4
)
session.add(wellness)
await session.flush()

# 2. Sync to flexible format (System B) for ML
readings = await sync_wellness_data_to_readings(
    session, wellness, org_id
)
# ✅ Creates WellnessReading records for ML pipeline
```

---

### Pattern 3: Querying Across Both Systems

**Example**: Get player with readiness score

```python
from sqlalchemy import select
from app.models.player import Player
from app.models.sessions_wellness import Athlete, Feature

# 1. Get player (System A)
player = await session.get(Player, player_id)

# 2. Get athlete (System B)
athlete = await session.execute(
    select(Athlete).where(
        Athlete.player_id == player_id,
        Athlete.tenant_id == org_id
    )
)
athlete = athlete.scalar_one()

# 3. Get latest readiness (System B)
readiness = await session.execute(
    select(Feature).where(
        Feature.athlete_id == athlete.athlete_id,
        Feature.feature_name == "readiness_score"
    ).order_by(Feature.event_ts.desc()).limit(1)
)
readiness = readiness.scalar_one_or_none()

return {
    "player": player,
    "readiness_score": readiness.feature_value if readiness else None
}
```

---

## API Endpoints Guide

### System A Endpoints

**Players**:
```
GET    /api/v1/players          - List all players
GET    /api/v1/players/{id}     - Get player details
POST   /api/v1/players          - Create player
PUT    /api/v1/players/{id}     - Update player
DELETE /api/v1/players/{id}     - Delete player
```

**Training Sessions**:
```
GET    /api/v1/sessions         - List sessions
POST   /api/v1/sessions         - Create session
GET    /api/v1/sessions/{id}    - Get session details
```

**Wellness**:
```
GET    /api/v1/wellness         - List wellness data
POST   /api/v1/wellness         - Create wellness entry
```

---

### System B Endpoints

**Analytics & ML**:
```
GET /api/v1/wellness/teams/{team_id}/heatmap
    → Team readiness heatmap (System B)

GET /api/v1/analytics/players/{player_id}/readiness
    → Player readiness over time (System B)

GET /api/v1/analytics/predictions
    → ML predictions (System B)
```

---

## Best Practices

### DO ✅

1. **Always create Athlete when creating Player**
```python
player = Player(...)
session.add(player)
await session.flush()

# ✅ Create athlete too!
athlete = await sync_player_to_athlete(session, player, org_id)
```

2. **Use appropriate system for the task**
```python
# ✅ Detailed tracking → System A
training = TrainingSession(distance_m=8500, ...)

# ✅ ML features → System B
feature = Feature(feature_name="...", ...)
```

3. **Query from the right system**
```python
# ✅ CRUD operations → System A
players = session.execute(select(Player))

# ✅ ML data → System B
features = session.execute(select(Feature).where(...))
```

4. **Use sync utilities**
```python
# ✅ Use provided sync functions
from app.services.sync_service import (
    sync_player_to_athlete,
    sync_wellness_data_to_readings
)
```

---

### DON'T ❌

1. **Don't create Players without Athletes**
```python
# ❌ Wrong - leaves System B inconsistent
player = Player(...)
session.add(player)
# Missing: athlete creation!
```

2. **Don't mix systems incorrectly**
```python
# ❌ Wrong - TrainingSession is System A, doesn't have tenant_id
session = TrainingSession(tenant_id=...)  # Error!

# ✅ Correct
session = TrainingSession(organization_id=...)
```

3. **Don't bypass sync layer**
```python
# ❌ Wrong - manual duplication
wellness_a = WellnessData(...)
wellness_b = WellnessReading(...)  # Manual!

# ✅ Correct - use sync
wellness = WellnessData(...)
await sync_wellness_data_to_readings(session, wellness, org_id)
```

4. **Don't assume data exists in both systems**
```python
# ❌ Wrong - may not exist
athlete = await session.get(Athlete, player_id)  # Might be None!

# ✅ Correct - check or sync
athlete = await get_or_create_athlete(session, player_id, org_id)
```

---

## Troubleshooting

### Problem: "Player not found in heatmap"

**Cause**: Player exists in System A, but no Athlete in System B

**Solution**:
```python
from app.services.sync_service import sync_all_players_to_athletes

# Sync all existing players
await sync_all_players_to_athletes(session, org_id)
```

---

### Problem: "Wellness data shows in admin but not in analytics"

**Cause**: Data in System A (WellnessData) but not System B (WellnessReading)

**Solution**:
```python
from app.services.sync_service import sync_all_wellness_to_readings

# Sync historical wellness data
await sync_all_wellness_to_readings(session, org_id)
```

---

### Problem: "ML predictions not updating"

**Cause**: Missing Feature records or Athlete records

**Solution**:
1. Verify athlete exists:
```python
athlete = await session.execute(
    select(Athlete).where(
        Athlete.player_id == player_id,
        Athlete.tenant_id == org_id
    )
)
if not athlete.scalar_one_or_none():
    # Create athlete
    await sync_player_to_athlete(session, player, org_id)
```

2. Check wellness readings:
```python
readings = await session.execute(
    select(WellnessReading).where(
        WellnessReading.athlete_id == athlete_id
    )
)
if not readings.scalars().all():
    # Sync wellness data
    await sync_all_wellness_to_readings(session, org_id)
```

---

## Quick Reference Card

```
┌─────────────────────────────────────────────────────┐
│         QUICK DECISION GUIDE                        │
├─────────────────────────────────────────────────────┤
│                                                     │
│ I need to...                    → Use System       │
│                                                     │
│ Create/edit player profile      → A (Player)       │
│ Record training with GPS data   → A (TrainingSession)│
│ Fill wellness form               → A (WellnessData) │
│ Generate PDF report              → A (queries)      │
│                                                     │
│ Calculate readiness score        → B (Feature)      │
│ Show team heatmap               → B (Athlete+Pred)  │
│ Store custom metrics            → B (WellnessReading)│
│ Run ML predictions              → B (Prediction)    │
│ Track across tenants            → B (tenant_id)     │
│                                                     │
│ When in doubt: Start with A, sync to B            │
└─────────────────────────────────────────────────────┘
```

---

## Further Reading

- [UNIFIED_ARCHITECTURE_DESIGN.md](./UNIFIED_ARCHITECTURE_DESIGN.md) - Detailed architecture analysis
- [MODEL_CONSOLIDATION_AUDIT.md](./MODEL_CONSOLIDATION_AUDIT.md) - Audit findings
- [API Documentation](http://localhost:8000/docs) - Live API docs

---

## Questions?

- **Architecture questions**: See UNIFIED_ARCHITECTURE_DESIGN.md
- **Sync layer implementation**: See app/services/sync_service.py
- **Model definitions**: See app/models/

---

**Last Updated**: 2025-11-13
**Version**: 1.0
**Status**: ✅ Active

---

*This guide will be updated as the sync layer is implemented and patterns evolve.*
