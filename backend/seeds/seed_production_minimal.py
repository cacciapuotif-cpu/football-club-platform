"""
Minimal Production Seed
Creates only essential data for a new production tenant
"""
import asyncio
import os
from uuid import uuid4
from datetime import datetime, date

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text

# Import models
from app.models.organization import Organization
from app.models.user import User
from app.models.team import Team
from app.config import settings


async def seed_production_minimal():
    """
    Seed minimal production data for first-time setup

    Creates:
    - 1 Organization (club)
    - 1 Admin user
    - 1 Team (Prima Squadra)

    NO demo players, NO demo sessions, NO fake data
    """
    print("🌱 Starting Production Minimal Seed...")

    # Get database URL
    database_url = os.getenv("DATABASE_URL", settings.DATABASE_URL)

    # Create async engine
    engine = create_async_engine(database_url, echo=False)
    async_session = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )

    async with async_session() as session:
        # Check if organization already exists
        result = await session.execute(
            text("SELECT COUNT(*) FROM organizations")
        )
        org_count = result.scalar()

        if org_count > 0:
            print("⚠️  Database already contains organizations. Skipping seed.")
            print("   Use SEED_PROFILE=DEMO_10x10 for demo data")
            return

        # Create Organization
        org_id = uuid4()
        organization = Organization(
            id=org_id,
            name="Football Club Demo",
            slug="fc-demo",
            created_at=datetime.utcnow()
        )
        session.add(organization)

        # Create Admin User
        from app.auth import get_password_hash
        admin_user = User(
            id=uuid4(),
            email="admin@example.com",
            username="admin",
            hashed_password=get_password_hash("admin123"),  # CHANGE IN PRODUCTION!
            first_name="Admin",
            last_name="User",
            role="ADMIN",
            organization_id=org_id,
            is_active=True,
            created_at=datetime.utcnow()
        )
        session.add(admin_user)

        # Create Default Team
        team = Team(
            id=uuid4(),
            name="Prima Squadra",
            category="Senior",
            organization_id=org_id,
            created_at=datetime.utcnow()
        )
        session.add(team)

        await session.commit()

        print("✅ Production seed completed!")
        print("\n📋 Created:")
        print(f"   - Organization: {organization.name}")
        print(f"   - Admin user: {admin_user.email} (password: admin123)")
        print(f"   - Team: {team.name}")
        print("\n⚠️  IMPORTANT:")
        print("   1. Change admin password immediately!")
        print("   2. Configure organization settings")
        print("   3. Start adding players manually or via import")


if __name__ == "__main__":
    asyncio.run(seed_production_minimal())
