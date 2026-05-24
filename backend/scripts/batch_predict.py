"""
Batch Prediction – popola ml_predictions per tutti i giocatori attivi.

Uso (dentro il container):
    python scripts/batch_predict.py

Per ogni giocatore attivo che ha dati wellness recenti:
  1. Estrae features (finestra 7/28 giorni a partire da oggi)
  2. Predice con WellnessPyTorchService
  3. Inserisce in ml_predictions (skip se predizione di oggi già presente)
"""

from __future__ import annotations

import logging
import os
import sys
import uuid
from datetime import date, datetime, timezone
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

import psycopg

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s – %(message)s",
)
logger = logging.getLogger("batch_predict")


def _sync_db_url() -> str:
    url = os.environ.get(
        "DATABASE_URL",
        "postgresql+asyncpg://app:changeme@db:5432/football_club_platform",
    )
    return (
        url
        .replace("postgresql+asyncpg://", "postgresql://")
        .replace("postgresql+psycopg://",  "postgresql://")
    )


MODEL_PATH = backend_dir / "app" / "ml" / "models" / "wellness_pytorch.pt"


def run_batch():
    from app.ml.core.wellness_feature_engine import WellnessFeatureEngineeSync
    from app.ml.models.wellness_pytorch_model import WellnessPyTorchService

    if not MODEL_PATH.exists():
        logger.error(
            f"Modello non trovato: {MODEL_PATH}\n"
            "Eseguire prima: python scripts/train_from_db.py"
        )
        sys.exit(1)

    svc    = WellnessPyTorchService(model_path=MODEL_PATH)
    engine = WellnessFeatureEngineeSync()
    today  = date.today()

    db_url = _sync_db_url()
    logger.info(f"Connessione DB: {db_url.split('@')[-1]}")

    with psycopg.connect(db_url) as conn:

        # ── Trova la data più recente disponibile ──────────
        with conn.cursor() as cur:
            cur.execute("SELECT MAX(date) FROM wellness_data")
            row = cur.fetchone()
            latest_date = row[0] if row and row[0] else today
            logger.info(f"Data più recente in wellness_data: {latest_date}")

        # ── Fetch giocatori attivi ──────────────────────────
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT DISTINCT p.id, p.organization_id
                FROM players p
                JOIN wellness_data w ON w.player_id = p.id
                WHERE p.is_active = TRUE
                  AND w.date >= %s - INTERVAL '28 days'
                ORDER BY p.id
                """,
                (latest_date,),
            )
            players = cur.fetchall()

        logger.info(f"Giocatori attivi con dati recenti: {len(players)}")

        inserted = 0
        skipped  = 0
        errors   = 0

        ref_date = latest_date  # usa la data più recente disponibile

        for (player_id, org_id) in players:
            try:
                # ── Skip se predizione per questa data già presente ──
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT id FROM ml_predictions
                        WHERE player_id = %s
                          AND DATE(prediction_date) = %s
                          AND model_version LIKE 'wellness-%%'
                        LIMIT 1
                        """,
                        (str(player_id), ref_date),
                    )
                    if cur.fetchone():
                        skipped += 1
                        continue

                # ── Estrai features ──────────────────────────
                feats = engine.extract_for_player(conn, player_id, ref_date=ref_date)

                # ── Predici ──────────────────────────────────
                result = svc.predict(feats)

                # ── Mappa threshold/risk a valori enum DB ────
                threshold_map = {
                    "GROWING":   "GROWING",
                    "NEUTRAL":   "NEUTRAL",
                    "ATTENTION": "ATTENTION",
                }
                risk_map = {
                    "LOW":    "LOW",
                    "MEDIUM": "MEDIUM",
                    "HIGH":   "HIGH",
                }

                import json
                nl_text = _nl_explanation(feats, result)

                # ── Inserisci in ml_predictions ───────────────
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO ml_predictions (
                            id, player_id, prediction_date,
                            expected_performance, confidence_lower, confidence_upper,
                            threshold,
                            overload_risk_level, overload_probability,
                            overload_confidence_lower, overload_confidence_upper,
                            model_version, model_health,
                            feature_importances, local_contributions,
                            natural_language_explanation,
                            organization_id, created_at
                        ) VALUES (
                            %s, %s, %s,
                            %s, %s, %s,
                            %s,
                            %s, %s,
                            %s, %s,
                            %s, %s,
                            %s, %s,
                            %s,
                            %s, %s
                        )
                        """,
                        (
                            str(uuid.uuid4()),
                            str(player_id),
                            datetime.combine(ref_date, datetime.min.time()).replace(tzinfo=timezone.utc),
                            result["expected_performance"],
                            result["confidence_lower"],
                            result["confidence_upper"],
                            threshold_map[result["threshold"]],
                            risk_map[result["overload_risk_level"]],
                            result["overload_probability"],
                            max(0.0, result["overload_probability"] - 0.1),
                            min(1.0, result["overload_probability"] + 0.1),
                            result["model_version"],
                            "OK",
                            json.dumps(result["feature_importances"]),
                            json.dumps(result["feature_importances"]),  # local ≈ global per ora
                            nl_text,
                            str(org_id) if org_id else None,
                            datetime.now(timezone.utc),
                        ),
                    )

                inserted += 1

            except Exception as exc:
                logger.warning(f"  Errore su player {player_id}: {exc}")
                errors += 1
                continue

        conn.commit()

    print("\n" + "=" * 50)
    print(f"  BATCH PREDICT COMPLETATO")
    print("=" * 50)
    print(f"  Inseriti : {inserted}")
    print(f"  Saltati  : {skipped} (già presenti oggi)")
    print(f"  Errori   : {errors}")
    print("=" * 50)


def _nl_explanation(feats: dict, result: dict) -> str:
    """Genera una spiegazione testuale in italiano."""
    parts = []

    fat  = feats.get("fatigue_7d", 5.0)
    mood = feats.get("mood_7d", 5.0)
    acwr = feats.get("acwr", 1.0)
    slh  = feats.get("sleep_hours_7d", 7.0)

    if 0.8 <= acwr <= 1.3:
        parts.append(f"carico ottimale (ACWR {acwr:.2f})")
    elif acwr > 1.5:
        parts.append(f"carico eccessivo (ACWR {acwr:.2f})")

    if slh >= 7.5:
        parts.append(f"buon recupero ({slh:.1f}h sonno)")
    elif slh < 6.5:
        parts.append(f"sonno insufficiente ({slh:.1f}h)")

    if fat >= 7:
        parts.append("affaticamento elevato")
    if mood <= 4:
        parts.append("umore basso")

    lvl = result["threshold"]
    if lvl == "GROWING":
        txt = "Performance in crescita"
    elif lvl == "ATTENTION":
        txt = "Attenzione richiesta"
    else:
        txt = "Performance nella norma"

    if parts:
        txt += f": {', '.join(parts[:3])}."
    return txt


if __name__ == "__main__":
    run_batch()
