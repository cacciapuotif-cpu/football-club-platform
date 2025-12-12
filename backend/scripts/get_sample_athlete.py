"""Get a sample athlete ID for testing."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select
from app.database import async_session_maker
from app.models.sessions_wellness import Athlete


async def get_sample():
    """Get sample athlete."""
    async with async_session_maker() as session:
        result = await session.execute(
            select(Athlete).limit(5)
        )
        athletes = result.scalars().all()

        print("\nSample Athlete IDs:")
        for athlete in athletes:
            print(f"  - Athlete ID: {athlete.athlete_id}")
            print(f"    Player ID: {athlete.player_id}")
            print(f"    Tenant ID: {athlete.tenant_id}")
            print()


if __name__ == "__main__":
    asyncio.run(get_sample())
