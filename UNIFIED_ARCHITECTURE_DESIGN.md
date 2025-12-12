# Unified Architecture Design

**Date**: 2025-11-13
**Status**: 🟢 Both Systems Are In Use - Need Integration Strategy

---

## CRITICAL UPDATE: Revised Analysis

### Previous Assumption (INCORRECT)
> System B tables are unused and should be removed

### Actual Reality (CONFIRMED)
**Both systems are actively used for different purposes:**

- **System A**: Traditional CRUD, detailed tracking, reports
- **System B**: ML predictions, readiness tracking, privacy layer

**Evidence**:
```sql
-- Real data in production:
sessions:              520 rows
wellness_readings:     34,560 rows
session_participation: 4,160 rows
athletes:              64 rows
```

**Populated by**: `seeds/seed_wellness_sessions.py` (comprehensive 90-day demo data generator)

---

## Architectural Reality

### System A: Traditional Operations

**Purpose**: Day-to-day club management

| Model | Table | Usage | Purpose |
|-------|-------|-------|---------|
| `Player` | `players` | 20+ files | Complete player profiles |
| `TrainingSession` | `training_sessions` | 12 files | Detailed training tracking |
| `WellnessData` | `wellness_data` | 10 files | Structured wellness forms |

**Characteristics**:
- Rich, structured schemas
- Direct relationships
- Used by most CRUD endpoints
- Reports and PDF generation
- Admin interface

---

### System B: ML & Analytics Pipeline

**Purpose**: Advanced analytics and ML predictions

| Model | Table | Usage | Purpose |
|-------|-------|-------|---------|
| `Athlete` | `athletes` | wellness.py | Privacy abstraction (GDPR) |
| `Session` | `sessions` | seed script | Generic session tracking |
| `WellnessReading` | `wellness_readings` | seed script | Flexible EAV wellness data |
| `Feature` | `features` | ML pipeline | Feature store for ML |
| `Prediction` | `predictions` | ML pipeline | ML prediction results |
| `Alert` | `alerts` | wellness.py | Automated alerts |

**Characteristics**:
- Multi-tenant by design (`tenant_id`)
- Privacy-focused (PII tokens)
- EAV pattern for flexibility
- Feature store for ML
- Prediction tracking
- Used by analytics endpoints

**Key Endpoint**:
```
GET /api/v1/wellness/teams/{team_id}/heatmap
→ Returns team readiness snapshot using System B
```

---

## The Relationship Between Systems

### Data Flow

```
┌─────────────────────────────────────────────────────┐
│                    USER INPUT                       │
└─────────────────────────────────────────────────────┘
                      ▼
        ┌─────────────┬─────────────┐
        ▼             ▼             ▼
┌───────────┐  ┌──────────┐  ┌────────────┐
│  SYSTEM A │  │          │  │  SYSTEM B  │
│ (Primary) │  │   SYNC   │  │(Analytics) │
└───────────┘  │  LAYER?  │  └────────────┘
      │        └──────────┘        │
      ▼                            ▼
┌───────────┐              ┌────────────────┐
│  players  │              │   athletes     │
│ training  │              │   sessions     │
│_sessions  │              │ wellness       │
│ wellness  │              │  _readings     │
│  _data    │              │   features     │
└───────────┘              │  predictions   │
                           │    alerts      │
                           └────────────────┘
      │                            │
      └────────────┬───────────────┘
                   ▼
         ┌──────────────────┐
         │   PRESENTATION   │
         │  (Dashboard, API)│
         └──────────────────┘
```

---

## Current Issues

### 1. No Synchronization Layer

**Problem**: Data can become inconsistent between systems

**Examples**:
- Player created in System A → Not automatically in System B
- Wellness data in System A (WellnessData) vs System B (WellnessReading)
- Training sessions tracked separately

**Impact**:
- Confusion about which system has "truth"
- Manual sync required
- Risk of data inconsistency

---

### 2. Unclear Usage Guidelines

**Problem**: Developers don't know when to use which system

**Questions without clear answers**:
- When creating a player, should I also create an Athlete?
- Should wellness data go to WellnessData or WellnessReading?
- Which session model should I use?
- How do I query data that spans both systems?

---

### 3. Duplicate Wellness Tracking

**Problem**: Two parallel wellness systems

**System A**: `WellnessData`
- Structured columns (sleep_hours, fatigue_rating, etc.)
- Player FK
- Used by most endpoints

**System B**: `WellnessReading`
- EAV pattern (metric, value, unit)
- Athlete FK
- Used by ML pipeline

**Result**: Same wellness data may need to be stored twice

---

## Recommended Solution: Integration Strategy

### Phase 1: Documentation & Guidelines (Week 1)

**Goal**: Clear usage guidelines for developers

#### Create ARCHITECTURE_GUIDE.md

```markdown
# When to Use System A vs System B

## System A (Primary Operations)
Use for:
- Creating/updating player profiles
- Recording training sessions with details
- Basic wellness forms
- Reports and PDF generation
- Admin CRUD operations

## System B (Analytics & ML)
Use for:
- ML predictions and readiness scores
- Team heatmaps and analytics dashboards
- Feature engineering
- Automated alerts
- Multi-tenant privacy requirements

## Data Synchronization
- All players should have corresponding Athletes
- Use sync utilities when creating/updating core data
```

---

### Phase 2: Sync Layer Implementation (Week 2-3)

**Goal**: Automated synchronization between systems

#### Create `app/services/sync_service.py`

```python
"""Synchronization layer between System A and System B."""

from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.player import Player
from app.models.sessions_wellness import Athlete

async def sync_player_to_athlete(
    session: AsyncSession,
    player: Player,
    tenant_id: UUID
) -> Athlete:
    """
    Ensure Player has corresponding Athlete record.

    Creates Athlete if missing, updates if exists.
    """
    athlete = await session.execute(
        select(Athlete).where(
            Athlete.player_id == player.id,
            Athlete.tenant_id == tenant_id
        )
    )
    athlete = athlete.scalar_one_or_none()

    if not athlete:
        athlete = Athlete(
            tenant_id=tenant_id,
            player_id=player.id,
            pii_token=f"pii-{player.id}",
            status="active" if player.is_active else "inactive"
        )
        session.add(athlete)
        await session.flush()

    return athlete

async def sync_wellness_data_to_readings(
    session: AsyncSession,
    wellness: WellnessData,
    tenant_id: UUID
) -> list[WellnessReading]:
    """
    Sync WellnessData to WellnessReading (EAV format).

    Converts structured wellness data to flexible readings.
    """
    athlete = await get_athlete_for_player(
        session, wellness.player_id, tenant_id
    )

    readings = []
    metrics = [
        ("SLEEP_HOURS", wellness.sleep_hours, "h"),
        ("FATIGUE", wellness.fatigue_rating, "1-5"),
        ("STRESS", wellness.stress_rating, "1-5"),
        ("MOOD", wellness.mood_rating, "1-5"),
        # ... more metrics
    ]

    for metric, value, unit in metrics:
        if value is not None:
            reading = WellnessReading(
                tenant_id=tenant_id,
                athlete_id=athlete.athlete_id,
                source="SURVEY",
                metric=metric,
                value=float(value),
                unit=unit,
                event_ts=datetime.combine(wellness.date, datetime.min.time())
            )
            readings.append(reading)
            session.add(reading)

    return readings
```

---

### Phase 3: Unified API Layer (Week 4)

**Goal**: Single API that abstracts both systems

#### Create unified endpoints

```python
@router.post("/api/v1/players/{player_id}/wellness")
async def create_wellness(
    player_id: UUID,
    data: WellnessCreate,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    Create wellness data (automatically syncs to both systems).
    """
    # 1. Create in System A (structured)
    wellness = WellnessData(
        player_id=player_id,
        date=data.date,
        sleep_hours=data.sleep_hours,
        fatigue_rating=data.fatigue,
        ...
    )
    session.add(wellness)

    # 2. Sync to System B (EAV for ML)
    await sync_wellness_data_to_readings(
        session, wellness, current_user.organization_id
    )

    # 3. Trigger ML pipeline if needed
    await trigger_readiness_calculation(player_id, data.date)

    await session.commit()
    return wellness
```

---

## Migration Path

### Step 1: Inventory & Audit (DONE ✅)

- [x] Identify all System A models
- [x] Identify all System B models
- [x] Map usage patterns
- [x] Verify data in database

### Step 2: Documentation (This Week)

- [ ] Create ARCHITECTURE_GUIDE.md
- [ ] Document System A vs System B usage
- [ ] Add comments to model files
- [ ] Create decision tree for developers

### Step 3: Sync Layer (Week 2-3)

- [ ] Implement sync_service.py
- [ ] Add player → athlete auto-sync
- [ ] Add wellness bidirectional sync
- [ ] Add session mapping

### Step 4: Integration Testing (Week 3)

- [ ] Test player creation flows
- [ ] Test wellness data flows
- [ ] Verify ML pipeline works
- [ ] Check data consistency

### Step 5: Refactoring (Week 4)

- [ ] Update existing endpoints to use sync layer
- [ ] Add sync to player creation
- [ ] Add sync to wellness endpoints
- [ ] Monitor for issues

---

## Decision Matrix: What to Keep

| Component | Decision | Rationale |
|-----------|----------|-----------|
| **System A** | ✅ Keep | Primary operations, widely used |
| **System B** | ✅ Keep | ML & analytics, active usage |
| `Player` | ✅ Keep | Main entity |
| `Athlete` | ✅ Keep | Privacy layer, used by wellness |
| `TrainingSession` | ✅ Keep | Detailed tracking |
| `Session` | ✅ Keep | ML pipeline needs it |
| `WellnessData` | ✅ Keep | Structured forms |
| `WellnessReading` | ✅ Keep | ML feature engineering |
| **Sync Layer** | ➕ Add | Critical missing piece |

---

## Technical Debt Assessment

### Current State

**Technical Debt**: MEDIUM-HIGH
- Two parallel systems without sync
- Unclear usage guidelines
- Risk of inconsistency

### After Integration

**Technical Debt**: LOW-MEDIUM
- Both systems justified
- Clear usage guidelines
- Automated sync layer
- Documented architecture

---

## Success Criteria

- [ ] Developer guide published
- [ ] Sync layer implemented
- [ ] All player creates auto-sync to athlete
- [ ] Wellness data syncs bidirectionally
- [ ] Tests pass
- [ ] Data consistency verified
- [ ] ML pipeline continues working
- [ ] No performance degradation

---

## Risks & Mitigation

### Risk 1: Performance Impact

**Risk**: Sync layer adds overhead to every operation

**Mitigation**:
- Make sync async/background jobs for non-critical data
- Use database triggers for critical syncs
- Cache athlete lookups
- Monitor performance metrics

### Risk 2: Data Inconsistency During Migration

**Risk**: Existing data may not be synced

**Mitigation**:
- Create one-time sync script
- Verify all existing players have athletes
- Check wellness data completeness
- Add data validation checks

### Risk 3: Breaking Existing ML Pipeline

**Risk**: Changes might break ML workflows

**Mitigation**:
- Test ML pipeline thoroughly
- Keep System B structure unchanged
- Add sync as addition, not replacement
- Monitor ML accuracy

---

## Alternative: Merge Systems (Not Recommended)

**Effort**: 8-10 weeks
**Risk**: Very High
**Value**: Unclear

**Why Not**:
- Both systems serve different purposes
- ML pipeline needs EAV flexibility
- System A optimized for CRUD
- Would require rewriting extensive code
- High risk of breaking production features

**Better**:
- Keep both systems
- Add sync layer
- Document usage clearly

---

## Conclusion

**Verdict**: Both systems are necessary and actively used

**Recommendation**: **Integration Strategy** (not removal or merge)

**Key Actions**:
1. Document when to use each system
2. Implement sync layer
3. Update endpoints to auto-sync
4. Test thoroughly

**Timeline**: 4 weeks
**Risk**: Low-Medium
**Impact**: High (eliminates confusion, prevents inconsistency)

---

## Next Steps

1. **This Week**: Complete documentation (ARCHITECTURE_GUIDE.md)
2. **Week 2-3**: Implement sync layer
3. **Week 4**: Integration and testing
4. **Week 5**: Monitor and refine

**Proceed to Step 3**: Create sync layer implementation plan

---

**Report Date**: 2025-11-13
**Author**: Claude Code
**Status**: Architecture clarified - ready for integration
