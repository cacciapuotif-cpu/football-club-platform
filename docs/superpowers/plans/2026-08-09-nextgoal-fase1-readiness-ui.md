# NextGoal Fase 1 — Replace "Rischio %" with honest Readiness/Forecast Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace every UI surface that currently shows a bare injury-risk percentage/label with a render-only readiness semaforo (state + individualized factors) and an honest forecast (validated band / unvalidated message / baseline countdown), sourced exclusively from the already-live BFF (`GET /api/v1/athletes/{id}/readiness`, `GET /api/v1/athletes/{id}/forecast`).

**Architecture:** One backend endpoint resolves `player_id → athlete_id` (the UI's existing pages are keyed by `player_id`; the BFF is keyed by the pseudonymous `athlete_id`). Three new frontend building blocks — a presentational semaforo, a presentational forecast panel, and a self-fetching `ReadinessCard` that composes them — get embedded into every page that used to show a risk %. No page recomputes readiness client-side; every failure path renders "nessun dato", never a fabricated number.

**Tech Stack:** FastAPI + SQLModel (backend), Next.js 14 (App Router) + React + TypeScript + axios + recharts + lucide-react (frontend), pytest (backend tests), Playwright (e2e).

## Global Constraints

- No bare percentage may be the primary readiness/risk indicator anywhere in the UI; no output may contain the phrase "rischio infortunio" / "injury risk".
- Readiness state is one of exactly: `green | amber | red | baseline | insufficient_data` (from `ReadinessRead.state`). Never invent a 6th state or collapse states.
- Forecast points are only ever rendered when `ForecastRead.status === "validated"`; `unvalidated` shows a message with zero points; `baseline` shows a "days remaining" message using `ReadinessRead.days_remaining` (note: `ForecastRead` itself has no `days_remaining` field — it must be sourced from the sibling readiness call).
- No readiness/risk value is ever computed client-side. If the BFF call fails or 404s (service down, athlete not yet linked), the UI shows an explicit "nessun dato" state — never a default/fallback number.
- The semaforo must never rely on color alone: every state renders an icon AND a text label.
- Factors ("il perché") are always rendered next to the state, never hidden behind an extra click, in every full-variant usage.
- Existing modules (Wellness, Sessioni, Video, Consigli/recommendations) are not rewritten — only the risk-% surface within each page is replaced (progressive disclosure).
- Athlete names are already role-gated server-side by the BFF/`require_staff`; no new PII/phone/raw-log surface is introduced by this plan.
- Mobile-first: components must stack in a single column under `sm` breakpoint and keep tap targets ≥ 40px.

---

### Task 1: Backend — resolve `player_id → athlete_id`

The frontend pages that need to call the BFF are keyed by the local `player_id` (route params like `/players/{id}/...`), but `honest_insights.py` is keyed by the pseudonymous `Athlete.athlete_id`. Add a small lookup endpoint.

**Files:**
- Modify: `backend/app/routers/players.py`
- Test: `backend/tests/test_players_athlete_id.py` (create)

**Interfaces:**
- Produces: `GET /api/v1/players/{player_id}/athlete-id` → `{"athlete_id": "<uuid>" | null}`. 404 if the player doesn't exist (or belongs to another org). `athlete_id: null` (200, not 404) means the player exists but has no synced `Athlete` row yet — callers must treat this as "no data available", not an error.

- [ ] **Step 1: Write the failing test**

Create `backend/tests/test_players_athlete_id.py`:

```python
from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.routers.players import get_player_athlete_id


class FakeResult:
    def __init__(self, *, scalar=None) -> None:
        self.scalar = scalar

    def scalar_one_or_none(self):
        return self.scalar


class FakeSession:
    def __init__(self, *results: FakeResult) -> None:
        self.results = list(results)

    async def execute(self, _statement):
        return self.results.pop(0)


@pytest.mark.asyncio
async def test_returns_athlete_id_when_player_is_synced() -> None:
    org_id = uuid4()
    player_id = uuid4()
    athlete_id = uuid4()
    session = FakeSession(
        FakeResult(scalar=str(org_id)),  # current_setting('app.tenant_id')
        FakeResult(scalar=SimpleNamespace(id=player_id, organization_id=org_id)),
        FakeResult(scalar=SimpleNamespace(athlete_id=athlete_id, tenant_id=org_id)),
    )

    result = await get_player_athlete_id(player_id, session)

    assert result.athlete_id == athlete_id


@pytest.mark.asyncio
async def test_returns_none_when_player_has_no_athlete_yet() -> None:
    org_id = uuid4()
    player_id = uuid4()
    session = FakeSession(
        FakeResult(scalar=str(org_id)),
        FakeResult(scalar=SimpleNamespace(id=player_id, organization_id=org_id)),
        FakeResult(scalar=None),
    )

    result = await get_player_athlete_id(player_id, session)

    assert result.athlete_id is None


@pytest.mark.asyncio
async def test_404s_when_player_not_found_in_org() -> None:
    org_id = uuid4()
    player_id = uuid4()
    session = FakeSession(
        FakeResult(scalar=str(org_id)),
        FakeResult(scalar=None),  # no matching player
    )

    with pytest.raises(HTTPException) as error:
        await get_player_athlete_id(player_id, session)

    assert error.value.status_code == 404
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd backend && python -m pytest tests/test_players_athlete_id.py -v`
Expected: FAIL with `ImportError: cannot import name 'get_player_athlete_id'`

- [ ] **Step 3: Implement the endpoint**

In `backend/app/routers/players.py`, add to the imports (after the existing `from app.models.wellness_eav import ...` line):

```python
from app.models.sessions_wellness import Athlete
from pydantic import BaseModel
```

Add this response model and route directly after `get_player` (after the existing block ending at line 161, i.e. right before `@router.patch("/{player_id}", ...)`):

```python
class PlayerAthleteIdRead(BaseModel):
    athlete_id: UUID | None


@router.get("/{player_id}/athlete-id", response_model=PlayerAthleteIdRead)
async def get_player_athlete_id(
    player_id: UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> PlayerAthleteIdRead:
    """Resolve the pseudonymous Athlete UUID backing this player, for BFF calls."""
    org_id = await get_demo_org_id(session)

    player_result = await session.execute(
        select(Player).where(
            Player.id == player_id,
            Player.organization_id == org_id,
        )
    )
    if player_result.scalar_one_or_none() is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Player not found",
        )

    athlete_result = await session.execute(
        select(Athlete).where(
            Athlete.player_id == player_id,
            Athlete.tenant_id == org_id,
        )
    )
    athlete = athlete_result.scalar_one_or_none()
    return PlayerAthleteIdRead(athlete_id=athlete.athlete_id if athlete else None)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd backend && python -m pytest tests/test_players_athlete_id.py -v`
Expected: 3 passed

- [ ] **Step 5: Commit**

```bash
git add backend/app/routers/players.py backend/tests/test_players_athlete_id.py
git commit -m "feat(api): resolve player_id to athlete_id for BFF readiness calls"
```

---

### Task 2: Frontend — readiness/forecast API client

**Files:**
- Create: `frontend/lib/api/readiness.ts`

**Interfaces:**
- Consumes: `http` from `@/lib/http` (axios instance, existing auth/refresh interceptors — same pattern as `frontend/lib/api/monitoring.ts`).
- Produces: `getAthleteIdForPlayer(playerId: string): Promise<string | null>`, `getReadiness(athleteId: string): Promise<Readiness>`, `getForecast(athleteId: string, target?: ForecastTarget): Promise<Forecast>`, plus exported types `ReadinessState`, `ForecastTarget`, `ForecastStatus`, `ReadinessFactor`, `Readiness`, `ForecastPoint`, `Forecast`.

- [ ] **Step 1: Create the file**

```typescript
/**
 * API client for the honest readiness/forecast BFF contract
 * (backend/app/routers/honest_insights.py).
 */

import { http } from '@/lib/http';

export type ReadinessState = 'green' | 'amber' | 'red' | 'baseline' | 'insufficient_data';
export type FactorDirection = 'below' | 'normal' | 'above';
export type ForecastTarget = 'readiness' | 'wellness_index' | 'srpe_load' | 'acwr_ewma';
export type ForecastStatus = 'validated' | 'unvalidated' | 'baseline';

export interface ReadinessFactor {
  code: string;
  direction: FactorDirection;
  vs_baseline: number;
}

export interface Readiness {
  athlete_id: string;
  as_of: string;
  state: ReadinessState;
  baseline_ready: boolean;
  days_remaining: number | null;
  factors: ReadinessFactor[];
}

export interface ForecastPoint {
  horizon_date: string;
  point: number;
  lower: number;
  upper: number;
}

export interface Forecast {
  target: ForecastTarget;
  model: string | null;
  status: ForecastStatus;
  points: ForecastPoint[];
}

export async function getAthleteIdForPlayer(playerId: string): Promise<string | null> {
  const response = await http.get<{ athlete_id: string | null }>(`/players/${playerId}/athlete-id`);
  return response.data.athlete_id;
}

export async function getReadiness(athleteId: string): Promise<Readiness> {
  const response = await http.get<Readiness>(`/athletes/${athleteId}/readiness`);
  return response.data;
}

export async function getForecast(
  athleteId: string,
  target: ForecastTarget = 'readiness',
): Promise<Forecast> {
  const response = await http.get<Forecast>(`/athletes/${athleteId}/forecast`, {
    params: { target },
  });
  return response.data;
}
```

- [ ] **Step 2: Type-check**

Run: `cd frontend && npx tsc --noEmit`
Expected: no new errors referencing `lib/api/readiness.ts`

- [ ] **Step 3: Commit**

```bash
git add frontend/lib/api/readiness.ts
git commit -m "feat(frontend): add API client for honest readiness/forecast BFF"
```

---

### Task 3: Frontend — `ReadinessSemaforo` (presentational)

**Files:**
- Create: `frontend/components/readiness/ReadinessSemaforo.tsx`

**Interfaces:**
- Consumes: `ReadinessState`, `ReadinessFactor` from `@/lib/api/readiness` (Task 2).
- Produces: `<ReadinessSemaforo state factors baselineReady daysRemaining />`, default-exported, used by Task 5.

- [ ] **Step 1: Create the file**

```typescript
'use client'

import { AlertOctagon, AlertTriangle, CheckCircle2, HelpCircle, Hourglass } from 'lucide-react'
import type { ReadinessFactor, ReadinessState } from '@/lib/api/readiness'

type Props = {
  state: ReadinessState
  factors: ReadinessFactor[]
  baselineReady: boolean
  daysRemaining: number | null
}

const STATE_STYLES: Record<
  ReadinessState,
  { label: string; icon: typeof CheckCircle2; className: string }
> = {
  green: { label: 'Pronto', icon: CheckCircle2, className: 'bg-green-100 text-green-800 border-green-200' },
  amber: { label: 'Da monitorare', icon: AlertTriangle, className: 'bg-yellow-100 text-yellow-800 border-yellow-200' },
  red: { label: 'Attenzione richiesta', icon: AlertOctagon, className: 'bg-red-100 text-red-800 border-red-200' },
  baseline: { label: 'Baseline in costruzione', icon: Hourglass, className: 'bg-blue-100 text-blue-800 border-blue-200' },
  insufficient_data: { label: 'Dati insufficienti', icon: HelpCircle, className: 'bg-gray-100 text-gray-700 border-gray-200' },
}

const DIRECTION_LABEL: Record<ReadinessFactor['direction'], string> = {
  below: 'sotto la sua norma',
  normal: 'nella norma',
  above: 'sopra la sua norma',
}

const DIRECTION_ARROW: Record<ReadinessFactor['direction'], string> = {
  below: '↓',
  normal: '→',
  above: '↑',
}

const CODE_LABELS: Record<string, string> = {
  sleep: 'Sonno',
  sleep_hours: 'Ore di sonno',
  sleep_quality: 'Qualità del sonno',
  fatigue: 'Fatica',
  soreness: 'Indolenzimento',
  stress: 'Stress',
  mood: 'Umore',
  hrv: 'HRV',
  resting_hr: 'FC a riposo',
  srpe_load: 'Carico (sRPE)',
  acwr: 'ACWR',
  wellness_index: 'Indice wellness',
}

function humanizeFactorCode(code: string): string {
  return CODE_LABELS[code] ?? code.replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase())
}

export default function ReadinessSemaforo({ state, factors, baselineReady, daysRemaining }: Props) {
  const style = STATE_STYLES[state]
  const Icon = style.icon

  return (
    <div className="flex flex-col gap-2">
      <div
        className={`inline-flex w-fit items-center gap-2 rounded-full border px-3 py-1 text-sm font-semibold ${style.className}`}
        role="status"
      >
        <Icon className="h-4 w-4" aria-hidden="true" />
        <span>{style.label}</span>
      </div>

      {(state === 'baseline' || state === 'insufficient_data') && !baselineReady && (
        <p className="text-xs text-gray-500">
          {daysRemaining !== null
            ? `Mancano ${daysRemaining} giorni di dati per costruire la baseline individuale.`
            : 'Servono ancora dati per costruire la baseline individuale.'}
        </p>
      )}

      {factors.length > 0 && (
        <ul className="space-y-1 text-sm text-gray-700">
          {factors.map((factor) => (
            <li key={factor.code} className="flex items-center gap-1.5">
              <span aria-hidden="true">{DIRECTION_ARROW[factor.direction]}</span>
              <span>
                {humanizeFactorCode(factor.code)} {DIRECTION_LABEL[factor.direction]}
                {factor.direction !== 'normal' && ` (${factor.vs_baseline > 0 ? '+' : ''}${factor.vs_baseline.toFixed(1)})`}
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
```

- [ ] **Step 2: Type-check**

Run: `cd frontend && npx tsc --noEmit`
Expected: no new errors referencing `ReadinessSemaforo.tsx`

- [ ] **Step 3: Commit**

```bash
git add frontend/components/readiness/ReadinessSemaforo.tsx
git commit -m "feat(frontend): add accessible readiness semaforo component"
```

---

### Task 4: Frontend — `ForecastPanel` (presentational)

**Files:**
- Create: `frontend/components/readiness/ForecastPanel.tsx`

**Interfaces:**
- Consumes: `Forecast` from `@/lib/api/readiness` (Task 2). `recharts` (already a dependency, `^2.10.3`).
- Produces: `<ForecastPanel forecast={Forecast | null} daysRemaining={number | null} />`, default-exported, used by Task 5.

- [ ] **Step 1: Create the file**

```typescript
'use client'

import { Area, ComposedChart, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { Forecast } from '@/lib/api/readiness'

type Props = {
  forecast: Forecast | null
  daysRemaining: number | null
}

export default function ForecastPanel({ forecast, daysRemaining }: Props) {
  return (
    <div className="mt-3 border-t border-gray-100 pt-3">
      <p className="text-xs font-semibold uppercase tracking-wide text-gray-500">Proiezione</p>

      {!forecast || forecast.status === 'unvalidated' ? (
        <p className="mt-1 text-sm text-gray-500">Proiezione in fase di validazione.</p>
      ) : forecast.status === 'baseline' ? (
        <p className="mt-1 text-sm text-gray-500">
          {daysRemaining !== null
            ? `Sto costruendo i baseline — mancano ${daysRemaining} giorni.`
            : 'Sto costruendo i baseline.'}
        </p>
      ) : forecast.points.length === 0 ? (
        <p className="mt-1 text-sm text-gray-500">Nessun punto di proiezione disponibile.</p>
      ) : (
        <div className="mt-2 h-40 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={forecast.points} margin={{ top: 4, right: 8, left: -20, bottom: 4 }}>
              <XAxis dataKey="horizon_date" tick={{ fontSize: 10 }} />
              <YAxis tick={{ fontSize: 10 }} width={40} />
              <Tooltip
                formatter={(value: number, name: string) => [value.toFixed(2), name]}
                labelFormatter={(label) => `Orizzonte: ${label}`}
              />
              <Area
                dataKey={(point: { lower: number; upper: number }) => [point.lower, point.upper]}
                stroke="none"
                fill="#93c5fd"
                fillOpacity={0.35}
                isAnimationActive={false}
                name="Intervallo di incertezza"
              />
              <Line type="monotone" dataKey="point" stroke="#2563eb" strokeWidth={2} dot={false} name="Proiezione" />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      )}

      <p className="mt-2 text-[11px] italic text-gray-400">Proiezione, non predizione certa.</p>
    </div>
  )
}
```

- [ ] **Step 2: Type-check**

Run: `cd frontend && npx tsc --noEmit`
Expected: no new errors referencing `ForecastPanel.tsx`

- [ ] **Step 3: Commit**

```bash
git add frontend/components/readiness/ForecastPanel.tsx
git commit -m "feat(frontend): add forecast panel with uncertainty band"
```

---

### Task 5: Frontend — `ReadinessCard` (data-fetching composite)

**Files:**
- Create: `frontend/components/readiness/ReadinessCard.tsx`

**Interfaces:**
- Consumes: `getAthleteIdForPlayer`, `getReadiness`, `getForecast` (Task 2); `ReadinessSemaforo` (Task 3); `ForecastPanel` (Task 4).
- Produces: `<ReadinessCard playerId="…" variant="full" />` OR `<ReadinessCard athleteId="…" variant="compact" />` (mutually exclusive id props; `variant` defaults to `"full"`). Used by Tasks 6–10.

- [ ] **Step 1: Create the file**

```typescript
'use client'

import { useEffect, useState } from 'react'
import { HelpCircle } from 'lucide-react'
import {
  getAthleteIdForPlayer,
  getForecast,
  getReadiness,
  type Forecast,
  type Readiness,
} from '@/lib/api/readiness'
import ReadinessSemaforo from './ReadinessSemaforo'
import ForecastPanel from './ForecastPanel'

type Props =
  | { playerId: string; athleteId?: undefined; variant?: 'full' | 'compact'; className?: string }
  | { athleteId: string; playerId?: undefined; variant?: 'full' | 'compact'; className?: string }

type LoadState =
  | { status: 'loading' }
  | { status: 'no-data' }
  | { status: 'ready'; readiness: Readiness; forecast: Forecast | null }

export default function ReadinessCard(props: Props) {
  const { variant = 'full', className } = props
  const [state, setState] = useState<LoadState>({ status: 'loading' })

  useEffect(() => {
    let cancelled = false

    async function load() {
      setState({ status: 'loading' })
      try {
        const athleteId = 'athleteId' in props && props.athleteId
          ? props.athleteId
          : await getAthleteIdForPlayer((props as { playerId: string }).playerId)

        if (!athleteId) {
          if (!cancelled) setState({ status: 'no-data' })
          return
        }

        const [readiness, forecast] = await Promise.all([
          getReadiness(athleteId),
          getForecast(athleteId).catch(() => null),
        ])

        if (!cancelled) setState({ status: 'ready', readiness, forecast })
      } catch {
        if (!cancelled) setState({ status: 'no-data' })
      }
    }

    void load()
    return () => {
      cancelled = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, ['playerId' in props ? props.playerId : props.athleteId])

  if (state.status === 'loading') {
    return (
      <div className={`animate-pulse rounded-lg border border-gray-200 bg-gray-50 p-3 ${className ?? ''}`}>
        <div className="h-5 w-24 rounded-full bg-gray-200" />
      </div>
    )
  }

  if (state.status === 'no-data') {
    return (
      <div className={`flex items-center gap-2 rounded-lg border border-gray-200 bg-gray-50 p-3 text-sm text-gray-500 ${className ?? ''}`}>
        <HelpCircle className="h-4 w-4" aria-hidden="true" />
        Nessun dato disponibile
      </div>
    )
  }

  return (
    <div className={`rounded-lg border border-gray-200 bg-white p-3 ${className ?? ''}`}>
      <ReadinessSemaforo
        state={state.readiness.state}
        factors={state.readiness.factors}
        baselineReady={state.readiness.baseline_ready}
        daysRemaining={state.readiness.days_remaining}
      />
      {variant === 'full' && (
        <ForecastPanel forecast={state.forecast} daysRemaining={state.readiness.days_remaining} />
      )}
    </div>
  )
}
```

- [ ] **Step 2: Type-check**

Run: `cd frontend && npx tsc --noEmit`
Expected: no new errors referencing `ReadinessCard.tsx`

- [ ] **Step 3: Commit**

```bash
git add frontend/components/readiness/ReadinessCard.tsx
git commit -m "feat(frontend): add self-fetching ReadinessCard composite"
```

---

### Task 6: Integrate into `frontend/app/ml-predictive/page.tsx` (flagship consumer)

Replaces the static "Proiezione in validazione" placeholder (lines 72–92) with the live `ReadinessCard`.

**Files:**
- Modify: `frontend/app/ml-predictive/page.tsx`

- [ ] **Step 1: Replace the placeholder section**

Replace (current lines 72–92):

```tsx
      <section className="ng-card" style={{ maxWidth: 720, padding: 24 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <div style={{ width: 40, height: 40, borderRadius: 9, background: 'var(--ng-amber-50)', color: 'var(--ng-amber-600)', display: 'inline-flex', alignItems: 'center', justifyContent: 'center' }}>
            <Brain size={20} />
          </div>
          <div>
            <div style={{ fontSize: 14, fontWeight: 600 }}>Proiezione in validazione</div>
            <div style={{ marginTop: 3, fontSize: 12, color: 'var(--ng-gray-500)' }}>
              {selectedPlayer ? `${selectedPlayer.first_name} ${selectedPlayer.last_name}` : 'Seleziona un atleta'}
            </div>
          </div>
        </div>
        <p style={{ marginTop: 18, color: 'var(--ng-gray-600)', lineHeight: 1.55 }}>
          Nessun valore viene pubblicato finché il forecast non ha stato “validated”.
          È una proiezione, non una predizione certa.
        </p>
        <div style={{ marginTop: 16, fontSize: 12, color: 'var(--ng-gray-400)' }}>
          {modelStatus?.model_version ? `Pipeline disponibile: ${modelStatus.model_version}. ` : ''}
          {modelStatus?.message || 'Stato del modello non disponibile.'}
        </div>
      </section>
```

with:

```tsx
      <section className="ng-card" style={{ maxWidth: 720, padding: 24 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 16 }}>
          <div style={{ width: 40, height: 40, borderRadius: 9, background: 'var(--ng-amber-50)', color: 'var(--ng-amber-600)', display: 'inline-flex', alignItems: 'center', justifyContent: 'center' }}>
            <Brain size={20} />
          </div>
          <div>
            <div style={{ fontSize: 14, fontWeight: 600 }}>Readiness & proiezione</div>
            <div style={{ marginTop: 3, fontSize: 12, color: 'var(--ng-gray-500)' }}>
              {selectedPlayer ? `${selectedPlayer.first_name} ${selectedPlayer.last_name}` : 'Seleziona un atleta'}
            </div>
          </div>
        </div>

        {selectedPlayerId ? (
          <ReadinessCard playerId={selectedPlayerId} variant="full" />
        ) : (
          <p style={{ color: 'var(--ng-gray-600)' }}>Seleziona un atleta per vedere lo stato di readiness.</p>
        )}

        <div style={{ marginTop: 16, fontSize: 12, color: 'var(--ng-gray-400)' }}>
          {modelStatus?.model_version ? `Pipeline disponibile: ${modelStatus.model_version}. ` : ''}
          {modelStatus?.message || 'Stato del modello non disponibile.'}
        </div>
      </section>
```

Add the import near the top (after the `resolveApiUrl` import):

```tsx
import ReadinessCard from '@/components/readiness/ReadinessCard'
```

- [ ] **Step 2: Type-check and manual verify**

Run: `cd frontend && npx tsc --noEmit`
Then: `npm run dev`, open `/ml-predictive`, select a player, confirm the semaforo (icon + label) and forecast panel render, and confirm no text "Proiezione in validazione" (the old hardcoded placeholder) or any bare risk percentage remains.

- [ ] **Step 3: Commit**

```bash
git add frontend/app/ml-predictive/page.tsx
git commit -m "feat(ml-predictive): replace static placeholder with live ReadinessCard"
```

---

### Task 7: Integrate into `frontend/app/monitoring/page.tsx`

Replaces the `ok/caution/high` score badge with `ReadinessCard`, keeps the existing roster fetch (for who-to-list) and the existing recommendations/team-comparison module untouched.

**Files:**
- Modify: `frontend/app/monitoring/page.tsx`

- [ ] **Step 1: Remove the old level badge/score, add ReadinessCard**

Replace (current lines 128–150, the row header):

```tsx
      <div className="space-y-3">
        {players.map((player) => {
          const style = LEVEL_STYLES[player.level] ?? LEVEL_STYLES.ok
          const isOpen = expanded === player.player_id
          const recs = recommendations[player.player_id]
          return (
            <div key={player.player_id} className="border rounded-lg bg-white shadow-sm">
              <button
                onClick={() => toggle(player)}
                className="w-full flex items-center gap-3 p-4 text-left"
              >
                <span className={`px-2 py-0.5 rounded text-xs font-semibold ${style.badge}`}>
                  {style.label}
                </span>
                <span className="font-semibold">{player.player_name}</span>
                <span className="text-sm text-gray-500">
                  score {player.score} · {player.data_sessions} sessioni
                  {player.last_data_date ? ` · ultimo dato ${player.last_data_date}` : ''}
                </span>
                <span className="ml-auto">
                  {isOpen ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                </span>
              </button>
```

with:

```tsx
      <div className="space-y-3">
        {players.map((player) => {
          const isOpen = expanded === player.player_id
          const recs = recommendations[player.player_id]
          return (
            <div key={player.player_id} className="border rounded-lg bg-white shadow-sm">
              <div className="flex items-center gap-3 p-4">
                <span className="font-semibold">{player.player_name}</span>
                <span className="text-xs text-gray-400">
                  {player.data_sessions} sessioni
                  {player.last_data_date ? ` · ultimo dato ${player.last_data_date}` : ''}
                </span>
              </div>
              <div className="px-4 pb-3">
                <ReadinessCard playerId={player.player_id} variant="full" />
              </div>
              <button
                onClick={() => toggle(player)}
                className="w-full flex items-center gap-3 px-4 pb-4 text-left"
              >
                <span className="text-sm font-medium text-gray-600">Consigli & confronto squadra</span>
                <span className="ml-auto">
                  {isOpen ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                </span>
              </button>
```

Remove the now-unused `LEVEL_STYLES` constant (lines 18–22).

Add the import (after the `lucide-react` import):

```tsx
import ReadinessCard from '@/components/readiness/ReadinessCard'
```

Replace the aggregate chips (current lines 99–110, drop the old-engine `Alto`/`Attenzione` tallies, keep the plain assessed count):

```tsx
      <div className="flex items-center gap-4 mb-6">
        <div className="flex gap-3">
          <span className="px-3 py-1 rounded-full bg-gray-100 text-gray-700 text-sm font-medium">
            Valutati: {overview.players_assessed}
          </span>
        </div>
```

- [ ] **Step 2: Type-check and manual verify**

Run: `cd frontend && npx tsc --noEmit`
Then: `npm run dev`, open `/monitoring`, confirm each player row shows the semaforo+factors+forecast instead of a score/Alto-Attenzione-Ok badge, and the "Consigli & confronto squadra" expand still works unchanged.

- [ ] **Step 3: Commit**

```bash
git add frontend/app/monitoring/page.tsx
git commit -m "feat(monitoring): replace heuristic score badge with ReadinessCard"
```

---

### Task 8: Integrate into `frontend/components/wellness/HeatmapGrid.tsx`

`HeatmapCell.athlete_id` is already the pseudonymous BFF id (same `sessions_wellness.Athlete.athlete_id` column used by `honest_insights.py`), so this uses the `athleteId` prop directly — no resolution round-trip needed. Uses `variant="compact"` (no forecast chart) since a team grid can render 20+ cells at once.

**Files:**
- Modify: `frontend/components/wellness/HeatmapGrid.tsx`

- [ ] **Step 1: Replace the risk_severity badge/tooltip with ReadinessCard**

Replace (current lines 63–82):

```tsx
              <div className="flex items-center gap-1">
                <span className="text-xs font-semibold uppercase">{cell.risk_severity ?? 'n/a'}</span>
                {cell.risk_severity && (
                  <InfoTooltip
                    content={
                      <div>
                        <p className="mb-2 font-semibold">Livello di Rischio</p>
                        <ul className="space-y-1 text-xs">
                          <li><strong className="text-[#27500A]">LOW:</strong> Rischio basso, atleta in buone condizioni</li>
                          <li><strong className="text-[#633806]">MEDIUM:</strong> Rischio medio, monitorare attentamente</li>
                          <li><strong className="text-[#854F0B]">HIGH:</strong> Rischio alto, considerare riduzione del carico</li>
                          <li><strong className="text-[#791F1F]">CRITICAL:</strong> Rischio critico, richiede intervento immediato</li>
                        </ul>
                      </div>
                    }
                    position="left"
                    size="sm"
                  />
                )}
              </div>
```

with:

```tsx
              <ReadinessCard athleteId={cell.athlete_id} variant="compact" className="!border-0 !bg-transparent !p-0" />
```

Since the severity badge is gone, the card's own background/border now drives the tile styling, so drop the old severity-derived wrapper class too — replace (current line 49–54):

```tsx
        const severityClass =
          (cell.risk_severity && severityColor[cell.risk_severity]) || 'border-[#C8DDF4] bg-[#E6F1FB] text-[#0C447C]'
        return (
          <div
            key={cell.athlete_id}
            className={`flex flex-col rounded-xl border ${severityClass} p-4 shadow-sm transition hover:-translate-y-1`}
          >
```

with:

```tsx
        return (
          <div
            key={cell.athlete_id}
            className="flex flex-col rounded-xl border border-[#D3D1C7] bg-white p-4 shadow-sm transition hover:-translate-y-1"
          >
```

Remove the now-unused `severityColor` constant (lines 13–18) and the `InfoTooltip`-based risk explanation is superseded — the component still uses `InfoTooltip` elsewhere (Readiness/Δ/alerts), so keep the import.

Also fix the drill-down link, which currently points at the wrong route (`/players/…` instead of `/athletes/…` — `athlete_id` is not a valid player route param). Replace (current line 130):

```tsx
                href={`/players/${cell.athlete_id}`}
```

with:

```tsx
                href={`/athletes/${cell.athlete_id}`}
```

Add the import (top of file, after the `InfoTooltip` import):

```tsx
import ReadinessCard from '@/components/readiness/ReadinessCard'
```

- [ ] **Step 2: Type-check and manual verify**

Run: `cd frontend && npx tsc --noEmit`
Then: `npm run dev`, open the wellness team heatmap, confirm each tile shows a compact semaforo (no forecast chart) instead of the LOW/MEDIUM/HIGH/CRITICAL badge, and "Apri Athlete 360" now navigates to `/athletes/{id}`.

- [ ] **Step 3: Commit**

```bash
git add frontend/components/wellness/HeatmapGrid.tsx
git commit -m "feat(wellness): replace risk_severity badge with compact ReadinessCard"
```

---

### Task 9: Integrate into `frontend/app/athletes/[athleteId]/page.tsx`

This is the drill-down target `InsightCardRead.drill_down_url` already points to (`/athletes/{athlete_id}`). Add a new full-variant `ReadinessCard` section; the existing Readiness Trend / Feature Snapshot / Alerts sections stay as-is (different, older readiness system — not in scope, left for a later pass).

**Files:**
- Modify: `frontend/app/athletes/[athleteId]/page.tsx`

- [ ] **Step 1: Add the section**

Insert immediately after the opening `<div className="space-y-6">` of the `tab === 'wellness'` block (current line 173), i.e. as the first section, before the existing "Readiness Trend" `<section>` (current line 174):

```tsx
          <section className="rounded-lg border border-gray-200 bg-white p-5 shadow-sm">
            <header className="mb-4">
              <h2 className="text-sm font-semibold uppercase tracking-wide" style={{ color: accentColor }}>
                Readiness (BFF)
              </h2>
            </header>
            <ReadinessCard athleteId={params.athleteId} variant="full" />
          </section>

```

Add the import (after the `useTheme` import):

```tsx
import ReadinessCard from '@/components/readiness/ReadinessCard'
```

- [ ] **Step 2: Type-check and manual verify**

Run: `cd frontend && npx tsc --noEmit`
Then: `npm run dev`, open `/athletes/{an existing athlete_id}`, confirm the new "Readiness (BFF)" section renders above the legacy "Readiness Trend" chart without breaking the existing tabs.

- [ ] **Step 3: Commit**

```bash
git add "frontend/app/athletes/[athleteId]/page.tsx"
git commit -m "feat(athlete360): add honest readiness/forecast section"
```

---

### Task 10: Integrate into `frontend/app/players/[id]/progress/page.tsx`

This server component currently renders "Injury risk" + a bare probability percentage. It is not linked from any nav today but is a live, directly-navigable route, so it's in scope for the "no consumer left behind" criterion.

**Files:**
- Modify: `frontend/app/players/[id]/progress/page.tsx`

- [ ] **Step 1: Replace the Injury risk card**

Replace (current lines 191–202):

```tsx
        <div className="border rounded-xl p-4 bg-white shadow-sm">
          <h2 className="text-sm font-semibold mb-2">Injury risk</h2>
          <div
            className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${levelColor(snapshot.injury.level)}`}
          >
            {snapshot.injury.level.toUpperCase()}
          </div>
          <p className="mt-2 text-sm text-gray-600">
            Probability: {(snapshot.injury.probability * 100).toFixed(1)}%
          </p>
        </div>
```

with:

```tsx
        <div className="border rounded-xl p-4 bg-white shadow-sm">
          <h2 className="text-sm font-semibold mb-2">Readiness</h2>
          <ReadinessCard playerId={String(snapshot.player_id)} variant="full" />
        </div>
```

Add the import at the top of the file (after `import React from "react"`):

```tsx
import ReadinessCard from "@/components/readiness/ReadinessCard";
```

Update the header subtitle (current line 181, still says "Injury risk"):

```tsx
          <p className="text-sm text-gray-500">
            Readiness + technical, tactical and psychological progress
          </p>
```

Note: `ReadinessCard` has a `'use client'` directive; it can be rendered as a child of this server component without further changes (standard Next.js App Router composition).

The `levelColor` function (lines 62–73) becomes unused by this change — leave it in place only if still referenced by the technical/tactical/psychological blocks below; if not (check: those blocks use `trendColor`, not `levelColor`), delete `levelColor` too.

- [ ] **Step 2: Type-check and manual verify**

Run: `cd frontend && npx tsc --noEmit`
Then: `npm run dev`, open `/players/{id}/progress`, confirm "Readiness" section renders `ReadinessCard`, and no "Injury risk" text or bare probability % remains.

- [ ] **Step 3: Commit**

```bash
git add "frontend/app/players/[id]/progress/page.tsx"
git commit -m "feat(player-progress): replace injury risk card with ReadinessCard"
```

---

### Task 11: Remove dead file `page-enhanced.tsx`

`frontend/app/players/[id]/dashboard/page-enhanced.tsx` is not a valid Next.js route segment name (the real route is the sibling `page.tsx`, which does not show any risk value) and is not imported anywhere. It still literally contains "Rischio Sovraccarico" + a bare probability percentage, so a code scan (acceptance criterion 1) would flag it. Since it's unreachable dead code duplicating the real page, delete it rather than fix it.

**Files:**
- Delete: `frontend/app/players/[id]/dashboard/page-enhanced.tsx`

- [ ] **Step 1: Confirm it's unreferenced**

Run: `cd frontend && grep -rn "page-enhanced" app components lib 2>/dev/null`
Expected: no output (already confirmed during planning discovery).

- [ ] **Step 2: Delete and commit**

```bash
git rm "frontend/app/players/[id]/dashboard/page-enhanced.tsx"
git commit -m "chore: remove unrouted dead dashboard variant showing fabricated risk %"
```

---

### Task 12: Copy fixes — home card + guide modals

Removes remaining "rischio"/"injury risk" wording from static help copy that referenced the systems being replaced.

**Files:**
- Modify: `frontend/app/page.tsx`
- Modify: `frontend/components/ml/MLPredictiveGuideModal.tsx`
- Modify: `frontend/components/wellness/WellnessGuideModal.tsx`

- [ ] **Step 1: Home module card**

In `frontend/app/page.tsx`, replace (current line 121):

```tsx
        description: 'Rischio overload, explainability e monitoraggio trend.',
```

with:

```tsx
        description: 'Readiness, proiezioni e monitoraggio trend.',
```

- [ ] **Step 2: ML Predictive guide modal**

In `frontend/components/ml/MLPredictiveGuideModal.tsx`, replace the "3. Monitoraggio Rischio (euristico)" section (current lines ~57–68, the `<section>` starting with `<h3 className="font-semibold text-red-900">3. Monitoraggio Rischio (euristico)</h3>`) with:

```tsx
          <section className="rounded-xl border border-gray-200 bg-blue-50/60 p-4">
            <h3 className="font-semibold text-blue-900">3. Readiness & proiezione</h3>
            <p className="mt-2 text-sm text-blue-900">
              Lo stato di readiness e i fattori individuali sono calcolati server-side, mai nel
              browser. La proiezione mostra un intervallo, non un valore certo, e appare solo dopo
              un backtest superato.
            </p>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-blue-800">
              <li><strong>Pronto / Da monitorare / Attenzione richiesta:</strong> stato calcolato dal servizio readiness</li>
              <li><strong>Baseline in costruzione:</strong> servono ancora giorni di dati individuali</li>
              <li><strong>Dati insufficienti:</strong> nessuno stato affidabile ancora disponibile</li>
            </ul>
          </section>
```

Replace the line still referencing "injury risk" (current line ~92, inside "Suggerimenti rapidi"):

```tsx
              <li>Monitora injury risk settimanalmente per prevenire infortuni</li>
```

with:

```tsx
              <li>Controlla la readiness settimanalmente per anticipare cali di forma</li>
```

- [ ] **Step 3: Wellness guide modal**

In `frontend/components/wellness/WellnessGuideModal.tsx`, replace the "4. Livello di Rischio" section (current lines ~60–...) heading and bullet copy to describe the new semaforo states instead of LOW/MEDIUM/HIGH/CRITICAL:

```tsx
          <section className="rounded-xl border border-[#CFE1BA] bg-[#EAF3DE] p-4">
            <h3 className="font-semibold text-[#27500A]">4. Stato di Readiness</h3>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-[#27500A]">
              <li>
                <strong>Pronto:</strong> atleta in condizioni ottimali
              </li>
              <li>
                <strong>Da monitorare:</strong> qualche segnale da tenere d&apos;occhio
              </li>
              <li>
                <strong>Attenzione richiesta:</strong> più segnali concordanti, valutare il carico
              </li>
              <li>
                <strong>Baseline in costruzione / Dati insufficienti:</strong> non c&apos;è ancora abbastanza storico per l&apos;atleta
              </li>
```

Keep the closing `</ul></section>` structure that follows in the file unchanged (only the four `<li>` bullets and the `<h3>` text change).

- [ ] **Step 4: Type-check and manual verify**

Run: `cd frontend && npx tsc --noEmit`
Then grep for leftover forbidden phrases: `grep -rn "Rischio\|injury risk\|Injury Risk" frontend/app frontend/components --include=*.tsx` — expected: no remaining matches outside of intentionally-kept, non-risk uses (there should be none left after this plan).

- [ ] **Step 5: Commit**

```bash
git add frontend/app/page.tsx frontend/components/ml/MLPredictiveGuideModal.tsx frontend/components/wellness/WellnessGuideModal.tsx
git commit -m "docs(frontend): update help copy to describe readiness states, not risk %"
```

---

### Task 13: Update stale Playwright test

**Files:**
- Modify: `frontend/tests/e2e/ml-predictive.spec.ts`
- Modify: `frontend/components/readiness/ReadinessSemaforo.tsx` (add a `data-testid` hook)

- [ ] **Step 1: Add a stable test hook to the semaforo**

In `frontend/components/readiness/ReadinessSemaforo.tsx`, add `data-testid="readiness-semaforo"` to the root badge `div` (the one with `role="status"`):

```tsx
      <div
        className={`inline-flex w-fit items-center gap-2 rounded-full border px-3 py-1 text-sm font-semibold ${style.className}`}
        role="status"
        data-testid="readiness-semaforo"
      >
```

- [ ] **Step 2: Replace the stale test**

In `frontend/tests/e2e/ml-predictive.spec.ts`, replace the `'should display injury risk when available'` test (current lines 110–129) with:

```typescript
  test('should display readiness semaforo instead of a bare risk percentage', async ({ page }) => {
    await page.waitForTimeout(2000)

    const select = page.locator('select')
    const options = await select.locator('option').all()

    if (options.length <= 1) {
      test.skip()
      return
    }

    await select.selectOption({ index: 1 })
    await page.waitForTimeout(3000)

    const semaforo = page.locator('[data-testid="readiness-semaforo"]')
    await expect(semaforo).toBeVisible({ timeout: 10000 })

    await expect(page.locator('text=Injury Risk')).toHaveCount(0)
    await expect(page.locator('text=Injury risk')).toHaveCount(0)
  })
```

- [ ] **Step 3: Run the e2e test**

Run: `cd frontend && npx playwright test ml-predictive.spec.ts -g "readiness semaforo"`
Expected: PASS (requires the dev stack running per the existing Playwright config; if the suite requires a live backend/DB that isn't available in this environment, at minimum confirm the file has no TypeScript/syntax errors via `npx tsc --noEmit` and note in the task that live e2e execution is deferred to CI).

- [ ] **Step 4: Commit**

```bash
git add frontend/components/readiness/ReadinessSemaforo.tsx frontend/tests/e2e/ml-predictive.spec.ts
git commit -m "test(e2e): assert readiness semaforo replaces injury risk text"
```

---

## Final acceptance sweep

After all 13 tasks are committed, run this before calling Fase 1 done:

```bash
grep -rn "Rischio %\|rischio infortunio\|Injury [Rr]isk\|injury.probability\|overload_risk" frontend/app frontend/components --include=*.tsx --include=*.ts
```

Expected: no output. If anything remains, it's a surface this plan missed — add a task rather than hand-patching it.
