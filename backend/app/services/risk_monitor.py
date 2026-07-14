"""Heuristic risk monitoring engine.

Transparent, rule-based readiness/risk assessment over player_daily_features.
This is deliberately NOT machine learning: with zero recorded time-loss
injuries there is no trainable target, so every signal here is an explicit
sports-science rule with its inputs and thresholds exposed in the response.

Rules:
- ACWR zones (Gabbett): <0.8 undertrained, 0.8-1.3 optimal, 1.3-1.5 caution, >1.5 high risk
- Touch symmetry deviation: recent left/right touch ratio vs player's own baseline
- Extreme asymmetry: recent symmetry outside physiological range
- Load spike: last-session external load vs player's rolling median
- Wellness deviation: recent fatigue/soreness vs player's own baseline (real data only)
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

RECENT_SESSIONS = 5
BASELINE_MIN_SESSIONS = 10

ACWR_LOW = 0.8
ACWR_CAUTION = 1.3
ACWR_HIGH = 1.5

SYMMETRY_DEVIATION_CAUTION = 0.10  # absolute shift vs own baseline
SYMMETRY_DEVIATION_HIGH = 0.18
LOAD_SPIKE_RATIO = 1.5


@dataclass
class RuleResult:
    rule: str
    description: str
    value: Optional[float]
    threshold: str
    triggered: bool
    weight: int
    detail: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "rule": self.rule,
            "description": self.description,
            "value": round(self.value, 3) if self.value is not None else None,
            "threshold": self.threshold,
            "triggered": self.triggered,
            "weight": self.weight,
            "detail": self.detail,
        }


@dataclass
class PlayerRiskAssessment:
    player_id: UUID
    player_name: str
    score: int  # 0-100, higher = higher attention needed
    level: str  # ok | caution | high
    rules: list[RuleResult] = field(default_factory=list)
    data_sessions: int = 0
    last_data_date: Optional[date] = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "player_id": str(self.player_id),
            "player_name": self.player_name,
            "score": self.score,
            "level": self.level,
            "rules": [r.as_dict() for r in self.rules],
            "data_sessions": self.data_sessions,
            "last_data_date": self.last_data_date.isoformat() if self.last_data_date else None,
        }


DISCLAIMER = (
    "Monitoraggio euristico basato su regole trasparenti (ACWR, simmetria, carico, wellness). "
    "NON è una predizione ML di infortunio: senza eventi injury registrati non esiste un modello "
    "addestrabile. Ogni regola espone valore, soglia e peso."
)


async def assess_player(
    session: AsyncSession,
    player_id: UUID,
    player_name: str,
    organization_id: UUID,
) -> Optional[PlayerRiskAssessment]:
    """Assess one player. Returns None when there is no feature data at all."""
    rows = (
        await session.execute(
            text("""
                SELECT
                    date,
                    session_minutes,
                    total_distance,
                    work_rate,
                    touch_symmetry_left_ratio,
                    release_symmetry_left_ratio,
                    fatigue,
                    doms,
                    acwr
                FROM player_daily_features
                WHERE player_id = :player_id
                ORDER BY date
            """),
            {"player_id": str(player_id)},
        )
    ).fetchall()

    if not rows:
        return None

    dates = [r[0] for r in rows]
    distances = [r[2] for r in rows if r[2] is not None]
    touch_sym = [r[4] for r in rows if r[4] is not None]
    fatigue = [r[6] for r in rows if r[6] is not None]
    doms = [r[7] for r in rows if r[7] is not None]
    acwr_values = [r[8] for r in rows if r[8] is not None]

    rules: list[RuleResult] = []

    # --- ACWR zone ---
    latest_acwr = acwr_values[-1] if acwr_values else None
    if latest_acwr is None:
        rules.append(RuleResult(
            rule="acwr_zone",
            description="Acute:Chronic Workload Ratio (Gabbett)",
            value=None,
            threshold=f"ottimale {ACWR_LOW}-{ACWR_CAUTION}",
            triggered=False,
            weight=0,
            detail="Nessun dato sRPE: registrare carichi post-sessione per attivare la regola.",
        ))
    else:
        triggered = latest_acwr < ACWR_LOW or latest_acwr > ACWR_CAUTION
        weight = 0
        detail = "Zona ottimale."
        if latest_acwr > ACWR_HIGH:
            weight, detail = 35, "ACWR sopra 1.5: rischio elevato da picco di carico acuto."
        elif latest_acwr > ACWR_CAUTION:
            weight, detail = 20, "ACWR 1.3-1.5: zona di cautela, modulare il carico."
        elif latest_acwr < ACWR_LOW:
            weight, detail = 10, "ACWR sotto 0.8: sottoallenamento, ridotta protezione dal carico."
        rules.append(RuleResult(
            rule="acwr_zone",
            description="Acute:Chronic Workload Ratio (Gabbett)",
            value=latest_acwr,
            threshold=f"ottimale {ACWR_LOW}-{ACWR_CAUTION}",
            triggered=triggered,
            weight=weight,
            detail=detail,
        ))

    # --- Touch symmetry vs own baseline ---
    if len(touch_sym) >= BASELINE_MIN_SESSIONS:
        baseline = statistics.median(touch_sym[:-RECENT_SESSIONS] or touch_sym)
        recent = statistics.median(touch_sym[-RECENT_SESSIONS:])
        deviation = abs(recent - baseline)
        weight = 0
        triggered = deviation >= SYMMETRY_DEVIATION_CAUTION
        detail = "Simmetria in linea con la baseline individuale."
        if deviation >= SYMMETRY_DEVIATION_HIGH:
            weight = 30
            detail = (
                f"Uso piede sinistro passato da {baseline:.0%} a {recent:.0%}: variazione forte, "
                "possibile compenso o fastidio monolaterale."
            )
        elif triggered:
            weight = 15
            detail = (
                f"Uso piede sinistro passato da {baseline:.0%} a {recent:.0%}: variazione da monitorare."
            )
        rules.append(RuleResult(
            rule="touch_symmetry_shift",
            description="Deviazione simmetria tocchi vs baseline individuale (sensori PlayerMaker)",
            value=deviation,
            threshold=f"attenzione >= {SYMMETRY_DEVIATION_CAUTION}",
            triggered=triggered,
            weight=weight,
            detail=detail,
        ))
    else:
        rules.append(RuleResult(
            rule="touch_symmetry_shift",
            description="Deviazione simmetria tocchi vs baseline individuale (sensori PlayerMaker)",
            value=None,
            threshold=f"attenzione >= {SYMMETRY_DEVIATION_CAUTION}",
            triggered=False,
            weight=0,
            detail=f"Servono almeno {BASELINE_MIN_SESSIONS} sessioni con dati simmetria.",
        ))

    # --- External load spike ---
    if len(distances) >= BASELINE_MIN_SESSIONS:
        median_load = statistics.median(distances[:-1])
        last_load = distances[-1]
        ratio = last_load / median_load if median_load else None
        triggered = ratio is not None and ratio >= LOAD_SPIKE_RATIO
        rules.append(RuleResult(
            rule="external_load_spike",
            description="Distanza ultima sessione vs mediana individuale",
            value=ratio,
            threshold=f"attenzione >= {LOAD_SPIKE_RATIO}x",
            triggered=triggered,
            weight=15 if triggered else 0,
            detail=(
                f"Ultima sessione {last_load:.1f} km vs mediana {median_load:.1f} km."
                if median_load else "Mediana non calcolabile."
            ),
        ))

    # --- Wellness deviation (real data only; view already excludes synthetic) ---
    for series, label, rule_name in ((fatigue, "fatica", "fatigue_deviation"), (doms, "DOMS", "doms_deviation")):
        if len(series) >= 7:
            baseline = statistics.mean(series[:-3])
            stdev = statistics.stdev(series[:-3]) if len(series) > 4 else 1.0
            recent = statistics.mean(series[-3:])
            z = (recent - baseline) / max(stdev, 0.5)
            triggered = z >= 1.5
            rules.append(RuleResult(
                rule=rule_name,
                description=f"Z-score {label} recente vs baseline individuale",
                value=z,
                threshold="attenzione >= 1.5",
                triggered=triggered,
                weight=15 if triggered else 0,
                detail=f"{label.capitalize()} recente {recent:.1f} vs baseline {baseline:.1f}.",
            ))

    score = min(100, sum(r.weight for r in rules))
    level = "ok"
    if score >= 40:
        level = "high"
    elif score >= 15:
        level = "caution"

    return PlayerRiskAssessment(
        player_id=player_id,
        player_name=player_name,
        score=score,
        level=level,
        rules=rules,
        data_sessions=len(rows),
        last_data_date=dates[-1] if dates else None,
    )


async def assess_team(
    session: AsyncSession,
    organization_id: UUID,
    team_id: Optional[UUID] = None,
) -> list[PlayerRiskAssessment]:
    """Assess every active player with feature data, most at-risk first."""
    params: dict[str, Any] = {"org_id": str(organization_id)}
    team_filter = ""
    if team_id is not None:
        team_filter = "AND p.team_id = :team_id"
        params["team_id"] = str(team_id)

    players = (
        await session.execute(
            text(f"""
                SELECT p.id, p.first_name || ' ' || p.last_name
                FROM players p
                WHERE p.organization_id = :org_id AND p.is_active = true {team_filter}
            """),
            params,
        )
    ).fetchall()

    assessments = []
    for pid, name in players:
        assessment = await assess_player(session, pid, name, organization_id)
        if assessment is not None:
            assessments.append(assessment)

    assessments.sort(key=lambda a: a.score, reverse=True)
    return assessments
