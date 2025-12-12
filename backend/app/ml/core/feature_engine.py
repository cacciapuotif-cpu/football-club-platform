"""
Youth Soccer Feature Engineering Module.
INNOVATIVE feature extraction for young soccer players development.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.models.player import Player
from app.models.session import TrainingSession
from app.models.performance import TechnicalStats, TacticalCognitive, PsychologicalProfile
from app.models.test import PhysicalTest
from app.models.wellness import WellnessData
from app.models.match import Match

logger = logging.getLogger(__name__)


class YouthSoccerFeatureEngine:
    """
    INNOVATIVE feature engineering engine for young soccer players.
    Specific features for youth development and athletic growth.
    """

    def __init__(self, db_session: AsyncSession):
        self.db = db_session
        self.feature_cache = {}

    async def calculate_growth_aware_metrics(self, player_id: str, days_back: int = 90) -> Dict:
        """
        Metrics considering pubertal development and growth.
        """
        result = await self.db.execute(select(Player).where(Player.id == player_id))
        player = result.scalar_one_or_none()

        if not player:
            return {}

        # Biological age vs chronological age
        biological_age = self._estimate_biological_age(player)
        age_factor = biological_age / player.age if player.age else 1.0

        # Age-specific tolerable load
        load_data = await self._get_training_load_data(player_id, days_back)
        tolerance_ratio = self._calculate_load_tolerance(load_data, age_factor)

        return {
            "biological_age_factor": biological_age,
            "load_tolerance_ratio": tolerance_ratio,
            "growth_velocity_indicator": await self._calculate_growth_velocity(player_id),
            "pubertal_development_score": self._estimate_pubertal_stage(player)
        }

    async def calculate_skill_acquisition_metrics(self, player_id: str) -> Dict:
        """
        Measures learning speed and adaptation.
        """
        technical_data = await self._get_technical_improvement_data(player_id)
        tactical_data = await self._get_tactical_learning_data(player_id)

        skill_rate = self._calculate_learning_velocity(technical_data)
        decision_speed = self._calculate_decision_making_improvement(tactical_data)

        return {
            "skill_acquisition_rate": skill_rate,
            "decision_making_velocity": decision_speed,
            "adaptability_index": await self._calculate_adaptability(player_id),
            "consistency_score": await self._calculate_performance_consistency(player_id)
        }

    async def calculate_mental_resilience_metrics(self, player_id: str) -> Dict:
        """
        Psychological metrics specific for young athletes.
        """
        wellness_data = await self._get_wellness_data(player_id, 30)
        match_performance = await self._get_performance_under_pressure(player_id)

        return {
            "pressure_performance_ratio": match_performance.get("pressure_ratio", 0.5),
            "mental_fatigue_resistance": self._calculate_mental_recovery(wellness_data),
            "motivation_consistency": self._calculate_motivation_stability(wellness_data),
            "focus_durability": await self._calculate_focus_metrics(player_id)
        }

    async def create_player_feature_vector(self, player_id: str) -> Dict:
        """
        Creates a complete feature vector for ML.
        """
        growth_metrics = await self.calculate_growth_aware_metrics(player_id)
        skill_metrics = await self.calculate_skill_acquisition_metrics(player_id)
        mental_metrics = await self.calculate_mental_resilience_metrics(player_id)
        physical_metrics = await self._calculate_physical_profile(player_id)

        # Innovative composite features
        composite_features = {
            "potential_gap_score": await self._calculate_potential_gap(player_id),
            "development_trajectory": await self._calculate_trajectory_slope(player_id),
            "risk_benefit_ratio": await self._calculate_risk_benefit(player_id)
        }

        return {
            **growth_metrics,
            **skill_metrics,
            **mental_metrics,
            **physical_metrics,
            **composite_features,
            "timestamp": datetime.utcnow().isoformat()
        }

    # ===== PRIVATE METHODS FOR COMPLEX CALCULATIONS =====

    def _estimate_biological_age(self, player: Player) -> float:
        """Estimates biological age based on physical development."""
        # Simplified implementation - use anthropometric metrics in production
        base_age = player.age or 16
        # Adjustment based on height/weight vs age averages
        height_factor = 1.0
        if player.height and player.weight:
            # Simplified logic for demo
            bmi = player.weight / ((player.height / 100) ** 2)
            if bmi > 22:  # Advanced development
                height_factor = 1.1
            elif bmi < 18:  # Delayed development
                height_factor = 0.9
        return base_age * height_factor

    def _calculate_load_tolerance(self, load_data: List, age_factor: float) -> float:
        """Calculates tolerated load vs applied load ratio."""
        if not load_data:
            return 0.5

        loads = [ld.get('load', 0) for ld in load_data if ld.get('load')]
        if not loads:
            return 0.5

        avg_load = np.mean(loads)
        max_tolerable = 100 * age_factor  # Simplified
        return min(avg_load / max_tolerable, 1.0) if max_tolerable > 0 else 0.5

    def _calculate_learning_velocity(self, tech_data: List) -> float:
        """Calculates learning velocity of technical skills."""
        if len(tech_data) < 2:
            return 0.5

        improvements = []
        for i in range(1, len(tech_data)):
            if tech_data[i].get('value', 0) > tech_data[i-1].get('value', 0):
                improvement = tech_data[i]['value'] - tech_data[i-1]['value']
                improvements.append(improvement)

        return float(np.mean(improvements)) if improvements else 0.0

    async def _calculate_potential_gap(self, player_id: str) -> float:
        """Calculates the gap between estimated potential and current performance."""
        # Simplified implementation
        current_perf = await self._get_current_performance(player_id)
        estimated_potential = await self._estimate_potential(player_id)

        if estimated_potential > 0:
            return current_perf / estimated_potential
        return 0.7  # Default

    async def _get_training_load_data(self, player_id: str, days: int) -> List:
        """Fetches training load data."""
        # Simplified query - in production join with player_sessions
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        # TODO: Implement real query when player_session_data is available
        return []

    async def _get_technical_improvement_data(self, player_id: str) -> List:
        """Fetches technical improvement data."""
        # TODO: Query TechnicalStats ordered by date
        return []

    async def _get_tactical_learning_data(self, player_id: str) -> List:
        """Fetches tactical learning data."""
        # TODO: Query TacticalCognitive ordered by date
        return []

    async def _get_wellness_data(self, player_id: str, days: int) -> List:
        """Fetches wellness data."""
        # TODO: Query WellnessData
        return []

    async def _get_current_performance(self, player_id: str) -> float:
        """Fetches current performance."""
        # TODO: Implement real logic
        return 0.7

    async def _estimate_potential(self, player_id: str) -> float:
        """Estimates player potential."""
        # TODO: Implement potential estimation algorithm
        return 0.85

    # Altri metodi privati semplificati per demo
    async def _calculate_growth_velocity(self, player_id: str) -> float:
        return 0.5

    def _estimate_pubertal_stage(self, player: Player) -> float:
        return 0.5

    def _calculate_decision_making_improvement(self, tactical_data: List) -> float:
        return 0.5

    async def _calculate_adaptability(self, player_id: str) -> float:
        return 0.5

    async def _calculate_performance_consistency(self, player_id: str) -> float:
        return 0.5

    def _calculate_mental_recovery(self, wellness_data: List) -> float:
        return 0.5

    def _calculate_motivation_stability(self, wellness_data: List) -> float:
        return 0.5

    async def _calculate_focus_metrics(self, player_id: str) -> float:
        return 0.5

    async def _calculate_physical_profile(self, player_id: str) -> Dict:
        return {"physical_readiness": 0.7}

    async def _calculate_trajectory_slope(self, player_id: str) -> float:
        return 0.5

    async def _calculate_risk_benefit(self, player_id: str) -> float:
        return 0.5

    async def _get_performance_under_pressure(self, player_id: str) -> Dict:
        return {"pressure_ratio": 0.5}
