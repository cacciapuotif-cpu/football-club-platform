"""
Wellness Feature Engine – extrae 10 features reali da wellness_data + players.

Versione async: usata dal server FastAPI (AsyncSession).
Versione sync : usata dagli script di training/batch (psycopg connection).
"""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta
from typing import Any
from uuid import UUID

import numpy as np

logger = logging.getLogger(__name__)

# ────────────────────────────────────────────────────────────
# Feature names (ordine fisso – NON modificare senza ritraining)
# ────────────────────────────────────────────────────────────
FEATURE_NAMES: list[str] = [
    "age_years",        # demografico
    "role_code",        # GK=0 DF=1 MF=2 FW=3
    "sleep_hours_7d",   # media ore sonno ultimi 7gg
    "sleep_quality_7d", # media qualità sonno ultimi 7gg (1–5)
    "fatigue_7d",       # media fatigue_rating ultimi 7gg (1–10)
    "stress_7d",        # media stress_rating  ultimi 7gg (1–9)
    "mood_7d",          # media mood_rating    ultimi 7gg (1–10)
    "training_load_7d", # media training_load  ultimi 7gg
    "acwr",             # acute (7d) / chronic (28d) workload ratio
    "hrv_7d",           # media hrv_ms ultimi 7gg (0.0 se tutti NULL)
]

_ROLE_MAP = {"GK": 0, "DF": 1, "MF": 2, "FW": 3}

# ────────────────────────────────────────────────────────────
# Target computation
# ────────────────────────────────────────────────────────────

def compute_performance_score(features: dict[str, float]) -> float:
    """
    Calcola uno score di performance 0–100 dalle features wellness.

    Scale raw:
      sleep_quality  1–5  (alto = bene)
      fatigue_rating 1–10 (alto = male) → invertiamo
      mood_rating    1–10 (alto = bene)
      stress_rating  1–9  (alto = male) → invertiamo
      sleep_hours    5.5–9
      acwr           ~0.5–2.0
    """
    sq   = features.get("sleep_quality_7d", 3.0)
    fat  = features.get("fatigue_7d",       5.0)
    mood = features.get("mood_7d",          5.0)
    st   = features.get("stress_7d",        5.0)
    slh  = features.get("sleep_hours_7d",   7.0)
    acwr = features.get("acwr",             1.0)

    # Normalizzazioni 0–1
    sq_n   = (sq - 1) / 4          # 1-5 → 0-1
    fat_n  = 1.0 - (fat - 1) / 9  # 1-10 → 0-1 invertito
    mood_n = (mood - 1) / 9        # 1-10 → 0-1
    st_n   = 1.0 - (st - 1) / 8   # 1-9  → 0-1 invertito
    slh_n  = min(slh / 9.0, 1.0)  # cap a 9h

    score = (
        sq_n   * 20.0
        + fat_n  * 25.0
        + mood_n * 20.0
        + st_n   * 15.0
        + slh_n  * 10.0
    )  # max 90

    # Bonus/malus ACWR
    if 0.8 <= acwr <= 1.3:
        score += 5.0
    elif acwr > 1.5:
        score -= 15.0
    else:
        score -= 5.0

    return float(np.clip(score, 0.0, 100.0))


# ────────────────────────────────────────────────────────────
# Helpers comuni (logica condivisa async/sync)
# ────────────────────────────────────────────────────────────

def _safe_mean(values: list[Any]) -> float:
    clean = [v for v in values if v is not None]
    return float(np.mean(clean)) if clean else 0.0


def _age_from_dob(dob: date | None, ref: date) -> float:
    if dob is None:
        return 25.0
    return (ref - dob).days / 365.25


def _role_code(role: str | None) -> float:
    return float(_ROLE_MAP.get(role or "MF", 2))


def _acwr(loads_7d: list[float], loads_28d: list[float]) -> float:
    acute   = _safe_mean(loads_7d)
    chronic = _safe_mean(loads_28d)
    if chronic < 1e-6:
        return 1.0
    return float(np.clip(acute / chronic, 0.0, 3.0))


# ────────────────────────────────────────────────────────────
# SYNC version  (per training script e batch_predict)
# ────────────────────────────────────────────────────────────

class WellnessFeatureEngineeSync:
    """
    Estrae features usando una connessione psycopg sincrona.

    Uso:
        import psycopg
        conn = psycopg.connect(DATABASE_URL)
        engine = WellnessFeatureEngineeSync()
        feat = engine.extract_for_player(conn, player_id, ref_date)
        X, y, ids = engine.build_training_dataset(conn)
    """

    def extract_for_player(
        self,
        conn: Any,
        player_id: str,
        ref_date: date | None = None,
    ) -> dict[str, float]:
        if ref_date is None:
            ref_date = date.today()

        d7  = ref_date - timedelta(days=7)
        d28 = ref_date - timedelta(days=28)

        with conn.cursor() as cur:
            # Player profile
            cur.execute(
                "SELECT date_of_birth, role_primary FROM players WHERE id = %s",
                (str(player_id),),
            )
            row = cur.fetchone()
            if row is None:
                return self._defaults()
            dob, role = row

            # Wellness last 7 days
            cur.execute(
                """
                SELECT sleep_hours, sleep_quality, fatigue_rating, stress_rating,
                       mood_rating, training_load, hrv_ms
                FROM wellness_data
                WHERE player_id = %s AND date >= %s AND date <= %s
                """,
                (str(player_id), d7, ref_date),
            )
            rows_7 = cur.fetchall()

            # Training load last 28 days (for ACWR chronic)
            cur.execute(
                """
                SELECT training_load
                FROM wellness_data
                WHERE player_id = %s AND date >= %s AND date <= %s
                  AND training_load IS NOT NULL
                """,
                (str(player_id), d28, ref_date),
            )
            loads_28 = [r[0] for r in cur.fetchall()]

        return self._build_features(dob, role, rows_7, loads_28, ref_date)

    def build_training_dataset(
        self, conn: Any
    ) -> tuple[np.ndarray, np.ndarray, list[str]]:
        """
        Costruisce il dataset di training da tutti i dati wellness nel DB.

        Per ogni finestra di 7 giorni disponibile per ogni giocatore genera
        un sample (X_row, y_scalar).

        Returns:
            X     : (N, 10) float32
            y     : (N,)    float32 – performance score 0-100
            pids  : list of player_id strings (len N)
        """
        with conn.cursor() as cur:
            # Tutti i giocatori attivi che hanno dati wellness
            cur.execute(
                """
                SELECT DISTINCT p.id, p.date_of_birth, p.role_primary
                FROM players p
                JOIN wellness_data w ON w.player_id = p.id
                WHERE p.is_active = TRUE
                """
            )
            players = cur.fetchall()

        X_list: list[list[float]] = []
        y_list: list[float] = []
        pid_list: list[str] = []

        for (pid, dob, role) in players:
            # Prendi tutte le date disponibili per questo giocatore
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT DISTINCT date FROM wellness_data WHERE player_id = %s ORDER BY date",
                    (str(pid),),
                )
                all_dates = [r[0] for r in cur.fetchall()]

            # Ogni data come reference point (serve almeno 1 record nelle 7gg)
            for ref in all_dates:
                d7  = ref - timedelta(days=7)
                d28 = ref - timedelta(days=28)

                with conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT sleep_hours, sleep_quality, fatigue_rating, stress_rating,
                               mood_rating, training_load, hrv_ms
                        FROM wellness_data
                        WHERE player_id = %s AND date >= %s AND date <= %s
                        """,
                        (str(pid), d7, ref),
                    )
                    rows_7 = cur.fetchall()

                    cur.execute(
                        """
                        SELECT training_load FROM wellness_data
                        WHERE player_id = %s AND date >= %s AND date <= %s
                          AND training_load IS NOT NULL
                        """,
                        (str(pid), d28, ref),
                    )
                    loads_28 = [r[0] for r in cur.fetchall()]

                if not rows_7:
                    continue

                feats = self._build_features(dob, role, rows_7, loads_28, ref)
                score = compute_performance_score(feats)
                feat_vec = [feats[name] for name in FEATURE_NAMES]

                X_list.append(feat_vec)
                y_list.append(score)
                pid_list.append(str(pid))

        if not X_list:
            raise ValueError("Nessun dato wellness trovato nel DB per il training")

        X = np.array(X_list, dtype=np.float32)
        y = np.array(y_list, dtype=np.float32)
        logger.info(f"Dataset training: {len(X)} samples da {len(players)} giocatori")
        return X, y, pid_list

    # ── helpers interni ─────────────────────────────────────

    def _build_features(
        self,
        dob: date | None,
        role: str | None,
        rows_7: list[tuple],
        loads_28: list[float],
        ref_date: date,
    ) -> dict[str, float]:
        slp_h  = _safe_mean([r[0] for r in rows_7])
        slp_q  = _safe_mean([r[1] for r in rows_7])
        fat    = _safe_mean([r[2] for r in rows_7])
        st     = _safe_mean([r[3] for r in rows_7])
        mood   = _safe_mean([r[4] for r in rows_7])
        load_7 = _safe_mean([r[5] for r in rows_7 if r[5] is not None])
        hrv    = _safe_mean([r[6] for r in rows_7 if r[6] is not None])

        loads_7_vals = [r[5] for r in rows_7 if r[5] is not None]
        acwr = _acwr(loads_7_vals, loads_28)

        return {
            "age_years":        _age_from_dob(dob, ref_date),
            "role_code":        _role_code(role),
            "sleep_hours_7d":   slp_h if slp_h > 0 else 7.0,
            "sleep_quality_7d": slp_q if slp_q > 0 else 3.0,
            "fatigue_7d":       fat   if fat   > 0 else 5.0,
            "stress_7d":        st    if st    > 0 else 5.0,
            "mood_7d":          mood  if mood  > 0 else 5.0,
            "training_load_7d": load_7,
            "acwr":             acwr,
            "hrv_7d":           hrv,  # 0.0 se tutti NULL
        }

    def _defaults(self) -> dict[str, float]:
        return {
            "age_years": 25.0, "role_code": 2.0,
            "sleep_hours_7d": 7.0, "sleep_quality_7d": 3.0,
            "fatigue_7d": 5.0, "stress_7d": 5.0, "mood_7d": 5.0,
            "training_load_7d": 350.0, "acwr": 1.0, "hrv_7d": 0.0,
        }


# ────────────────────────────────────────────────────────────
# ASYNC version  (per il server FastAPI)
# ────────────────────────────────────────────────────────────

class WellnessFeatureEngine:
    """
    Estrae features usando AsyncSession di SQLAlchemy.

    Uso:
        engine = WellnessFeatureEngine()
        feats = await engine.extract_for_player(session, player_id)
    """

    async def extract_for_player(
        self,
        session: Any,
        player_id: UUID,
        ref_date: date | None = None,
    ) -> dict[str, float]:
        from sqlalchemy import select, text

        if ref_date is None:
            ref_date = date.today()

        d7  = ref_date - timedelta(days=7)
        d28 = ref_date - timedelta(days=28)

        # Player profile
        result = await session.execute(
            text("SELECT date_of_birth, role_primary FROM players WHERE id = :pid"),
            {"pid": str(player_id)},
        )
        row = result.fetchone()
        if row is None:
            return self._defaults()
        dob, role = row

        # Wellness last 7 days
        result7 = await session.execute(
            text(
                """
                SELECT sleep_hours, sleep_quality, fatigue_rating, stress_rating,
                       mood_rating, training_load, hrv_ms
                FROM wellness_data
                WHERE player_id = :pid AND date >= :d7 AND date <= :ref
                """
            ),
            {"pid": str(player_id), "d7": d7, "ref": ref_date},
        )
        rows_7 = result7.fetchall()

        # Loads last 28 days (chronic)
        result28 = await session.execute(
            text(
                """
                SELECT training_load FROM wellness_data
                WHERE player_id = :pid AND date >= :d28 AND date <= :ref
                  AND training_load IS NOT NULL
                """
            ),
            {"pid": str(player_id), "d28": d28, "ref": ref_date},
        )
        loads_28 = [r[0] for r in result28.fetchall()]

        return self._build_features(dob, role, rows_7, loads_28, ref_date)

    # ── helpers interni (identici alla versione sync) ────────

    def _build_features(self, dob, role, rows_7, loads_28, ref_date):
        slp_h  = _safe_mean([r[0] for r in rows_7])
        slp_q  = _safe_mean([r[1] for r in rows_7])
        fat    = _safe_mean([r[2] for r in rows_7])
        st     = _safe_mean([r[3] for r in rows_7])
        mood   = _safe_mean([r[4] for r in rows_7])
        load_7 = _safe_mean([r[5] for r in rows_7 if r[5] is not None])
        hrv    = _safe_mean([r[6] for r in rows_7 if r[6] is not None])

        loads_7_vals = [r[5] for r in rows_7 if r[5] is not None]
        acwr = _acwr(loads_7_vals, loads_28)

        ref = ref_date if isinstance(ref_date, date) else ref_date.date()
        dob_d = dob if isinstance(dob, date) else (dob.date() if dob else None)

        return {
            "age_years":        _age_from_dob(dob_d, ref),
            "role_code":        _role_code(role),
            "sleep_hours_7d":   slp_h if slp_h > 0 else 7.0,
            "sleep_quality_7d": slp_q if slp_q > 0 else 3.0,
            "fatigue_7d":       fat   if fat   > 0 else 5.0,
            "stress_7d":        st    if st    > 0 else 5.0,
            "mood_7d":          mood  if mood  > 0 else 5.0,
            "training_load_7d": load_7,
            "acwr":             acwr,
            "hrv_7d":           hrv,
        }

    def _defaults(self) -> dict[str, float]:
        return {
            "age_years": 25.0, "role_code": 2.0,
            "sleep_hours_7d": 7.0, "sleep_quality_7d": 3.0,
            "fatigue_7d": 5.0, "stress_7d": 5.0, "mood_7d": 5.0,
            "training_load_7d": 350.0, "acwr": 1.0, "hrv_7d": 0.0,
        }
