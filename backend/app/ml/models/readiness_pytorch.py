"""
PyTorch model for athlete readiness prediction.
Multi-task neural network that predicts performance and risk metrics.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, Tuple

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader, TensorDataset

logger = logging.getLogger(__name__)

FEATURE_NAMES = ["age_years", "position_code", "session_load", "wellness_score"]
MODEL_VERSION = "pytorch-readiness-2.0.0"
MODEL_FILENAME = "readiness_pytorch.pt"


class ReadinessNet(nn.Module):
    """
    Multi-task PyTorch model for readiness prediction.

    Outputs:
    - Expected performance (0-100)
    - Confidence interval bounds
    - Overload probability (0-1)
    - Risk classification
    """

    def __init__(self, input_dim: int = 4, hidden_dim: int = 64):
        super().__init__()

        # Shared feature extraction layers
        self.fc1 = nn.Linear(input_dim, hidden_dim)
        self.bn1 = nn.BatchNorm1d(hidden_dim)
        self.dropout1 = nn.Dropout(0.2)

        self.fc2 = nn.Linear(hidden_dim, hidden_dim)
        self.bn2 = nn.BatchNorm1d(hidden_dim)
        self.dropout2 = nn.Dropout(0.2)

        # Task-specific heads
        self.head_performance = nn.Linear(hidden_dim, 1)  # Expected performance
        self.head_uncertainty = nn.Linear(hidden_dim, 1)  # Prediction uncertainty
        self.head_overload = nn.Linear(hidden_dim, 1)     # Overload probability
        self.head_risk = nn.Linear(hidden_dim, 3)         # Risk classification (LOW, MEDIUM, HIGH)

        # Feature importance layer
        self.feature_attention = nn.Linear(input_dim, input_dim)

    def forward(self, x: torch.Tensor) -> Dict[str, torch.Tensor]:
        # Feature attention
        attention_weights = torch.softmax(self.feature_attention(x), dim=1)
        x_weighted = x * attention_weights

        # Shared layers
        h = F.relu(self.bn1(self.fc1(x_weighted)))
        h = self.dropout1(h)
        h = F.relu(self.bn2(self.fc2(h)))
        h = self.dropout2(h)

        # Task outputs
        performance = torch.sigmoid(self.head_performance(h)) * 100  # Scale to 0-100
        uncertainty = torch.relu(self.head_uncertainty(h)) + 1e-6   # Positive uncertainty
        overload_prob = torch.sigmoid(self.head_overload(h))        # 0-1 probability
        risk_logits = self.head_risk(h)                             # Raw logits for classification

        return {
            "performance": performance,
            "uncertainty": uncertainty,
            "overload_probability": overload_prob,
            "risk_logits": risk_logits,
            "feature_importances": attention_weights
        }

    def get_feature_importances(self, x: torch.Tensor) -> Dict[str, float]:
        """Extract feature importances from attention weights."""
        with torch.no_grad():
            attention = torch.softmax(self.feature_attention(x), dim=1)
            # Average across batch
            avg_attention = attention.mean(dim=0).cpu().numpy()
            return {name: float(val) for name, val in zip(FEATURE_NAMES, avg_attention)}


class ReadinessPyTorchService:
    """Service for PyTorch-based readiness prediction."""

    def __init__(self, model_path: Path | None = None):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = ReadinessNet(input_dim=len(FEATURE_NAMES), hidden_dim=64)
        self.model.to(self.device)

        # Feature normalization parameters (will be computed during training)
        self.feature_mean = None
        self.feature_std = None

        if model_path and model_path.exists():
            self.load_model(model_path)
        else:
            logger.info("Model not loaded - will use untrained model or train new one")

    def normalize_features(self, features: np.ndarray) -> torch.Tensor:
        """Normalize features using training statistics."""
        if self.feature_mean is None or self.feature_std is None:
            # Use default normalization if not trained
            feature_mean = np.array([25.0, 2.0, 550.0, 70.0])  # age, position, load, wellness
            feature_std = np.array([5.0, 1.5, 200.0, 15.0])
        else:
            feature_mean = self.feature_mean
            feature_std = self.feature_std

        normalized = (features - feature_mean) / (feature_std + 1e-6)
        return torch.FloatTensor(normalized).to(self.device)

    def predict(self, feature_map: Dict[str, float]) -> Dict:
        """Make prediction from feature dictionary."""
        self.model.eval()

        # Convert feature map to array
        feature_array = np.array([[feature_map[name] for name in FEATURE_NAMES]])

        # Normalize and convert to tensor
        x = self.normalize_features(feature_array)

        with torch.no_grad():
            outputs = self.model(x)

            performance = float(outputs["performance"].cpu().item())
            uncertainty = float(outputs["uncertainty"].cpu().item())
            overload_prob = float(outputs["overload_probability"].cpu().item())
            risk_logits = outputs["risk_logits"].cpu().numpy()[0]
            feature_importances = self.model.get_feature_importances(x)

            # Compute confidence interval using predicted uncertainty
            confidence_lower = max(0.0, performance - 1.96 * uncertainty)
            confidence_upper = min(100.0, performance + 1.96 * uncertainty)

            # Determine risk level from logits
            risk_idx = int(np.argmax(risk_logits))
            risk_levels = ["LOW", "MEDIUM", "HIGH"]
            risk_level = risk_levels[risk_idx]

            # Determine threshold based on performance
            if performance >= 75:
                threshold = "GROWING"
            elif performance >= 60:
                threshold = "NEUTRAL"
            else:
                threshold = "ATTENTION"

            return {
                "expected_performance": performance,
                "confidence_lower": confidence_lower,
                "confidence_upper": confidence_upper,
                "overload_probability": overload_prob,
                "overload_risk_level": risk_level,
                "threshold": threshold,
                "feature_importances": feature_importances,
                "model_version": MODEL_VERSION
            }

    def train(self, X: np.ndarray, y: np.ndarray, epochs: int = 100, batch_size: int = 32) -> Dict:
        """
        Train the PyTorch model.

        Args:
            X: Feature matrix (n_samples, n_features)
            y: Target array (n_samples,) - performance values 0-100
            epochs: Number of training epochs
            batch_size: Batch size for training

        Returns:
            Training metrics dictionary
        """
        logger.info(f"Training ReadinessNet on {len(X)} samples for {epochs} epochs")

        # Compute normalization parameters
        self.feature_mean = X.mean(axis=0)
        self.feature_std = X.std(axis=0) + 1e-6

        # Normalize features
        X_normalized = (X - self.feature_mean) / self.feature_std

        # Create synthetic targets for multi-task learning
        y_normalized = y / 100.0  # Normalize to 0-1

        # Synthetic overload labels (high load + low wellness = overload)
        overload_labels = ((X[:, 2] > 700) & (X[:, 3] < 60)).astype(np.float32)

        # Synthetic risk labels based on performance
        risk_labels = np.zeros(len(y), dtype=np.int64)
        risk_labels[y < 60] = 2  # HIGH risk
        risk_labels[(y >= 60) & (y < 75)] = 1  # MEDIUM risk
        risk_labels[y >= 75] = 0  # LOW risk

        # Create PyTorch datasets
        X_tensor = torch.FloatTensor(X_normalized)
        y_tensor = torch.FloatTensor(y_normalized).unsqueeze(1)
        overload_tensor = torch.FloatTensor(overload_labels).unsqueeze(1)
        risk_tensor = torch.LongTensor(risk_labels)

        dataset = TensorDataset(X_tensor, y_tensor, overload_tensor, risk_tensor)
        dataloader = DataLoader(dataset, batch_size=batch_size, shuffle=True)

        # Training setup
        self.model.train()
        optimizer = torch.optim.Adam(self.model.parameters(), lr=0.001, weight_decay=1e-5)

        performance_criterion = nn.MSELoss()
        overload_criterion = nn.BCELoss()
        risk_criterion = nn.CrossEntropyLoss()

        # Training loop
        losses = []
        for epoch in range(epochs):
            epoch_loss = 0.0
            for batch_X, batch_y, batch_overload, batch_risk in dataloader:
                batch_X = batch_X.to(self.device)
                batch_y = batch_y.to(self.device)
                batch_overload = batch_overload.to(self.device)
                batch_risk = batch_risk.to(self.device)

                optimizer.zero_grad()

                outputs = self.model(batch_X)

                # Multi-task loss
                loss_perf = performance_criterion(outputs["performance"] / 100.0, batch_y)
                loss_overload = overload_criterion(outputs["overload_probability"], batch_overload)
                loss_risk = risk_criterion(outputs["risk_logits"], batch_risk)

                # Uncertainty regularization (encourage reasonable uncertainty)
                loss_uncertainty = torch.mean(torch.abs(outputs["uncertainty"] - 5.0))

                total_loss = loss_perf + 0.5 * loss_overload + 0.5 * loss_risk + 0.01 * loss_uncertainty

                total_loss.backward()
                torch.nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=1.0)
                optimizer.step()

                epoch_loss += total_loss.item()

            avg_loss = epoch_loss / len(dataloader)
            losses.append(avg_loss)

            if (epoch + 1) % 20 == 0:
                logger.info(f"Epoch {epoch+1}/{epochs}, Loss: {avg_loss:.4f}")

        # Compute final metrics
        self.model.eval()
        with torch.no_grad():
            X_tensor = X_tensor.to(self.device)
            outputs = self.model(X_tensor)
            predictions = outputs["performance"].cpu().numpy().flatten()

            mae = float(np.mean(np.abs(predictions - y)))
            rmse = float(np.sqrt(np.mean((predictions - y) ** 2)))
            r2 = float(1 - np.sum((predictions - y) ** 2) / np.sum((y - y.mean()) ** 2))

        logger.info(f"Training complete: MAE={mae:.2f}, RMSE={rmse:.2f}, R²={r2:.3f}")

        return {
            "mae": mae,
            "rmse": rmse,
            "r2": r2,
            "final_loss": losses[-1],
            "training_samples": len(X)
        }

    def save_model(self, model_path: Path):
        """Save model and normalization parameters."""
        model_path.parent.mkdir(parents=True, exist_ok=True)

        checkpoint = {
            "model_state_dict": self.model.state_dict(),
            "feature_mean": self.feature_mean,
            "feature_std": self.feature_std,
            "feature_names": FEATURE_NAMES,
            "model_version": MODEL_VERSION
        }

        torch.save(checkpoint, model_path)
        logger.info(f"Model saved to {model_path}")

    def load_model(self, model_path: Path):
        """Load model and normalization parameters."""
        # Use weights_only=False for compatibility with numpy arrays in checkpoint
        checkpoint = torch.load(model_path, map_location=self.device, weights_only=False)

        self.model.load_state_dict(checkpoint["model_state_dict"])
        self.feature_mean = checkpoint["feature_mean"]
        self.feature_std = checkpoint["feature_std"]

        self.model.eval()
        logger.info(f"Model loaded from {model_path}")
