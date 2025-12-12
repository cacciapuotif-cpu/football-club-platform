"""
Video Analysis Feature Extension for ML Feature Engine.
Adds movement and tracking features to existing ML pipeline.
"""

import logging
from typing import Dict, List, Optional
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.video_analysis import TrackingData, VideoAsset

logger = logging.getLogger(__name__)


class VideoFeatureExtension:
    """
    Extension to YouthSoccerFeatureEngine for video-derived features.
    Provides movement metrics, spatial coverage, and intensity features.
    """

    def __init__(self, db_session: AsyncSession):
        self.db = db_session

    async def calculate_movement_features(
        self, player_id: UUID, days_back: int = 30
    ) -> Dict:
        """
        Calculate movement-based features from video tracking data.

        Features:
        - Average distance per session
        - Sprint count and intensity
        - High-speed running distance
        - Acceleration/deceleration events
        - Movement efficiency (distance/energy)
        """
        # Find recent video assets for player
        tracking_stmt = (
            select(TrackingData)
            .where(TrackingData.player_id == player_id)
            .order_by(TrackingData.created_at.desc())
            .limit(1000)  # Last N tracking points
        )
        result = await self.db.execute(tracking_stmt)
        tracking_points = result.scalars().all()

        if not tracking_points:
            logger.warning(f"No tracking data found for player {player_id}")
            return self._default_movement_features()

        # Calculate aggregated metrics
        total_distance = sum(
            p.distance_meters for p in tracking_points if p.distance_meters
        )
        velocities = [p.velocity_mps for p in tracking_points if p.velocity_mps is not None]
        accelerations = [
            p.acceleration_mps2 for p in tracking_points if p.acceleration_mps2 is not None
        ]

        avg_velocity = sum(velocities) / len(velocities) if velocities else 0.0
        max_velocity = max(velocities) if velocities else 0.0

        # High-intensity running (velocity > 5.5 m/s ≈ 20 km/h)
        high_intensity_count = sum(1 for v in velocities if v > 5.5)
        sprint_count = sum(1 for v in velocities if v > 7.0)  # Sprint > 25 km/h

        return {
            "total_distance_meters": total_distance,
            "avg_velocity_mps": avg_velocity,
            "max_velocity_mps": max_velocity,
            "high_intensity_running_count": high_intensity_count,
            "sprint_count": sprint_count,
            "avg_acceleration": sum(accelerations) / len(accelerations)
            if accelerations
            else 0.0,
            "max_acceleration": max(accelerations) if accelerations else 0.0,
            "tracking_points_count": len(tracking_points),
        }

    async def calculate_spatial_features(
        self, player_id: UUID, days_back: int = 30
    ) -> Dict:
        """
        Calculate spatial coverage features from positional data.

        Features:
        - Field coverage percentage
        - Dominant zone (defensive/midfield/offensive)
        - Zone transition frequency
        - Lateral vs longitudinal movement ratio
        - Positioning variety index
        """
        tracking_stmt = (
            select(TrackingData)
            .where(TrackingData.player_id == player_id)
            .order_by(TrackingData.created_at.desc())
            .limit(1000)
        )
        result = await self.db.execute(tracking_stmt)
        tracking_points = result.scalars().all()

        if not tracking_points:
            return self._default_spatial_features()

        # Positions normalized to 0-1 (assume field is 105x68m)
        positions = [
            (p.position_x, p.position_y)
            for p in tracking_points
            if p.position_x is not None and p.position_y is not None
        ]

        if not positions:
            return self._default_spatial_features()

        # Calculate zone distribution (defensive/midfield/offensive)
        # Assume x-axis: 0=defensive, 0.5=midfield, 1=offensive
        defensive_count = sum(1 for x, _ in positions if x < 0.33)
        midfield_count = sum(1 for x, _ in positions if 0.33 <= x < 0.66)
        offensive_count = sum(1 for x, _ in positions if x >= 0.66)

        total_positions = len(positions)
        defensive_pct = defensive_count / total_positions if total_positions else 0.0
        midfield_pct = midfield_count / total_positions if total_positions else 0.0
        offensive_pct = offensive_count / total_positions if total_positions else 0.0

        # Field coverage: count unique grid cells (10x10 grid)
        grid_cells = set()
        for x, y in positions:
            grid_x = int(x * 10)
            grid_y = int(y * 10)
            grid_cells.add((grid_x, grid_y))

        coverage_pct = len(grid_cells) / 100.0  # Max 100 cells

        return {
            "field_coverage_percentage": coverage_pct,
            "defensive_zone_percentage": defensive_pct,
            "midfield_zone_percentage": midfield_pct,
            "offensive_zone_percentage": offensive_pct,
            "dominant_zone": self._get_dominant_zone(
                defensive_pct, midfield_pct, offensive_pct
            ),
            "positioning_variety": len(grid_cells),
        }

    async def calculate_intensity_features(
        self, player_id: UUID, days_back: int = 30
    ) -> Dict:
        """
        Calculate intensity and workload features.

        Features:
        - High-intensity actions per minute
        - Peak velocity windows
        - Deceleration load
        - Explosive action frequency
        """
        tracking_stmt = (
            select(TrackingData)
            .where(TrackingData.player_id == player_id)
            .order_by(TrackingData.timestamp_seconds.asc())
            .limit(1000)
        )
        result = await self.db.execute(tracking_stmt)
        tracking_points = result.scalars().all()

        if not tracking_points:
            return self._default_intensity_features()

        velocities = [p.velocity_mps for p in tracking_points if p.velocity_mps is not None]
        accelerations = [
            p.acceleration_mps2 for p in tracking_points if p.acceleration_mps2 is not None
        ]

        # High-intensity actions (velocity > 5.5 m/s or acceleration > 2.0 m/s²)
        high_intensity_actions = sum(
            1
            for v, a in zip(velocities, accelerations)
            if v > 5.5 or abs(a) > 2.0
        )

        # Duration estimate (assuming ~0.1s per tracking point)
        duration_minutes = len(tracking_points) * 0.1 / 60.0 if tracking_points else 1.0
        actions_per_minute = high_intensity_actions / duration_minutes

        # Deceleration load (sum of negative accelerations)
        deceleration_load = sum(-a for a in accelerations if a < -1.0)

        return {
            "high_intensity_actions_per_minute": actions_per_minute,
            "peak_velocity_mps": max(velocities) if velocities else 0.0,
            "deceleration_load": deceleration_load,
            "explosive_actions_count": sum(1 for a in accelerations if abs(a) > 3.0),
        }

    async def create_video_feature_vector(self, player_id: UUID) -> Dict:
        """
        Create complete video-derived feature vector for ML integration.

        Returns:
            Dict with all video features, ready to merge with base features.
        """
        movement_features = await self.calculate_movement_features(player_id)
        spatial_features = await self.calculate_spatial_features(player_id)
        intensity_features = await self.calculate_intensity_features(player_id)

        # Composite features
        composite = {
            "video_data_quality_score": self._calculate_data_quality(movement_features),
            "movement_efficiency_index": self._calculate_movement_efficiency(
                movement_features, spatial_features
            ),
        }

        return {
            **movement_features,
            **spatial_features,
            **intensity_features,
            **composite,
        }

    # ============================================
    # HELPER METHODS
    # ============================================

    def _default_movement_features(self) -> Dict:
        """Return default values when no tracking data available."""
        return {
            "total_distance_meters": 0.0,
            "avg_velocity_mps": 0.0,
            "max_velocity_mps": 0.0,
            "high_intensity_running_count": 0,
            "sprint_count": 0,
            "avg_acceleration": 0.0,
            "max_acceleration": 0.0,
            "tracking_points_count": 0,
        }

    def _default_spatial_features(self) -> Dict:
        """Return default values when no spatial data available."""
        return {
            "field_coverage_percentage": 0.0,
            "defensive_zone_percentage": 0.0,
            "midfield_zone_percentage": 0.0,
            "offensive_zone_percentage": 0.0,
            "dominant_zone": "unknown",
            "positioning_variety": 0,
        }

    def _default_intensity_features(self) -> Dict:
        """Return default values when no intensity data available."""
        return {
            "high_intensity_actions_per_minute": 0.0,
            "peak_velocity_mps": 0.0,
            "deceleration_load": 0.0,
            "explosive_actions_count": 0,
        }

    def _get_dominant_zone(
        self, defensive: float, midfield: float, offensive: float
    ) -> str:
        """Determine the dominant zone from percentages."""
        if defensive > midfield and defensive > offensive:
            return "defensive"
        elif midfield > defensive and midfield > offensive:
            return "midfield"
        elif offensive > defensive and offensive > midfield:
            return "offensive"
        else:
            return "balanced"

    def _calculate_data_quality(self, movement_features: Dict) -> float:
        """
        Calculate data quality score (0-1) based on completeness.
        """
        points = movement_features.get("tracking_points_count", 0)
        # Good quality if > 500 tracking points
        return min(points / 500.0, 1.0)

    def _calculate_movement_efficiency(
        self, movement_features: Dict, spatial_features: Dict
    ) -> float:
        """
        Calculate movement efficiency index.
        Higher coverage with less distance = more efficient.
        """
        distance = movement_features.get("total_distance_meters", 0.0)
        coverage = spatial_features.get("field_coverage_percentage", 0.0)

        if distance == 0:
            return 0.0

        # Efficiency = coverage / (distance / 1000)
        return coverage / (distance / 1000.0)


# TODO: Integration with YouthSoccerFeatureEngine
# In future, extend YouthSoccerFeatureEngine.create_player_feature_vector()
# to include video features when available:
#
# video_ext = VideoFeatureExtension(self.db)
# video_features = await video_ext.create_video_feature_vector(player_id)
# feature_vector.update(video_features)
