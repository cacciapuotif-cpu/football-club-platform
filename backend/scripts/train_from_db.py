"""
Training PyTorch WellnessNet da dati reali del database.

Uso (dentro il container):
    python scripts/train_from_db.py

Usa i dati reali di wellness_data + players per addestrare il modello
e registra la versione in ml_model_versions.
"""

from __future__ import annotations

import logging
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

# Aggiungi backend al path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

import numpy as np
import psycopg

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s – %(message)s",
)
logger = logging.getLogger("train_from_db")


# ── Configurazione ──────────────────────────────────────────

def _sync_db_url() -> str:
    """Converte la DATABASE_URL async in una stringa sync per psycopg3."""
    url = os.environ.get(
        "DATABASE_URL",
        "postgresql+asyncpg://app:changeme@db:5432/football_club_platform",
    )
    # psycopg3 accetta "postgresql://..." oppure "host=... dbname=..."
    return (
        url
        .replace("postgresql+asyncpg://", "postgresql://")
        .replace("postgresql+psycopg://",  "postgresql://")
    )


MODEL_DIR  = backend_dir / "app" / "ml" / "models"
MODEL_PATH = MODEL_DIR / "wellness_pytorch.pt"


# ── Training ────────────────────────────────────────────────

def train():
    from app.ml.core.wellness_feature_engine import (
        WellnessFeatureEngineeSync,
        FEATURE_NAMES,
    )
    from app.ml.models.wellness_pytorch_model import (
        WellnessPyTorchService,
        MODEL_VERSION,
    )

    db_url = _sync_db_url()
    logger.info(f"Connessione DB: {db_url.split('@')[-1]}")  # nasconde password

    with psycopg.connect(db_url) as conn:

        # ── 1. Estrai dataset ──────────────────────────────
        logger.info("Estrazione features dal database…")
        engine = WellnessFeatureEngineeSync()
        X, y, player_ids = engine.build_training_dataset(conn)

        logger.info(f"Dataset: {len(X)} samples, {X.shape[1]} features")
        logger.info(f"  y – min={y.min():.1f}, max={y.max():.1f}, mean={y.mean():.1f}")

        # ── 2. Train/val split ─────────────────────────────
        rng = np.random.default_rng(42)
        idx = rng.permutation(len(X))
        split = int(len(X) * 0.8)
        tr_idx, val_idx = idx[:split], idx[split:]

        X_tr, y_tr = X[tr_idx], y[tr_idx]
        X_val, y_val = X[val_idx], y[val_idx]

        logger.info(f"Split: {len(X_tr)} training / {len(X_val)} validation")

        # ── 3. Training ────────────────────────────────────
        svc = WellnessPyTorchService()
        train_metrics = svc.train(X_tr, y_tr, epochs=200, batch_size=32)

        # ── 4. Valutazione su validation set ──────────────
        import torch

        svc.model.eval()
        X_val_norm = (X_val - svc.feature_mean) / svc.feature_std
        with torch.no_grad():
            Xv = torch.FloatTensor(X_val_norm).to(svc.device)
            val_preds = svc.model(Xv)["performance"].cpu().numpy().flatten()

        val_mae  = float(np.mean(np.abs(val_preds - y_val)))
        val_rmse = float(np.sqrt(np.mean((val_preds - y_val) ** 2)))
        ss_res   = np.sum((val_preds - y_val) ** 2)
        ss_tot   = np.sum((y_val - y_val.mean()) ** 2)
        val_r2   = float(1 - ss_res / ss_tot) if ss_tot > 0 else 0.0

        logger.info(f"Validation → MAE={val_mae:.2f}, RMSE={val_rmse:.2f}, R²={val_r2:.4f}")

        # ── 5. Salva modello ───────────────────────────────
        MODEL_DIR.mkdir(parents=True, exist_ok=True)
        svc.save_model(MODEL_PATH)
        logger.info(f"Modello salvato → {MODEL_PATH}")

        # ── 6. Registra in ml_model_versions ──────────────
        features_hash = _features_hash(FEATURE_NAMES)

        with conn.cursor() as cur:
            # Disattiva versioni precedenti dello stesso modello
            cur.execute(
                "UPDATE ml_model_versions SET is_active = FALSE, is_production = FALSE "
                "WHERE version LIKE 'wellness-pytorch-%'"
            )

            cur.execute(
                """
                INSERT INTO ml_model_versions (
                    id, version, trained_at, training_samples, features_count,
                    features_hash, mae, rmse, r2,
                    model_path, is_active, is_production, notes, created_at
                ) VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, TRUE, TRUE, %s, %s
                )
                ON CONFLICT (version) DO UPDATE SET
                    trained_at       = EXCLUDED.trained_at,
                    training_samples = EXCLUDED.training_samples,
                    mae              = EXCLUDED.mae,
                    rmse             = EXCLUDED.rmse,
                    r2               = EXCLUDED.r2,
                    model_path       = EXCLUDED.model_path,
                    is_active        = TRUE,
                    is_production    = TRUE,
                    notes            = EXCLUDED.notes
                """,
                (
                    str(uuid.uuid4()),
                    MODEL_VERSION,
                    datetime.now(timezone.utc),
                    len(X_tr),
                    len(FEATURE_NAMES),
                    features_hash,
                    val_mae,
                    val_rmse,
                    val_r2,
                    str(MODEL_PATH),
                    f"Addestrato su {len(X_tr)} samples reali. "
                    f"Val: MAE={val_mae:.2f}, R²={val_r2:.4f}",
                    datetime.now(timezone.utc),
                ),
            )
        conn.commit()
        logger.info(f"Versione '{MODEL_VERSION}' registrata in ml_model_versions")

    # ── Riepilogo ──────────────────────────────────────────
    print("\n" + "=" * 60)
    print(f"  TRAINING COMPLETATO – {MODEL_VERSION}")
    print("=" * 60)
    print(f"  Samples training  : {len(X_tr)}")
    print(f"  Samples validation: {len(X_val)}")
    print(f"  Val MAE           : {val_mae:.2f}")
    print(f"  Val RMSE          : {val_rmse:.2f}")
    print(f"  Val R²            : {val_r2:.4f}")
    print(f"  Modello           : {MODEL_PATH}")
    print("=" * 60)

    return val_mae, val_r2


def _features_hash(feature_names: list[str]) -> str:
    import hashlib, json
    return hashlib.sha256(json.dumps(feature_names).encode()).hexdigest()[:16]


if __name__ == "__main__":
    train()
