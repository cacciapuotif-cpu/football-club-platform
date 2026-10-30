"""Athlete recommendation engine.

Turns risk_monitor rule results and team benchmarks into actionable,
plain-language advice for athletes and coaches. Same philosophy as the
risk engine: every recommendation carries the evidence that produced it.
"""

from __future__ import annotations

import statistics
from typing import Any
from uuid import UUID

from app.services.risk_monitor import PlayerRiskAssessment
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

# Metrics compared against the team, with the advice used when the player
# sits clearly below the team median (ratio < LOW_VS_TEAM).
TEAM_METRICS = {
    "total_distance": {
        "label": "distanza per sessione",
        "unit": "km",
        "advice_low": "Volume di corsa sotto la squadra: aggiungi lavoro aerobico progressivo (fartlek, ripetute medie) per aumentare il fiato.",
    },
    "top_speed": {
        "label": "velocità massima",
        "unit": "km/h",
        "advice_low": "Velocità di punta sotto la squadra: inserisci sprint brevi (10-30 m) a inizio seduta, a gambe fresche.",
    },
    "hsr": {
        "label": "corsa ad alta intensità",
        "unit": "m",
        "advice_low": "Pochi metri ad alta intensità rispetto alla squadra: lavora su ripetute ad alta velocità per migliorare la capacità di ripetere gli sforzi.",
    },
    "touches_per_min": {
        "label": "tocchi al minuto",
        "unit": "",
        "advice_low": "Coinvolgimento tecnico sotto la squadra: cerca più partecipazione nei possessi e aggiungi lavoro tecnico individuale.",
    },
    "work_rate": {
        "label": "work rate",
        "unit": "m/min",
        "advice_low": "Intensità media sotto la squadra: aumenta il ritmo nelle esercitazioni, obiettivo alzare i metri al minuto.",
    },
}

LOW_VS_TEAM = 0.85  # below 85% of team median triggers advice
RECENT_SESSIONS = 5
OBJECTIVE_HOME_MAX_CARDS = 10


async def team_benchmarks(
    session: AsyncSession,
    player_id: UUID,
) -> dict[str, dict[str, Any]]:
    """Player recent medians vs teammates' medians for TEAM_METRICS.

    Uses each player's median over their own sessions so squad size or
    attendance differences do not skew the comparison.
    """
    rows = (
        await session.execute(
            text("""
                WITH team AS (
                    SELECT team_id FROM players WHERE id = :player_id
                ),
                per_player AS (
                    SELECT
                        f.player_id,
                        percentile_cont(0.5) WITHIN GROUP (ORDER BY f.total_distance) AS total_distance,
                        percentile_cont(0.5) WITHIN GROUP (ORDER BY f.top_speed) AS top_speed,
                        percentile_cont(0.5) WITHIN GROUP (ORDER BY f.hsr) AS hsr,
                        percentile_cont(0.5) WITHIN GROUP (ORDER BY f.touches_per_min) AS touches_per_min,
                        percentile_cont(0.5) WITHIN GROUP (ORDER BY f.work_rate) AS work_rate
                    FROM player_daily_features f
                    JOIN players p ON p.id = f.player_id
                    WHERE p.team_id = (SELECT team_id FROM team)
                    GROUP BY f.player_id
                )
                SELECT player_id, total_distance, top_speed, hsr, touches_per_min, work_rate
                FROM per_player
            """),
            {"player_id": str(player_id)},
        )
    ).fetchall()

    if not rows:
        return {}

    result: dict[str, dict[str, Any]] = {}
    metric_index = {"total_distance": 1, "top_speed": 2, "hsr": 3, "touches_per_min": 4, "work_rate": 5}
    for metric, idx in metric_index.items():
        player_value = None
        teammates = []
        for row in rows:
            if row[idx] is None:
                continue
            if str(row[0]) == str(player_id):
                player_value = float(row[idx])
            else:
                teammates.append(float(row[idx]))
        if player_value is None or len(teammates) < 3:
            continue
        team_median = statistics.median(teammates)
        result[metric] = {
            "player": round(player_value, 2),
            "team_median": round(team_median, 2),
            "ratio": round(player_value / team_median, 2) if team_median else None,
        }
    return result


def _recommendations_from_rules(assessment: PlayerRiskAssessment) -> list[dict[str, Any]]:
    recs: list[dict[str, Any]] = []
    for rule in assessment.rules:
        if not rule.triggered:
            continue
        if rule.rule == "acwr_zone" and rule.value is not None:
            if rule.value > 1.3:
                recs.append({
                    "area": "carico",
                    "priority": "high" if rule.value > 1.5 else "medium",
                    "audience": "athlete",
                    "message": "Carico acuto alto rispetto al tuo storico: 48h di scarico attivo (mobilità, bici leggera), sonno 8h+, evita lavori massimali.",
                    "coach_note": f"ACWR {rule.value:.2f}: ridurre volume ad alta intensità nella prossima seduta.",
                    "evidence": rule.detail,
                })
            elif rule.value < 0.8:
                recs.append({
                    "area": "carico",
                    "priority": "medium",
                    "audience": "athlete",
                    "message": "Stai allenandoti meno del tuo standard: riprendi gradualmente, aumento del carico max 10% a settimana per ricostruire la base aerobica.",
                    "coach_note": f"ACWR {rule.value:.2f}: reintegro progressivo, evitare picchi improvvisi al rientro.",
                    "evidence": rule.detail,
                })
        elif rule.rule == "touch_symmetry_shift":
            recs.append({
                "area": "asimmetria",
                "priority": "high" if rule.weight >= 30 else "medium",
                "audience": "athlete",
                "message": "L'uso dei due piedi è cambiato rispetto al tuo solito: potenzia la catena muscolare del lato meno usato (affondi, ponti monopodalici) e segnala subito eventuali fastidi.",
                "coach_note": "Variazione simmetria tocchi vs baseline: verificare compensi o fastidi monolaterali, inserire lavoro tecnico bilaterale.",
                "evidence": rule.detail,
            })
        elif rule.rule == "external_load_spike":
            recs.append({
                "area": "recupero",
                "priority": "medium",
                "audience": "athlete",
                "message": "Ultima sessione molto più intensa del tuo solito: cura il recupero (idratazione, stretching, sonno) nelle prossime 24-48h.",
                "coach_note": "Picco di carico esterno: valutare seduta rigenerante.",
                "evidence": rule.detail,
            })
        elif rule.rule in ("fatigue_deviation", "doms_deviation"):
            recs.append({
                "area": "recupero",
                "priority": "medium",
                "audience": "athlete",
                "message": "Fatica/indolenzimento sopra il tuo standard: privilegia recupero attivo e sonno; se persiste oltre 48h parlane con lo staff.",
                "coach_note": "Wellness in peggioramento vs baseline: monitorare e alleggerire se conferma domani.",
                "evidence": rule.detail,
            })
    return recs


def _recommendations_from_team(benchmarks: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    recs: list[dict[str, Any]] = []
    for metric, comparison in benchmarks.items():
        ratio = comparison.get("ratio")
        if ratio is None or ratio >= LOW_VS_TEAM:
            continue
        spec = TEAM_METRICS[metric]
        recs.append({
            "area": "sviluppo",
            "priority": "low",
            "audience": "athlete",
            "message": spec["advice_low"],
            "coach_note": f"{spec['label'].capitalize()}: {comparison['player']} vs mediana squadra {comparison['team_median']} {spec['unit']}".strip(),
            "evidence": f"{spec['label']} al {ratio:.0%} della mediana squadra",
        })
    return recs


async def team_objective_insights(
    session: AsyncSession,
    team_id: UUID | None,
    organization_id: UUID,
    *,
    limit: int = OBJECTIVE_HOME_MAX_CARDS,
) -> list[dict[str, Any]]:
    """Reuse the existing team-comparison gate for the home feed.

    This is deliberately a presentation adapter over the same objective
    metrics and ``LOW_VS_TEAM`` threshold used by the player detail. It does
    not emit the informational fallback from ``build_recommendations``.
    """

    rows = list(
        (
            await session.execute(
                text(
                    """
                    SELECT p.id AS player_id, p.team_id, team.name AS team_name,
                           a.athlete_id,
                           p.first_name, p.last_name,
                           percentile_cont(0.5) WITHIN GROUP
                             (ORDER BY f.total_distance) AS total_distance,
                           percentile_cont(0.5) WITHIN GROUP
                             (ORDER BY f.top_speed) AS top_speed,
                           percentile_cont(0.5) WITHIN GROUP
                             (ORDER BY f.hsr) AS hsr,
                           percentile_cont(0.5) WITHIN GROUP
                             (ORDER BY f.touches_per_min) AS touches_per_min,
                           percentile_cont(0.5) WITHIN GROUP
                             (ORDER BY f.work_rate) AS work_rate
                    FROM players AS p
                    JOIN athletes AS a
                      ON a.player_id = p.id
                     AND a.tenant_id = :organization_id
                     AND a.status = 'active'
                    JOIN teams AS team
                      ON team.id = p.team_id
                     AND team.organization_id = :organization_id
                    JOIN player_daily_features AS f ON f.player_id = p.id
                    WHERE p.organization_id = :organization_id
                      AND (
                        CAST(:team_id AS uuid) IS NULL
                        OR p.team_id = CAST(:team_id AS uuid)
                      )
                      AND p.is_active
                    GROUP BY p.id, p.team_id, team.name, a.athlete_id,
                             p.first_name, p.last_name
                    ORDER BY p.id
                    """
                ),
                {
                    "team_id": team_id,
                    "organization_id": organization_id,
                },
            )
        ).mappings()
    )
    if not rows or limit <= 0:
        return []

    candidates: list[dict[str, Any]] = []
    for row in rows:
        comparisons: dict[str, dict[str, Any]] = {}
        for metric in TEAM_METRICS:
            value = row[metric]
            teammates = [
                float(other[metric])
                for other in rows
                if other["player_id"] != row["player_id"]
                and other["team_id"] == row["team_id"]
                and other[metric] is not None
            ]
            if value is None or len(teammates) < 3:
                continue
            team_median = statistics.median(teammates)
            comparisons[metric] = {
                "player": round(float(value), 2),
                "team_median": round(team_median, 2),
                "ratio": round(float(value) / team_median, 2)
                if team_median
                else None,
            }

        for recommendation in _recommendations_from_team(comparisons):
            metric = next(
                (
                    code
                    for code, comparison in comparisons.items()
                    if recommendation["evidence"].startswith(
                        TEAM_METRICS[code]["label"]
                    )
                ),
                None,
            )
            if metric is None:
                continue
            ratio = comparisons[metric]["ratio"]
            candidates.append(
                {
                    "athlete_id": row["athlete_id"],
                    "athlete_name": (
                        f"{str(row['first_name'])[:1]}. {row['last_name']}"
                    ).strip(),
                    "team_name": row["team_name"],
                    "metric": metric,
                    "priority": recommendation["priority"],
                    "message": recommendation["message"],
                    "coach_note": recommendation["coach_note"],
                    "evidence": recommendation["evidence"],
                    "ratio": ratio,
                    "drill_down_url": "/monitoring",
                }
            )

    candidates.sort(
        key=lambda item: (
            item["ratio"] if item["ratio"] is not None else float("inf"),
            str(item["athlete_id"]),
            item["metric"],
        )
    )
    return candidates[:limit]


async def build_recommendations(
    session: AsyncSession,
    assessment: PlayerRiskAssessment,
) -> dict[str, Any]:
    """Full advice package for one player: rules + team comparison."""
    benchmarks = await team_benchmarks(session, assessment.player_id)

    recs = _recommendations_from_rules(assessment)
    recs.extend(_recommendations_from_team(benchmarks))

    if not recs:
        recs.append({
            "area": "conferma",
            "priority": "info",
            "audience": "athlete",
            "message": "Nessun segnale di attenzione: continua così e mantieni la costanza nei check-in wellness.",
            "coach_note": "Nessuna azione richiesta.",
            "evidence": f"{assessment.data_sessions} sessioni analizzate, score {assessment.score}.",
        })

    priority_order = {"high": 0, "medium": 1, "low": 2, "info": 3}
    recs.sort(key=lambda r: priority_order.get(r["priority"], 9))

    return {
        "player_id": str(assessment.player_id),
        "player_name": assessment.player_name,
        "risk_score": assessment.score,
        "risk_level": assessment.level,
        "team_comparison": benchmarks,
        "recommendations": recs,
    }
