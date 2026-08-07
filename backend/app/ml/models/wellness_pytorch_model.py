"""
WellnessNet – Modello PyTorch a 10 features reali per performance prediction.

Architettura multi-task:
  - Performance score (0-100)          regressione
  - Uncertainty bound                  regressione ausiliaria
  - Overload probability (0-1)         classificazione binaria
  - Risk logits (LOW/MEDIUM/HIGH)      classificazione 3-class

Addestrato su dati reali da wellness_data + players (no sintetic data).
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader, TensorDataset

from app.ml.core.wellness_feature_engine import FEATURE_NAMES

logger = logging.getLogger(__name__)

MODEL_VERSION = "wellness-pytorch-1.0.0"
MODEL_FILENAME = "wellness_pytorch.pt"

INPUT_DIM = len(FEATURE_NAMES)  # 10


# ────────────────────────────────────────────────────────────
# Neural Network
# ────────────────────────────────────────────────────────────

class WellnessNet(nn.Module):
    """
    Rete multi-task per readiness/performance prediction da metriche wellness.

    Input  : 10 features normalizzate
    Output :
        performance         – sigmoid × 100  (0–100)
        uncertainty         – relu            (≥ 0)
        overload_probability – sigmoid         (0–1)
        risk_logits         – raw 3-class     (LOW=0, MEDIUM=1, HIGH=2)
        feature_importances – attention weights (10,)
    """

    def __init__(self, input_dim: int = INPUT_DIM, hidden_dim: int = 64):
        super().__init__()

        # Feature attention (softmax su input grezzo)
        self.feature_attention = nn.Linear(input_dim, input_dim)

        # Shared backbone
        self.fc1 = nn.Linear(input_dim, hidden_dim)
        self.bn1 = nn.BatchNorm1d(hidden_dim)
        self.drop1 = nn.Dropout(0.2)

        self.fc2 = nn.Linear(hidden_dim, hidden_dim)
        self.bn2 = nn.BatchNorm1d(hidden_dim)
        self.drop2 = nn.Dropout(0.2)

        # Task heads
        self.head_perf        = nn.Linear(hidden_dim, 1)
        self.head_uncertainty = nn.Linear(hidden_dim, 1)
        self.head_overload    = nn.Linear(hidden_dim, 1)
        self.head_risk        = nn.Linear(hidden_dim, 3)

    def forward(self, x: torch.Tensor) -> Dict[str, torch.Tensor]:
        # Attention ponderata sulle features
        attn = torch.softmax(self.feature_attention(x), dim=1)
        x_w  = x * attn

        # Backbone
        h = F.relu(self.bn1(self.fc1(x_w)))
        h = self.drop1(h)
        h = F.relu(self.bn2(self.fc2(h)))
        h = self.drop2(h)

        return {
            "performance":          torch.sigmoid(self.head_perf(h)) * 100.0,
            "uncertainty":          torch.relu(self.head_uncertainty(h)) + 1e-6,
            "overload_probability": torch.sigmoid(self.head_overload(h)),
            "risk_logits":          self.head_risk(h),
            "feature_importances":  attn,
        }

    def get_feature_importances(self, x: torch.Tensor) -> Dict[str, float]:
        with torch.no_grad():
            attn = torch.softmax(self.feature_attention(x), dim=1)
            avg  = attn.mean(dim=0).cpu().numpy()
        return {name: float(v) for name, v in zip(FEATURE_NAMES, avg)}


# ────────────────────────────────────────────────────────────
# Service  (training + inference)
# ────────────────────────────────────────────────────────────

class WellnessPyTorchService:
    """
    Wrapper per training e inference del WellnessNet.

    Uso training:
        svc = WellnessPyTorchService()
        metrics = svc.train(X, y, epochs=200)
        svc.save_model(Path("..."))

    Uso inference:
        svc = WellnessPyTorchService(model_path=Path("..."))
        result = svc.predict(feature_dict)
    """

    def __init__(self, model_path: Path | None = None):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model  = WellnessNet(input_dim=INPUT_DIM, hidden_dim=64).to(self.device)

        self.feature_mean: np.ndarray | None = None
        self.feature_std:  np.ndarray | None = None

        if model_path and model_path.exists():
            self.load_model(model_path)
            logger.info(f"WellnessNet caricato da {model_path}")
        else:
            logger.info("WellnessNet inizializzato senza pesi – usare train() o load_model()")

    # ── Training ──────────────────────────────────────────

    def train(
        self,
        X: np.ndarray,
        y: np.ndarray,
        epochs: int = 200,
        batch_size: int = 32,
        lr: float = 1e-3,
    ) -> dict:
        """
        Addestra il modello su dati reali.

        Args:
            X       : (N, 10) feature matrix float32
            y       : (N,)    performance scores 0–100 float32
            epochs  : numero di epoche
            batch_size : dimensione batch

        Returns:
            dict con mae, rmse, r2, final_loss, training_samples
        """
        logger.info(f"Training WellnessNet su {len(X)} samples / {epochs} epoche (device={self.device})")

        # Normalizzazione Z-score
        self.feature_mean = X.mean(axis=0)
        self.feature_std  = X.std(axis=0) + 1e-6
        X_norm = (X - self.feature_mean) / self.feature_std

        # Target normalizzato 0-1
        y_norm = (y / 100.0).astype(np.float32)

        # Label sintetiche ausiliarie derivate da y
        overload_labels = (y < 45).astype(np.float32)  # performance bassa → overload
        risk_labels = np.zeros(len(y), dtype=np.int64)
        risk_labels[y < 45]                    = 2  # HIGH
        risk_labels[(y >= 45) & (y < 70)]      = 1  # MEDIUM
        risk_labels[y >= 70]                   = 0  # LOW

        # Tensori
        Xt  = torch.FloatTensor(X_norm)
        yt  = torch.FloatTensor(y_norm).unsqueeze(1)
        ovt = torch.FloatTensor(overload_labels).unsqueeze(1)
        rt  = torch.LongTensor(risk_labels)

        if len(X) < 2:
            raise ValueError("Training WellnessNet richiede almeno 2 samples per BatchNorm")

        effective_batch_size = max(2, min(batch_size, len(X)))
        drop_last = len(X) % effective_batch_size == 1
        dataset    = TensorDataset(Xt, yt, ovt, rt)
        dataloader = DataLoader(
            dataset,
            batch_size=effective_batch_size,
            shuffle=True,
            drop_last=drop_last,
        )
        if drop_last:
            logger.info("Ultimo batch singleton scartato per compatibilita BatchNorm")

        # Ottimizzatore e loss
        optimizer    = torch.optim.Adam(self.model.parameters(), lr=lr, weight_decay=1e-5)
        scheduler    = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)
        loss_perf_fn = nn.MSELoss()
        loss_ovl_fn  = nn.BCELoss()
        loss_risk_fn = nn.CrossEntropyLoss()

        self.model.train()
        losses = []

        for epoch in range(epochs):
            ep_loss = 0.0
            for bX, by, bov, br in dataloader:
                bX  = bX.to(self.device)
                by  = by.to(self.device)
                bov = bov.to(self.device)
                br  = br.to(self.device)

                optimizer.zero_grad()
                out = self.model(bX)

                l_perf = loss_perf_fn(out["performance"] / 100.0, by)
                l_ovl  = loss_ovl_fn(out["overload_probability"], bov)
                l_risk = loss_risk_fn(out["risk_logits"], br)
                l_unc  = torch.mean(torch.abs(out["uncertainty"] - 5.0))

                loss = l_perf + 0.4 * l_ovl + 0.4 * l_risk + 0.01 * l_unc
                loss.backward()
                nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=1.0)
                optimizer.step()

                ep_loss += loss.item()

            avg_loss = ep_loss / len(dataloader)
            losses.append(avg_loss)
            scheduler.step()

            if (epoch + 1) % 50 == 0:
                logger.info(f"  Epoch {epoch+1}/{epochs} | loss={avg_loss:.4f}")

        # Metriche finali su training set
        self.model.eval()
        with torch.no_grad():
            preds = self.model(Xt.to(self.device))["performance"].cpu().numpy().flatten()

        mae  = float(np.mean(np.abs(preds - y)))
        rmse = float(np.sqrt(np.mean((preds - y) ** 2)))
        ss_res = np.sum((preds - y) ** 2)
        ss_tot = np.sum((y - y.mean()) ** 2)
        r2   = float(1 - ss_res / ss_tot) if ss_tot > 0 else 0.0

        logger.info(f"Training completo → MAE={mae:.2f}, RMSE={rmse:.2f}, R²={r2:.4f}")
        return {
            "mae": mae, "rmse": rmse, "r2": r2,
            "final_loss": losses[-1],
            "training_samples": len(X),
        }

    # ── Inference ─────────────────────────────────────────

    def predict(self, feature_map: Dict[str, float]) -> dict:
        """
        Predice performance e overload risk da un dizionario di features.

        Returns:
            expected_performance  float 0-100
            confidence_lower      float
            confidence_upper      float
            overload_probability  float 0-1
            overload_risk_level   str  'LOW'|'MEDIUM'|'HIGH'
            threshold             str  'ATTENTION'|'NEUTRAL'|'GROWING'
            feature_importances   dict[str, float]
            model_version         str
        """
        if self.feature_mean is None:
            raise RuntimeError("Modello non addestrato – chiamare train() o load_model() prima")

        self.model.eval()
        feat_arr = np.array(
            [[feature_map.get(n, 0.0) for n in FEATURE_NAMES]], dtype=np.float32
        )
        x_norm = (feat_arr - self.feature_mean) / self.feature_std
        xt = torch.FloatTensor(x_norm).to(self.device)

        with torch.no_grad():
            out = self.model(xt)

        perf  = float(out["performance"].cpu().item())
        unc   = float(out["uncertainty"].cpu().item())
        ovl   = float(out["overload_probability"].cpu().item())
        rlogits = out["risk_logits"].cpu().numpy()[0]
        importances = self.model.get_feature_importances(xt)

        ci_lo = float(np.clip(perf - 1.96 * unc, 0, 100))
        ci_hi = float(np.clip(perf + 1.96 * unc, 0, 100))

        risk_idx = int(np.argmax(rlogits))
        risk_lvl = ["LOW", "MEDIUM", "HIGH"][risk_idx]

        if perf >= 70:
            threshold = "GROWING"
        elif perf >= 45:
            threshold = "NEUTRAL"
        else:
            threshold = "ATTENTION"

        return {
            "expected_performance":  round(perf, 1),
            "confidence_lower":      round(ci_lo, 1),
            "confidence_upper":      round(ci_hi, 1),
            "overload_probability":  round(ovl, 3),
            "overload_risk_level":   risk_lvl,
            "threshold":             threshold,
            "feature_importances":   importances,
            "model_version":         MODEL_VERSION,
        }

    # ── Persistenza ───────────────────────────────────────

    def save_model(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save({
            "model_state_dict": self.model.state_dict(),
            "feature_mean":     self.feature_mean,
            "feature_std":      self.feature_std,
            "feature_names":    FEATURE_NAMES,
            "model_version":    MODEL_VERSION,
        }, path)
        logger.info(f"Modello salvato → {path}")

    def load_model(self, path: Path) -> None:
        ckpt = torch.load(path, map_location=self.device, weights_only=False)
        self.model.load_state_dict(ckpt["model_state_dict"])
        self.feature_mean = ckpt["feature_mean"]
        self.feature_std  = ckpt["feature_std"]
        self.model.eval()
