"""
Add sample alerts for testing the wellness page.
Creates alerts for a few random athletes.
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
from app.models.organization import Organization
from app.models.sessions_wellness import (
    Athlete, Alert, AlertStatus, PredictionSeverity
)


async def add_sample_alerts():
    """Add sample alerts for testing."""
    print("Adding sample alerts...")

    async with async_session_maker() as session:
        # Get all organizations
        orgs_result = await session.execute(select(Organization))
        organizations = list(orgs_result.scalars().all())

        if not organizations:
            print("No organizations found.")
            return

        total_alerts = 0

        for org in organizations:
            print(f"\nProcessing organization: {org.name}")

            # Set RLS context
            await set_rls_context(
                session,
                tenant_id=str(org.id),
                user_id=str(uuid4()),
                user_role="OWNER"
            )

            # Get athletes for this organization
            athletes_result = await session.execute(
                select(Athlete).where(Athlete.tenant_id == org.id).limit(10)
            )
            athletes = list(athletes_result.scalars().all())

            if not athletes:
                print(f"  No athletes found for {org.name}")
                continue

            # Create alerts for some athletes
            severities = [
                PredictionSeverity.MEDIUM,
                PredictionSeverity.HIGH,
                PredictionSeverity.HIGH,
                PredictionSeverity.CRITICAL
            ]

            for i, athlete in enumerate(athletes[:len(severities)]):
                severity = severities[i]
                days_ago = random.randint(0, 5)
                event_ts = datetime.combine(
                    date.today() - timedelta(days=days_ago),
                    datetime.min.time(),
                    tzinfo=timezone.utc
                )

                # Check if alert already exists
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
                        status=AlertStatus.OPEN if days_ago < 3 else AlertStatus.ACKNOWLEDGED,
                        severity=severity,
                        policy_id="high_injury_risk",
                        opened_at=event_ts
                    )
                    session.add(alert)
                    total_alerts += 1

            await session.commit()
            print(f"  Added alerts for {org.name}")

        print(f"\nTotal alerts created: {total_alerts}")


if __name__ == "__main__":
    asyncio.run(add_sample_alerts())
