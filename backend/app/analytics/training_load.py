"""
Training load analytics: ACWR, Monotony, Strain calculations.

Sport science calculations for monitoring training load and injury risk.
"""

import math
from datetime import date, timedelta
from typing import Optional

import numpy as np


def calculate_srpe(duration_minutes: float, rpe_post: float) -> float:
    """
    Calculate session RPE (sRPE).
    
    sRPE = duration_minutes * rpe_post
    
    Args:
        duration_minutes: Session duration in minutes
        rpe_post: Post-session RPE (1-10)
    
    Returns:
        sRPE value
    """
    return duration_minutes * rpe_post


def calculate_acwr_rolling(
    daily_srpe: list[tuple[date, float]],
    window_short: int = 7,
    window_long: int = 28
) -> list[tuple[date, Optional[float]]]:
    """
    Calculate ACWR (Acute:Chronic Workload Ratio) with rolling windows.
    
    ACWR = mean(short_window) / mean(long_window)
    
    Args:
        daily_srpe: List of (date, srpe_value) tuples, sorted by date
        window_short: Short window in days (default 7)
        window_long: Long window in days (default 28)
    
    Returns:
        List of (date, acwr_value) tuples. acwr_value is None if insufficient data.
    """
    if not daily_srpe or len(daily_srpe) < window_long:
        return []
    
    acwr_series = []
    
    for i in range(window_long - 1, len(daily_srpe)):
        current_date, _ = daily_srpe[i]
        
        # Get short window (last window_short days including current)
        short_window_data = daily_srpe[max(0, i - window_short + 1):i + 1]
        short_values = [srpe for _, srpe in short_window_data]
        
        # Get long window (last window_long days including current)
        long_window_data = daily_srpe[max(0, i - window_long + 1):i + 1]
        long_values = [srpe for _, srpe in long_window_data]
        
        if len(short_values) < window_short - 2 or len(long_values) < window_long - 5:
            acwr_series.append((current_date, None))
            continue
        
        acute = np.mean(short_values)
        chronic = np.mean(long_values)
        
        if chronic > 0:
            acwr = acute / chronic
            acwr_series.append((current_date, float(acwr)))
        else:
            acwr_series.append((current_date, None))
    
    return acwr_series


def calculate_monotony_weekly(
    daily_srpe: list[tuple[date, float]]
) -> list[tuple[date, Optional[float]]]:
    """
    Calculate Monotony = weekly_mean / weekly_std for each week.
    
    Monotony measures training load variability. Higher values indicate more monotonous training.
    Handles sigma ≈ 0 by using minimum std of 0.1.
    
    Args:
        daily_srpe: List of (date, srpe_value) tuples, sorted by date
    
    Returns:
        List of (week_start_date, monotony_value) tuples. None if insufficient data.
    """
    if not daily_srpe:
        return []
    
    # Group by week (Monday as week start)
    weekly_data = {}
    for d, srpe in daily_srpe:
        # Get Monday of the week
        days_since_monday = d.weekday()
        week_start = d - timedelta(days=days_since_monday)
        
        if week_start not in weekly_data:
            weekly_data[week_start] = []
        weekly_data[week_start].append(srpe)
    
    monotony_series = []
    for week_start in sorted(weekly_data.keys()):
        week_values = weekly_data[week_start]
        
        if len(week_values) < 3:  # Need at least 3 days for meaningful std
            monotony_series.append((week_start, None))
            continue
        
        mean = np.mean(week_values)
        std = np.std(week_values, ddof=1)  # Sample std
        
        # Handle sigma ≈ 0
        std = max(std, 0.1)
        
        monotony = mean / std
        monotony_series.append((week_start, float(monotony)))
    
    return monotony_series


def calculate_strain_weekly(
    daily_srpe: list[tuple[date, float]],
    monotony_weekly: list[tuple[date, Optional[float]]]
) -> list[tuple[date, Optional[float]]]:
    """
    Calculate Strain = weekly_total_load * Monotony for each week.

    Strain combines total load with monotony to assess training stress.

    Args:
        daily_srpe: List of (date, srpe_value) tuples, sorted by date
        monotony_weekly: List of (week_start_date, monotony_value) from calculate_monotony_weekly

    Returns:
        List of (week_start_date, strain_value) tuples. None if monotony is None.
    """
    if not daily_srpe:
        return []

    # Group by week and sum
    weekly_totals = {}
    for d, srpe in daily_srpe:
        days_since_monday = d.weekday()
        week_start = d - timedelta(days=days_since_monday)

        if week_start not in weekly_totals:
            weekly_totals[week_start] = 0.0
        weekly_totals[week_start] += srpe

    # Create monotony lookup
    monotony_map = {week_start: monotony for week_start, monotony in monotony_weekly}

    strain_series = []
    for week_start in sorted(weekly_totals.keys()):
        weekly_load = weekly_totals[week_start]
        monotony = monotony_map.get(week_start)

        if monotony is not None:
            strain = weekly_load * monotony
            strain_series.append((week_start, float(strain)))
        else:
            strain_series.append((week_start, None))

    return strain_series


# ============================================================================
# ACWR Classification and Recommendations (ADDED FOR PRODUCTION)
# ============================================================================

# ACWR risk zones based on Gabbett (2016)
ACWR_OPTIMAL_LOW = 0.8
ACWR_OPTIMAL_HIGH = 1.3
ACWR_DANGER_LOW = 0.5
ACWR_DANGER_HIGH = 1.5


def classify_acwr(acwr: Optional[float]) -> str:
    """
    Classify ACWR value into risk categories.

    Based on research by Gabbett TJ (2016) - The training-injury prevention paradox:
    - Optimal zone: 0.8 - 1.3 (lowest injury risk)
    - Caution zone: 0.5 - 0.8 or 1.3 - 1.5 (elevated risk)
    - Danger zone: < 0.5 or > 1.5 (high injury risk)

    Args:
        acwr: ACWR value (Acute:Chronic Workload Ratio)

    Returns:
        Classification string: "optimal", "caution", "danger", or "unknown"
    """
    if acwr is None:
        return "unknown"

    if ACWR_OPTIMAL_LOW <= acwr <= ACWR_OPTIMAL_HIGH:
        return "optimal"
    elif acwr < ACWR_DANGER_LOW or acwr > ACWR_DANGER_HIGH:
        return "danger"
    else:
        return "caution"


def get_acwr_recommendation(
    acwr: Optional[float],
    classification: str,
    player_name: Optional[str] = None
) -> str:
    """
    Generate human-readable recommendation in Italian based on ACWR classification.

    Args:
        acwr: ACWR value
        classification: Result from classify_acwr()
        player_name: Optional player name for personalized message

    Returns:
        Italian recommendation string
    """
    prefix = f"{player_name}: " if player_name else ""

    if classification == "optimal":
        return (
            f"{prefix}Carico di allenamento ottimale (ACWR: {acwr:.2f}). "
            "Continua con il programma attuale. Il rapporto tra carico acuto e cronico "
            "è nel range ideale per massimizzare le performance minimizzando il rischio di infortuni."
        )

    elif classification == "caution":
        if acwr < ACWR_OPTIMAL_LOW:
            return (
                f"{prefix}⚠️ Carico sotto-ottimale (ACWR: {acwr:.2f}). "
                "Il carico acuto è significativamente inferiore al carico cronico. "
                "Considera un incremento graduale del 10-15% settimanale per evitare "
                "decondizionamento. Monitora attentamente la risposta dell'atleta."
            )
        else:  # acwr > ACWR_OPTIMAL_HIGH
            return (
                f"{prefix}⚠️ Carico elevato (ACWR: {acwr:.2f}). "
                "Il carico acuto è superiore alla norma. Monitora attentamente i segnali "
                "di fatica (wellness, sonno, HRV). Considera una sessione di recupero attivo "
                "nei prossimi 1-2 giorni."
            )

    elif classification == "danger":
        if acwr < ACWR_DANGER_LOW:
            return (
                f"{prefix}🔴 RISCHIO ALTO: Carico troppo basso (ACWR: {acwr:.2f}). "
                "L'atleta ha subito un drastico calo del carico di allenamento rispetto "
                "alle settimane precedenti. Rischio di decondizionamento e aumento della "
                "vulnerabilità agli infortuni al ritorno all'attività. Azione richiesta: "
                "pianifica un incremento graduale e progressivo del carico."
            )
        else:  # acwr > ACWR_DANGER_HIGH
            return (
                f"{prefix}🔴 RISCHIO CRITICO: Carico eccessivo (ACWR: {acwr:.2f}). "
                "Il carico acuto supera significativamente il carico cronico. Alto rischio "
                "di infortunio. Azione immediata richiesta: Riduci l'intensità e/o il volume "
                "di allenamento per 3-5 giorni. Verifica qualità del sonno, HRV e parametri "
                "di recupero. Considera una consultazione con lo staff medico."
            )

    else:  # unknown
        return (
            f"{prefix}Dati insufficienti per calcolare l'ACWR. "
            "Sono necessari almeno 28 giorni di dati continuativi per un calcolo affidabile."
        )


def get_acwr_status_emoji(classification: str) -> str:
    """
    Get emoji for ACWR status (for WhatsApp messages and UI).

    Args:
        classification: Result from classify_acwr()

    Returns:
        Emoji string
    """
    emoji_map = {
        "optimal": "✅",
        "caution": "⚠️",
        "danger": "🔴",
        "unknown": "❓"
    }
    return emoji_map.get(classification, "❓")


def get_acwr_trend(
    acwr_series: list[tuple[date, Optional[float]]],
    days: int = 14
) -> Optional[str]:
    """
    Analyze ACWR trend over recent days.

    Args:
        acwr_series: List of (date, acwr_value) tuples
        days: Number of recent days to analyze (default 14)

    Returns:
        Trend string: "increasing", "decreasing", "stable", or None if insufficient data
    """
    if len(acwr_series) < 3:
        return None

    # Get last N days with valid ACWR values
    recent = [
        (d, acwr) for d, acwr in acwr_series[-days:]
        if acwr is not None
    ]

    if len(recent) < 3:
        return None

    values = [acwr for _, acwr in recent]

    # Simple linear regression slope
    n = len(values)
    x = np.arange(n)
    slope = np.polyfit(x, values, 1)[0]

    # Classify based on slope
    if slope > 0.05:  # Increasing
        return "increasing"
    elif slope < -0.05:  # Decreasing
        return "decreasing"
    else:  # Stable
        return "stable"

