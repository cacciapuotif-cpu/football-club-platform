"""
Generatore di dati wellness per tutti i giocatori presenti nel database.

Per ogni calciatore garantisce almeno 45 giorni consecutivi di misurazioni
giornaliere (>=30 come richiesto) popolando le tabelle `wellness_sessions`
e `wellness_metrics` con valori realistici e coerenti con il framework
di progress analytics.
"""

from __future__ import annotations

import asyncio
import random
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Iterable
from uuid import uuid4

from sqlalchemy import select

# Garantisce che `app` sia importabile anche eseguendo lo script direttamente
BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.database import async_session_maker, set_rls_context  # noqa: E402
from app.models.organization import Organization  # noqa: E402
from app.models.player import Player  # noqa: E402
from app.models.wellness_eav import WellnessMetric, WellnessSession  # noqa: E402


MIN_REQUIRED_DAYS = 30
TARGET_WINDOW_DAYS = 45  # garantiamo un buffer extra per il calcolo delle baseline

METRIC_UNITS = {
    "sleep_hours": "hours",
    "sleep_quality": "score",
    "stress": "score",
    "fatigue": "score",
    "soreness": "score",
    "mood": "score",
    "motivation": "score",
    "hydration": "score",
    "rpe_morning": "score",
    "body_weight_kg": "kg",
    "resting_hr_bpm": "bpm",
    "hrv_ms": "ms",
}


def clip(value: float, minimum: float, maximum: float) -> float:
    """Limita il valore nell'intervallo specificato restituendo un float."""
    return float(min(max(value, minimum), maximum))


def generate_metric_values(player: Player, session_date: date) -> dict[str, float]:
    """
    Genera un set coerente di metriche wellness per il giocatore e la data forniti.

    Usa un seed deterministico basato su player+data per evitare variazioni tra esecuzioni.
    """
    rnd = random.Random(f"{player.id}:{session_date.isoformat()}")

    weekday = session_date.weekday()
    is_training_day = weekday in {0, 2, 4}  # lunedì/mercoledì/venerdì
    is_match_day = weekday == 5  # sabato
    fatigue_base = 3.2 + (1.4 if is_training_day else 0.8 if is_match_day else 0.0)
    soreness_base = 2.6 + (1.0 if is_training_day else 0.5 if is_match_day else 0.0)
    stress_base = 3.3 + (0.7 if is_training_day else 0.4 if is_match_day else 0.2)

    fatigue = clip(rnd.gauss(fatigue_base, 0.9), 1, 10)
    soreness = clip(rnd.gauss(soreness_base, 0.8), 1, 10)
    stress = clip(rnd.gauss(stress_base, 0.7), 1, 10)

    sleep_hours = clip(rnd.gauss(7.6 - (fatigue - 4) * 0.2, 0.6), 4.5, 9.5)
    sleep_quality = clip(rnd.gauss(7.2 - (fatigue - 4) * 0.25, 0.8), 3, 10)
    mood = clip(rnd.gauss(7.8 - (fatigue - 4) * 0.35, 0.7), 3, 10)
    motivation = clip(rnd.gauss(7.5 - (fatigue - 4) * 0.25, 0.6), 3, 10)
    hydration = clip(rnd.gauss(7.6 - (stress - 3.5) * 0.2, 0.7), 2, 10)
    rpe_morning = clip(fatigue + rnd.uniform(-1.0, 1.0), 1, 10)

    base_weight = player.weight_kg or 72.0
    weight_variation = rnd.gauss(0, 0.6)
    body_weight = clip(base_weight + weight_variation, base_weight - 3.0, base_weight + 3.0)

    resting_hr = clip(rnd.gauss(55 + (fatigue - 4) * 2, 3.5), 48, 74)
    hrv = clip(rnd.gauss(74 - (fatigue - 4) * 3.2, 6), 45, 95)

    return {
        "sleep_hours": round(sleep_hours, 1),
        "sleep_quality": round(sleep_quality, 1),
        "stress": round(stress, 1),
        "fatigue": round(fatigue, 1),
        "soreness": round(soreness, 1),
        "mood": round(mood, 1),
        "motivation": round(motivation, 1),
        "hydration": round(hydration, 1),
        "rpe_morning": round(rpe_morning, 1),
        "body_weight_kg": round(body_weight, 1),
        "resting_hr_bpm": round(resting_hr, 0),
        "hrv_ms": round(hrv, 0),
    }


async def existing_session_dates(
    session,
    player_id,
    start_date: date,
    end_date: date,
) -> set[date]:
    """Ritorna l'insieme delle date già presenti per il giocatore nell'intervallo dato."""
    result = await session.execute(
        select(WellnessSession.date).where(
            WellnessSession.player_id == player_id,
            WellnessSession.date >= start_date,
            WellnessSession.date <= end_date,
        )
    )
    return set(result.scalars().all())


async def ensure_wellness_for_player(session, player: Player, dates: Iterable[date]) -> tuple[int, int]:
    """
    Crea sessioni wellness per tutte le date mancanti del giocatore.

    Restituisce (numero_sessioni_create, numero_metriche_create).
    """
    if not dates:
        return (0, 0)

    start_date = min(dates)
    end_date = max(dates)
    already_present = await existing_session_dates(session, player.id, start_date, end_date)

    sessions_created = 0
    metrics_created = 0

    for session_date in dates:
        if session_date in already_present:
            continue

        session_id = uuid4()
        ws = WellnessSession(
            id=session_id,
            player_id=player.id,
            organization_id=player.organization_id,
            date=session_date,
            source="seed-auto",
        )
        session.add(ws)
        sessions_created += 1

        metric_values = generate_metric_values(player, session_date)
        metrics = [
            WellnessMetric(
                id=uuid4(),
                wellness_session_id=session_id,
                metric_key=metric_key,
                metric_value=float(value),
                unit=METRIC_UNITS.get(metric_key),
            )
            for metric_key, value in metric_values.items()
        ]
        session.add_all(metrics)
        metrics_created += len(metrics)

    return (sessions_created, metrics_created)


async def process_organization(org: Organization) -> tuple[int, int, int]:
    """Processa un'organizzazione garantendo la copertura wellness per tutti i suoi giocatori."""
    async with async_session_maker() as session:
        await set_rls_context(
            session,
            tenant_id=str(org.id),
            user_id=str(uuid4()),
            user_role="OWNER",
        )

        players_result = await session.execute(
            select(Player).where(Player.organization_id == org.id)
        )
        players = list(players_result.scalars().all())

        if not players:
            print(f"   ⚠️  Nessun giocatore trovato per {org.name}")
            return (0, 0, 0)

        target_dates = [
            date.today() - timedelta(days=offset)
            for offset in range(TARGET_WINDOW_DAYS)
        ]
        target_dates.sort()

        total_sessions = 0
        total_metrics = 0
        players_touched = 0

        for player in players:
            sessions_created, metrics_created = await ensure_wellness_for_player(session, player, target_dates)
            if sessions_created > 0:
                players_touched += 1
                total_sessions += sessions_created
                total_metrics += metrics_created

        await session.commit()

    return (players_touched, total_sessions, total_metrics)


async def main() -> None:
    """Entry point dello script."""
    print("🚀 Avvio popolamento wellness per tutti i giocatori")
    print(f"   Obiettivo: almeno {MIN_REQUIRED_DAYS} giorni di dati (target {TARGET_WINDOW_DAYS} giorni)")

    async with async_session_maker() as session:
        orgs_result = await session.execute(select(Organization))
        organizations = list(orgs_result.scalars().all())

    if not organizations:
        print("❌ Nessuna organizzazione trovata. Popolare prima il catalogo.")
        return

    grand_total_players = 0
    grand_total_sessions = 0
    grand_total_metrics = 0

    for org in organizations:
        print(f"\n🏢 Elaboro organizzazione: {org.name} ({org.id})")
        players_touched, sessions_created, metrics_created = await process_organization(org)
        print(
            f"   ➜ Aggiornati {players_touched} giocatori | "
            f"+{sessions_created} wellness sessions | +{metrics_created} metrics"
        )

        grand_total_players += players_touched
        grand_total_sessions += sessions_created
        grand_total_metrics += metrics_created

    print("\n✅ Completato")
    print(
        f"   Giocatori con nuovi dati: {grand_total_players}\n"
        f"   Wellness sessions create: {grand_total_sessions}\n"
        f"   Metriche inserite: {grand_total_metrics}"
    )
    if grand_total_sessions == 0:
        print("   ℹ️  Tutti i giocatori avevano già almeno il periodo richiesto di dati wellness.")
    else:
        print("   📊 Heatmap wellness e framework ML ora dispongono dei dati necessari.")


if __name__ == "__main__":
    asyncio.run(main())

