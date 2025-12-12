"""
PyTorch model for youth performance prediction with explainability.
Multi-output neural network for comprehensive athlete assessment.
"""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader, TensorDataset

logger = logging.getLogger(__name__)

MODEL_VERSION = "pytorch-performance-2.0.0"
MODEL_FILENAME = "performance_pytorch.pt"

FEATURE_NAMES = [
    'biological_age_factor', 'load_tolerance_ratio', 'skill_acquisition_rate',
    'decision_making_velocity', 'pressure_performance_ratio',
    'mental_fatigue_resistance', 'potential_gap_score', 'development_trajectory'
]


class PerformanceNet(nn.Module):
    """
    Multi-task PyTorch model for youth performance prediction.

    Outputs:
    - Performance 7 days
    - Performance 30 days
    - Growth potential
    - Injury risk
    """

    def __init__(self, input_dim: int = 8, hidden_dim: int = 128):
        super().__init__()

        # Shared feature extraction
        self.fc1 = nn.Linear(input_dim, hidden_dim)
        self.bn1 = nn.BatchNorm1d(hidden_dim)
        self.dropout1 = nn.Dropout(0.3)

        self.fc2 = nn.Linear(hidden_dim, hidden_dim)
        self.bn2 = nn.BatchNorm1d(hidden_dim)
        self.dropout2 = nn.Dropout(0.3)

        self.fc3 = nn.Linear(hidden_dim, hidden_dim // 2)
        self.bn3 = nn.BatchNorm1d(hidden_dim // 2)

        # Task-specific heads
        self.head_perf_7d = nn.Sequential(
            nn.Linear(hidden_dim // 2, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()  # 0-1 range, will scale to 0-100
        )

        self.head_perf_30d = nn.Sequential(
            nn.Linear(hidden_dim // 2, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )

        self.head_growth = nn.Sequential(
            nn.Linear(hidden_dim // 2, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()  # 0-1 range
        )

        self.head_injury = nn.Sequential(
            nn.Linear(hidden_dim // 2, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()  # 0-1 probability
        )

        # Feature importance via attention
        self.feature_attention = nn.Sequential(
            nn.Linear(input_dim, input_dim),
            nn.Tanh()
        )

    def forward(self, x: torch.Tensor) -> Dict[str, torch.Tensor]:
        # Feature attention
        attention = torch.softmax(self.feature_attention(x), dim=1)
        x_weighted = x * attention

        # Shared layers
        h = F.relu(self.bn1(self.fc1(x_weighted)))
        h = self.dropout1(h)
        h = F.relu(self.bn2(self.fc2(h)))
        h = self.dropout2(h)
        h = F.relu(self.bn3(self.fc3(h)))

        # Task outputs
        perf_7d = self.head_perf_7d(h) * 100  # Scale to 0-100
        perf_30d = self.head_perf_30d(h) * 100
        growth = self.head_growth(h)
        injury = self.head_injury(h)

        return {
            "performance_7d": perf_7d,
            "performance_30d": perf_30d,
            "growth_potential": growth,
            "injury_risk": injury,
            "feature_importances": attention
        }


class YouthPerformancePyTorchPredictor:
    """PyTorch-based predictor for youth performance with explainability."""

    def __init__(self, model_path: Path | None = None):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = PerformanceNet(input_dim=len(FEATURE_NAMES), hidden_dim=128)
        self.model.to(self.device)

        self.feature_mean = None
        self.feature_std = None
        self.is_trained = False
        self.last_training_date = None

        if model_path and model_path.exists():
            self.load_model(model_path)
        else:
            logger.info("Model not loaded - will use untrained model")

    def prepare_features(self, feature_dict: Dict) -> np.ndarray:
        """Prepare features from dictionary."""
        feature_vector = []
        for feat in FEATURE_NAMES:
            feature_vector.append(feature_dict.get(feat, 0.5))
        return np.array(feature_vector).reshape(1, -1)

    def normalize_features(self, features: np.ndarray) -> torch.Tensor:
        """Normalize features using training statistics."""
        if self.feature_mean is None or self.feature_std is None:
            # Default normalization
            feature_mean = np.ones(len(FEATURE_NAMES)) * 0.5
            feature_std = np.ones(len(FEATURE_NAMES)) * 0.2
        else:
            feature_mean = self.feature_mean
            feature_std = self.feature_std

        normalized = (features - feature_mean) / (feature_std + 1e-6)
        return torch.FloatTensor(normalized).to(self.device)

    def predict(self, feature_dict: Dict) -> Dict:
        """
        Predict performance and generate explanations.

        Returns:
            Dictionary with predictions, confidence, explanations, and recommendations
        """
        if not self.is_trained:
            return self._get_default_prediction()

        self.model.eval()

        try:
            # Prepare and normalize features
            features = self.prepare_features(feature_dict)
            x = self.normalize_features(features)

            with torch.no_grad():
                outputs = self.model(x)

                # Extract predictions
                perf_7d = float(outputs["performance_7d"].cpu().item())
                perf_30d = float(outputs["performance_30d"].cpu().item())
                growth_potential = float(outputs["growth_potential"].cpu().item())
                injury_risk = float(outputs["injury_risk"].cpu().item())

                # Get feature importances
                importances = outputs["feature_importances"].cpu().numpy()[0]
                feature_importances = {name: float(val) for name, val in zip(FEATURE_NAMES, importances)}

                # Generate explanations
                explanations = self._generate_explanation(feature_dict, feature_importances)
                recommendations = self._generate_recommendations(feature_dict, injury_risk)

                return {
                    "predictions": {
                        "performance_7d": round(perf_7d, 1),
                        "performance_30d": round(perf_30d, 1),
                        "growth_potential": round(growth_potential, 3),
                        "injury_risk": round(injury_risk, 3)
                    },
                    "confidence": self._calculate_confidence(feature_importances),
                    "explanations": explanations,
                    "recommendations": recommendations,
                    "feature_importances": feature_importances,
                    "timestamp": datetime.utcnow().isoformat(),
                    "model_version": MODEL_VERSION
                }

        except Exception as e:
            logger.error(f"Prediction error: {e}", exc_info=True)
            return self._get_default_prediction()

    def train(self, training_data: List, epochs: int = 200, batch_size: int = 32) -> Dict:
        """
        Train the PyTorch model.

        Args:
            training_data: List of (feature_dict, [perf_7d, perf_30d, growth, injury])
            epochs: Number of training epochs
            batch_size: Batch size

        Returns:
            Training metrics
        """
        if not training_data:
            logger.warning("No training data provided")
            return {}

        logger.info(f"Training PerformanceNet on {len(training_data)} samples")

        # Prepare data
        features_list = []
        targets_list = []

        for feature_dict, target_list in training_data:
            feature_vec = self.prepare_features(feature_dict)
            features_list.append(feature_vec[0])
            targets_list.append(target_list)

        X = np.array(features_list)
        y = np.array(targets_list)

        # Compute normalization
        self.feature_mean = X.mean(axis=0)
        self.feature_std = X.std(axis=0) + 1e-6

        X_normalized = (X - self.feature_mean) / self.feature_std

        # Create tensors
        X_tensor = torch.FloatTensor(X_normalized)
        y_tensor = torch.FloatTensor(y)

        dataset = TensorDataset(X_tensor, y_tensor)
        dataloader = DataLoader(dataset, batch_size=batch_size, shuffle=True)

        # Training setup
        self.model.train()
        optimizer = torch.optim.AdamW(self.model.parameters(), lr=0.001, weight_decay=1e-4)
        scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='min', factor=0.5, patience=10)

        # Training loop
        losses = []
        for epoch in range(epochs):
            epoch_loss = 0.0

            for batch_X, batch_y in dataloader:
                batch_X = batch_X.to(self.device)
                batch_y = batch_y.to(self.device)

                optimizer.zero_grad()

                outputs = self.model(batch_X)

                # Multi-task loss (MSE for each output)
                loss_7d = F.mse_loss(outputs["performance_7d"] / 100.0, batch_y[:, 0:1] / 100.0)
                loss_30d = F.mse_loss(outputs["performance_30d"] / 100.0, batch_y[:, 1:2] / 100.0)
                loss_growth = F.mse_loss(outputs["growth_potential"], batch_y[:, 2:3])
                loss_injury = F.mse_loss(outputs["injury_risk"], batch_y[:, 3:4])

                total_loss = loss_7d + loss_30d + 0.5 * loss_growth + 0.5 * loss_injury

                total_loss.backward()
                torch.nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=1.0)
                optimizer.step()

                epoch_loss += total_loss.item()

            avg_loss = epoch_loss / len(dataloader)
            losses.append(avg_loss)
            scheduler.step(avg_loss)

            if (epoch + 1) % 50 == 0:
                logger.info(f"Epoch {epoch+1}/{epochs}, Loss: {avg_loss:.4f}")

        self.is_trained = True
        self.last_training_date = datetime.utcnow()

        # Compute metrics
        self.model.eval()
        with torch.no_grad():
            X_tensor = X_tensor.to(self.device)
            outputs = self.model(X_tensor)

            pred_7d = outputs["performance_7d"].cpu().numpy().flatten()
            true_7d = y[:, 0]

            mae = float(np.mean(np.abs(pred_7d - true_7d)))
            rmse = float(np.sqrt(np.mean((pred_7d - true_7d) ** 2)))
            r2 = float(1 - np.sum((pred_7d - true_7d) ** 2) / np.sum((true_7d - true_7d.mean()) ** 2))

        logger.info(f"Training complete: MAE={mae:.2f}, RMSE={rmse:.2f}, R²={r2:.3f}")

        return {
            "mae": mae,
            "rmse": rmse,
            "r2": r2,
            "final_loss": losses[-1],
            "training_samples": len(X)
        }

    def _generate_explanation(self, features: Dict, importances: Dict) -> Dict:
        """Generate human-readable explanations."""
        explanations = {
            "primary_factors": [],
            "growth_insights": [],
            "risk_factors": []
        }

        # Analyze top features
        sorted_features = sorted(importances.items(), key=lambda x: x[1], reverse=True)
        top_3 = sorted_features[:3]

        for feat_name, importance in top_3:
            feat_value = features.get(feat_name, 0.5)

            if feat_name == 'skill_acquisition_rate' and feat_value > 0.7:
                explanations["primary_factors"].append(
                    f"Eccellente velocità di apprendimento (+{int(importance*100)}% impatto)"
                )
            elif feat_name == 'mental_fatigue_resistance' and feat_value < 0.4:
                explanations["primary_factors"].append(
                    f"Resistenza mentale da sviluppare ({int(importance*100)}% impatto)"
                )
            elif feat_name == 'load_tolerance_ratio' and feat_value > 0.75:
                explanations["risk_factors"].append(
                    f"Carico elevato rilevato (attenzione al recupero)"
                )

        # Growth insights
        if features.get('potential_gap_score', 1.0) < 0.8:
            explanations["growth_insights"].append(
                "Ampio margine di crescita: potenziale non ancora espresso"
            )

        if features.get('development_trajectory', 0.5) > 0.7:
            explanations["growth_insights"].append(
                "Traiettoria di sviluppo positiva: tendenza in crescita"
            )

        return explanations

    def _generate_recommendations(self, features: Dict, injury_risk: float) -> List[str]:
        """Generate actionable recommendations."""
        recommendations = []

        # Mental training
        if features.get('mental_fatigue_resistance', 0.5) < 0.4:
            recommendations.append(
                "🧠 Focus mentale: esercizi di concentrazione 10-15 min/giorno"
            )

        # Skill development
        if features.get('skill_acquisition_rate', 0.5) > 0.7:
            recommendations.append(
                "⚽ Fase di apprendimento ottimale: aumentare complessità tecnica"
            )

        # Load management
        if injury_risk > 0.35:
            recommendations.append(
                "⚠️ Rischio infortuni elevato: ridurre carico e monitorare recupero"
            )
        elif features.get('load_tolerance_ratio', 0.5) > 0.8:
            recommendations.append(
                "📊 Carico vicino al limite: programmare giorni di recupero attivo"
            )

        # Potential development
        if features.get('potential_gap_score', 0.5) < 0.7:
            recommendations.append(
                "💎 Lavorare su motivazione e aspetti mentali per esprimere il potenziale"
            )

        # Decision making
        if features.get('decision_making_velocity', 0.5) < 0.5:
            recommendations.append(
                "🎯 Esercizi decisionaliper migliorare velocità di lettura del gioco"
            )

        if not recommendations:
            recommendations.append(
                "✅ Mantenere il programma attuale e monitorare progressi"
            )

        return recommendations

    def _calculate_confidence(self, importances: Dict) -> float:
        """Calculate prediction confidence based on feature importance distribution."""
        importance_values = list(importances.values())

        # High confidence when features have balanced importance
        variance = np.var(importance_values)
        concentration = max(importance_values)

        # Penalize if one feature dominates
        if concentration > 0.7:
            return 0.6
        elif variance < 0.01:  # Too uniform
            return 0.7
        else:
            return 0.85

    def _get_default_prediction(self) -> Dict:
        """Default prediction when model is not trained."""
        return {
            "predictions": {
                "performance_7d": 65.0,
                "performance_30d": 68.0,
                "growth_potential": 0.75,
                "injury_risk": 0.25
            },
            "confidence": 0.3,
            "explanations": {
                "primary_factors": ["⏳ Modello PyTorch in fase di calibrazione"],
                "growth_insights": ["📊 Raccolta dati iniziale in corso"],
                "risk_factors": []
            },
            "recommendations": [
                "📈 Continuare raccolta dati per almeno 2 settimane per predizioni accurate"
            ],
            "feature_importances": {feat: 1.0/len(FEATURE_NAMES) for feat in FEATURE_NAMES},
            "timestamp": datetime.utcnow().isoformat(),
            "model_version": MODEL_VERSION
        }

    def save_model(self, model_path: Path):
        """Save PyTorch model and parameters."""
        model_path.parent.mkdir(parents=True, exist_ok=True)

        checkpoint = {
            "model_state_dict": self.model.state_dict(),
            "feature_mean": self.feature_mean,
            "feature_std": self.feature_std,
            "is_trained": self.is_trained,
            "last_training_date": self.last_training_date.isoformat() if self.last_training_date else None,
            "model_version": MODEL_VERSION
        }

        torch.save(checkpoint, model_path)
        logger.info(f"PyTorch model saved to {model_path}")

    def load_model(self, model_path: Path):
        """Load PyTorch model and parameters."""
        # Use weights_only=False for compatibility with numpy arrays in checkpoint
        checkpoint = torch.load(model_path, map_location=self.device, weights_only=False)

        self.model.load_state_dict(checkpoint["model_state_dict"])
        self.feature_mean = checkpoint["feature_mean"]
        self.feature_std = checkpoint["feature_std"]
        self.is_trained = checkpoint.get("is_trained", True)

        if checkpoint.get("last_training_date"):
            self.last_training_date = datetime.fromisoformat(checkpoint["last_training_date"])

        self.model.eval()
        logger.info(f"PyTorch model loaded from {model_path}")

    def get_model_info(self) -> Dict:
        """Get model information."""
        return {
            "is_trained": self.is_trained,
            "last_training": self.last_training_date.isoformat() if self.last_training_date else None,
            "n_features": len(FEATURE_NAMES),
            "model_type": "PyTorch Multi-Task Neural Network",
            "model_version": MODEL_VERSION,
            "device": str(self.device)
        }
