"""
Seed demo data for new sessions_wellness model.
Creates Athletes, Features, Alerts, and Predictions for existing players.
"""
import asyncio
import sys
from datetime import datetime, date, timedelta, timezone
from pathlib import Path
from uuid import uuid4
import random

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select
from app.database import async_session_maker, set_rls_context
from app.models.player import Player
from app.models.organization import Organization
from app.models.sessions_wellness import (
    Athlete, Feature, Alert, Prediction,
    AlertStatus, PredictionSeverity
)


async def seed_athletes_and_data():
    """Seed athletes, features, alerts, and predictions for all players."""
    print("Starting to seed new model data...")

    async with async_session_maker() as session:
        # Get all organizations
        orgs_result = await session.execute(select(Organization))
        organizations = list(orgs_result.scalars().all())

        if not organizations:
            print("No organizations found. Please seed organizations first.")
            return

        total_athletes = 0
        total_features = 0
        total_alerts = 0
        total_predictions = 0

        for org in organizations:
            print(f"\nProcessing organization: {org.name}")

            # Set RLS context
            await set_rls_context(
                session,
                tenant_id=str(org.id),
                user_id=str(uuid4()),
                user_role="OWNER"
            )

            # Get all players for this organization
            players_result = await session.execute(
                select(Player).where(Player.organization_id == org.id)
            )
            players = list(players_result.scalars().all())

            if not players:
                print(f"  No players found for {org.name}")
                continue

            print(f"  Found {len(players)} players")

            for player in players:
                # Check if athlete already exists
                athlete_result = await session.execute(
                    select(Athlete).where(
                        Athlete.tenant_id == org.id,
                        Athlete.player_id == player.id
                    )
                )
                athlete = athlete_result.scalar_one_or_none()

                if not athlete:
                    # Create athlete
                    athlete = Athlete(
                        athlete_id=uuid4(),
                        tenant_id=org.id,
                        player_id=player.id,
                        pii_token=f"pii_{player.id}",
                        status="active"
                    )
                    session.add(athlete)
                    await session.flush()
                    total_athletes += 1

                # Generate features for the last 30 days
                today = date.today()
                for days_ago in range(30):
                    event_date = today - timedelta(days=days_ago)
                    event_ts = datetime.combine(event_date, datetime.min.time(), tzinfo=timezone.utc)

                    # Check if features already exist for this date
                    existing_features = await session.execute(
                        select(Feature).where(
                            Feature.tenant_id == org.id,
                            Feature.athlete_id == athlete.athlete_id,
                            Feature.event_ts == event_ts
                        )
                    )
                    if existing_features.first():
                        continue

                    # Generate realistic feature values
                    rnd = random.Random(f"{athlete.athlete_id}:{event_date}")

                    # Readiness score (0-100)
                    base_readiness = 75 + rnd.gauss(0, 10)
                    readiness = max(40, min(100, base_readiness))

                    # Fatigue score (0-100, inverse of readiness)
                    fatigue = 100 - readiness + rnd.gauss(0, 5)
                    fatigue = max(0, min(100, fatigue))

                    # Sleep quality (0-100)
                    sleep = 70 + rnd.gauss(0, 15)
                    sleep = max(30, min(100, sleep))

                    # Stress level (0-100)
                    stress = 40 + rnd.gauss(0, 20)
                    stress = max(0, min(100, stress))

                    # HRV (40-100)
                    hrv = 70 + rnd.gauss(0, 15)
                    hrv = max(40, min(100, hrv))

                    # Create features
                    features_to_add = [
                        Feature(
                            tenant_id=org.id,
                            athlete_id=athlete.athlete_id,
                            feature_name="readiness_score",
                            event_ts=event_ts,
                            feature_value=round(readiness, 2)
                        ),
                        Feature(
                            tenant_id=org.id,
                            athlete_id=athlete.athlete_id,
                            feature_name="fatigue_index",
                            event_ts=event_ts,
                            feature_value=round(fatigue, 2)
                        ),
                        Feature(
                            tenant_id=org.id,
                            athlete_id=athlete.athlete_id,
                            feature_name="sleep_quality",
                            event_ts=event_ts,
                            feature_value=round(sleep, 2)
                        ),
                        Feature(
                            tenant_id=org.id,
                            athlete_id=athlete.athlete_id,
                            feature_name="stress_level",
                            event_ts=event_ts,
                            feature_value=round(stress, 2)
                        ),
                        Feature(
                            tenant_id=org.id,
                            athlete_id=athlete.athlete_id,
                            feature_name="hrv_rmssd",
                            event_ts=event_ts,
                            feature_value=round(hrv, 2)
                        )
                    ]

                    session.add_all(features_to_add)
                    total_features += len(features_to_add)

                    # Generate prediction for recent days
                    if days_ago < 7:
                        # Check if prediction already exists
                        existing_pred = await session.execute(
                            select(Prediction).where(
                                Prediction.tenant_id == org.id,
                                Prediction.athlete_id == athlete.athlete_id,
                                Prediction.event_ts == event_ts
                            )
                        )
                        if not existing_pred.first():
                            # Calculate injury risk based on features
                            risk_score = (fatigue + stress + (100 - sleep) + (100 - hrv)) / 4
                            risk_score = max(0, min(100, risk_score))

                            # Determine severity
                            if risk_score > 75:
                                severity = PredictionSeverity.HIGH
                            elif risk_score > 50:
                                severity = PredictionSeverity.MEDIUM
                            else:
                                severity = PredictionSeverity.LOW

                            prediction = Prediction(
                                id=uuid4(),
                                tenant_id=org.id,
                                athlete_id=athlete.athlete_id,
                                model_version="v1.0.0",
                                score=round(risk_score / 100, 3),
                                severity=severity,
                                drivers={
                                    "fatigue": round(fatigue, 1),
                                    "stress": round(stress, 1),
                                    "sleep_deficit": round(100 - sleep, 1),
                                    "hrv_low": round(100 - hrv, 1)
                                },
                                event_ts=event_ts
                            )
                            session.add(prediction)
                            total_predictions += 1

                            # Create alert if high risk
                            if severity in [PredictionSeverity.HIGH, PredictionSeverity.CRITICAL]:
                                existing_alert = await session.execute(
                                    select(Alert).where(
                                        Alert.tenant_id == org.id,
                                        Alert.athlete_id == athlete.athlete_id,
                                        Alert.opened_at >= event_ts,
                                        Alert.opened_at < event_ts + timedelta(days=1)
                                    )
                                )
                                if not existing_alert.first():
                                    alert = Alert(
                                        id=uuid4(),
                                        tenant_id=org.id,
                                        athlete_id=athlete.athlete_id,
                                        session_id=None,
                                        status=AlertStatus.OPEN,
                                        severity=severity,
                                        policy_id="high_injury_risk",
                                        opened_at=event_ts
                                    )
                                    session.add(alert)
                                    total_alerts += 1

                await session.flush()

            await session.commit()
            print(f"  Completed for {org.name}")

        print("\nSeeding completed!")
        print(f"  Athletes created: {total_athletes}")
        print(f"  Features created: {total_features}")
        print(f"  Predictions created: {total_predictions}")
        print(f"  Alerts created: {total_alerts}")


if __name__ == "__main__":
    asyncio.run(seed_athletes_and_data())
