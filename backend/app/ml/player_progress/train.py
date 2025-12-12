"""
TEAM 4: Training pipeline for the multi-task player progress model.

This script:
- Builds a PyTorch Dataset from DB data
- Trains PlayerMultiTaskNet on:
    * injury_risk (binary)
    * technical_progress (3-classes)
    * tactical_progress (3-classes)
    * psychological_progress (3-classes)
- Saves trained weights to MODEL_PATH

Run via:
    python -m backend.app.ml.player_progress.train
"""

from __future__ import annotations

import asyncio
import os
import random
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Dict, List, Sequence, Tuple
from uuid import UUID

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from torch.utils.data import DataLoader, Dataset

from app.database import get_session_context
from app.models.player import Player
from app.models.player_training_stats import PlayerTrainingStats
from app.models.session import TrainingSession
from app.models.wellness import WellnessData

from .config import INPUT_DIM, LOSS_WEIGHTS, MODEL_PATH
from .features import build_feature_vector
from .model import PlayerMultiTaskNet


# ---- Utils: seeds & device ---------------------------------------------------


def set_global_seeds(seed: int = 42) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def get_device() -> torch.device:
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


# ---- Label derivation helpers ------------------------------------------------


def encode_progress_label(label_str: str | None) -> int:
    """
    Map 'worsening'/'stable'/'improving' to 0/1/2.
    """
    if not label_str:
        return 1
    normalized = label_str.strip().lower()
    mapping = {
        "declining": 0,
        "worsening": 0,
        "stable": 1,
        "improving": 2,
        "improved": 2,
    }
    return mapping.get(normalized, 1)


async def derive_injury_label(player_id: UUID, db: AsyncSession) -> int:
    """
    Derive binary injury label (0/1) for training.
    Uses PlayerTrainingStats injury flags and wellness heuristics.
    """

    lookback_dt = datetime.utcnow() - timedelta(days=28)
    stats_stmt = (
        select(PlayerTrainingStats.injury_concern, PlayerTrainingStats.recommended_rest)
        .join(
            TrainingSession,
            TrainingSession.id == PlayerTrainingStats.training_session_id,
            isouter=True,
        )
        .where(PlayerTrainingStats.player_id == player_id)
        .where(
            (TrainingSession.session_date == None)  # noqa: E711
            | (TrainingSession.session_date >= lookback_dt)
        )
    )
    stats_result = await db.execute(stats_stmt)
    for concern, rest in stats_result:
        if concern or rest:
            return 1

    wellness_stmt = (
        select(
            func.avg(WellnessData.doms_rating),
            func.avg(WellnessData.training_load),
            func.avg(WellnessData.sleep_hours),
        )
        .where(WellnessData.player_id == player_id)
        .where(WellnessData.date >= date.today() - timedelta(days=7))
    )
    wellness_result = await db.execute(wellness_stmt)
    avg_soreness, avg_load, avg_sleep = wellness_result.one()
    avg_soreness = (avg_soreness or 0.0)
    avg_load = (avg_load or 0.0)
    avg_sleep = (avg_sleep or 7.5)

    if avg_soreness >= 7.0 and avg_load >= 450:
        return 1
    if avg_sleep < 5.5 and avg_load >= 400:
        return 1

    return 0


async def derive_progress_labels(
    player_id: UUID, db: AsyncSession
) -> Tuple[int, int, int]:
    """
    Derive 3-class labels for technical, tactical, psychological progress.
    Uses PlayerTrainingStats.performance_trend.
    """

    stmt = (
        select(PlayerTrainingStats.performance_trend)
        .where(PlayerTrainingStats.player_id == player_id)
        .where(PlayerTrainingStats.performance_trend.is_not(None))
        .order_by(PlayerTrainingStats.created_at.desc())
        .limit(12)
    )
    result = await db.execute(stmt)
    trends = [encode_progress_label(row[0]) for row in result]

    if not trends:
        return 1, 1, 1

    def dominant_label(values: Sequence[int]) -> int:
        counter = Counter(values)
        return counter.most_common(1)[0][0]

    # Assuming the same trend applies to tech/tact/psych for simplicity
    dominant = dominant_label(trends)
    return dominant, dominant, dominant


# ---- Dataset -----------------------------------------------------------------


@dataclass
class PlayerSample:
    player_id: UUID
    features: np.ndarray
    injury_label: int
    technical_label: int
    tactical_label: int
    psychological_label: int


class PlayerProgressDataset(Dataset):
    """
    Dataset of players for multi-task learning.
    """

    def __init__(self, samples: List[PlayerSample]):
        self.samples = samples

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int):
        s = self.samples[idx]
        x = torch.tensor(s.features, dtype=torch.float32)
        y_injury = torch.tensor(float(s.injury_label), dtype=torch.float32)
        y_tech = torch.tensor(s.technical_label, dtype=torch.long)
        y_tact = torch.tensor(s.tactical_label, dtype=torch.long)
        y_psych = torch.tensor(s.psychological_label, dtype=torch.long)
        return x, y_injury, y_tech, y_tact, y_psych


# ---- Data Loading ------------------------------------------------------------


async def _load_player_ids(db: AsyncSession) -> List[UUID]:
    stmt = select(Player.id).where(Player.is_active == True)  # noqa: E712
    result = await db.execute(stmt)
    return [row[0] for row in result]


async def _collect_samples(db: AsyncSession, player_ids: List[UUID]) -> List[PlayerSample]:
    samples: List[PlayerSample] = []
    for pid in player_ids:
        feats = await build_feature_vector(pid, db)
        if feats is None:
            continue
        feats = np.nan_to_num(feats, nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)
        if np.allclose(feats, 0.0):
            continue
        injury_label = await derive_injury_label(pid, db)
        tech_label, tact_label, psych_label = await derive_progress_labels(pid, db)
        samples.append(
            PlayerSample(
                player_id=pid,
                features=feats,
                injury_label=injury_label,
                technical_label=tech_label,
                tactical_label=tact_label,
                psychological_label=psych_label,
            )
        )
    return samples


async def load_samples() -> List[PlayerSample]:
    async with get_session_context() as session:
        player_ids = await _load_player_ids(session)
        if not player_ids:
            return []
        return await _collect_samples(session, player_ids)


def build_dataloaders(
    samples: List[PlayerSample],
    batch_size: int = 32,
    val_ratio: float = 0.2,
) -> Tuple[DataLoader, DataLoader | None]:
    if not samples:
        raise ValueError("No samples available for training.")
    random.shuffle(samples)
    split_idx = max(1, int(len(samples) * (1 - val_ratio)))
    train_samples = samples[:split_idx]
    val_samples = samples[split_idx:] if split_idx < len(samples) else []

    train_ds = PlayerProgressDataset(train_samples)
    val_ds = PlayerProgressDataset(val_samples) if val_samples else None

    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True)
    val_loader = (
        DataLoader(val_ds, batch_size=batch_size, shuffle=False) if val_ds else None
    )
    return train_loader, val_loader


# ---- Training Loop -----------------------------------------------------------


def train_model(
    samples: List[PlayerSample],
    epochs: int = 15,
    batch_size: int = 32,
    lr: float = 1e-3,
) -> None:
    set_global_seeds(42)
    device = get_device()
    print(f"[TRAIN] Using device: {device}")

    train_loader, val_loader = build_dataloaders(samples, batch_size=batch_size)

    model = PlayerMultiTaskNet(input_dim=INPUT_DIM).to(device)
    bce_loss = nn.BCEWithLogitsLoss()
    ce_loss = nn.CrossEntropyLoss()
    optimizer = optim.Adam(model.parameters(), lr=lr)

    for epoch in range(1, epochs + 1):
        model.train()
        total_loss = 0.0
        for x, y_inj, y_tech, y_tact, y_psych in train_loader:
            x = x.to(device)
            y_inj = y_inj.to(device)
            y_tech = y_tech.to(device)
            y_tact = y_tact.to(device)
            y_psych = y_psych.to(device)

            optimizer.zero_grad()
            out = model(x)

            injury_logits = out["injury_logit"].view(-1)
            tech_logits = out["technical_logits"]
            tact_logits = out["tactical_logits"]
            psych_logits = out["psych_logits"]

            loss_injury = bce_loss(injury_logits, y_inj)
            loss_tech = ce_loss(tech_logits, y_tech)
            loss_tact = ce_loss(tact_logits, y_tact)
            loss_psych = ce_loss(psych_logits, y_psych)

            loss = (
                LOSS_WEIGHTS["injury_risk"] * loss_injury
                + LOSS_WEIGHTS["technical_progress"] * loss_tech
                + LOSS_WEIGHTS["tactical_progress"] * loss_tact
                + LOSS_WEIGHTS["psychological_progress"] * loss_psych
            )

            loss.backward()
            optimizer.step()
            total_loss += loss.item()

        avg_train_loss = total_loss / max(1, len(train_loader))
        print(f"[TRAIN] Epoch {epoch}/{epochs} - Train loss: {avg_train_loss:.4f}")

        if val_loader is not None:
            validate(model, val_loader, device)

    os.makedirs(os.path.dirname(MODEL_PATH) or ".", exist_ok=True)
    torch.save(model.state_dict(), MODEL_PATH)
    print(f"[TRAIN] Model saved to {MODEL_PATH}")


def validate(model: PlayerMultiTaskNet, val_loader: DataLoader, device: torch.device):
    model.eval()
    bce_loss = nn.BCEWithLogitsLoss()
    ce_loss = nn.CrossEntropyLoss()
    total_loss = 0.0
    with torch.no_grad():
        for x, y_inj, y_tech, y_tact, y_psych in val_loader:
            x = x.to(device)
            y_inj = y_inj.to(device)
            y_tech = y_tech.to(device)
            y_tact = y_tact.to(device)
            y_psych = y_psych.to(device)

            out = model(x)
            injury_logits = out["injury_logit"].view(-1)
            tech_logits = out["technical_logits"]
            tact_logits = out["tactical_logits"]
            psych_logits = out["psych_logits"]

            loss_injury = bce_loss(injury_logits, y_inj)
            loss_tech = ce_loss(tech_logits, y_tech)
            loss_tact = ce_loss(tact_logits, y_tact)
            loss_psych = ce_loss(psych_logits, y_psych)

            loss = (
                LOSS_WEIGHTS["injury_risk"] * loss_injury
                + LOSS_WEIGHTS["technical_progress"] * loss_tech
                + LOSS_WEIGHTS["tactical_progress"] * loss_tact
                + LOSS_WEIGHTS["psychological_progress"] * loss_psych
            )
            total_loss += loss.item()

    avg_val_loss = total_loss / max(1, len(val_loader))
    print(f"[VAL] Val loss: {avg_val_loss:.4f}")


# ---- Main entrypoint ---------------------------------------------------------


async def _async_main() -> None:
    samples = await load_samples()
    if not samples:
        print("[TRAIN] No samples available. Run seed_demo first.")
        return
    train_model(samples)


def main() -> None:
    asyncio.run(_async_main())


if __name__ == "__main__":
    main()

