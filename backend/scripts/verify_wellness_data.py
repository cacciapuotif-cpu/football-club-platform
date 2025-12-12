"""Verify wellness data is populated."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select, func
from app.database import async_session_maker
from app.models.organization import Organization
from app.models.sessions_wellness import Athlete, Feature, Alert, Prediction


async def verify_data():
    """Verify wellness data."""
    print("Verifying wellness data...\n")

    async with async_session_maker() as session:
        # Count athletes
        athlete_count = await session.execute(select(func.count(Athlete.athlete_id)))
        print(f"Total Athletes: {athlete_count.scalar()}")

        # Count features
        feature_count = await session.execute(select(func.count()).select_from(Feature))
        print(f"Total Features: {feature_count.scalar()}")

        # Count predictions
        pred_count = await session.execute(select(func.count(Prediction.id)))
        print(f"Total Predictions: {pred_count.scalar()}")

        # Count alerts
        alert_count = await session.execute(select(func.count(Alert.id)))
        print(f"Total Alerts: {alert_count.scalar()}")

        print("\nSample of recent features by athlete:")
        # Get sample athletes with features
        athletes = await session.execute(
            select(Athlete).limit(3)
        )

        for athlete in athletes.scalars():
            features = await session.execute(
                select(Feature.feature_name, func.count())
                .where(Feature.athlete_id == athlete.athlete_id)
                .group_by(Feature.feature_name)
            )
            print(f"\n  Athlete {athlete.athlete_id}:")
            for feature_name, count in features:
                print(f"    {feature_name}: {count} records")


if __name__ == "__main__":
    asyncio.run(verify_data())
