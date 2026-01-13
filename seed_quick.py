#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Quick seeding script for demo data"""

import sys
import os

# Set UTF-8 encoding for Windows console
if sys.platform == "win32":
    os.system("chcp 65001 >nul 2>&1")
from datetime import date, datetime, timedelta
from pathlib import Path
import random
from uuid import uuid4, UUID

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

from sqlalchemy import create_engine
from sqlalchemy.orm import Session as OrmSession

# Use localhost connection
DATABASE_URL = "postgresql+psycopg://app:changeme@localhost:5432/football_club_platform"
engine = create_engine(DATABASE_URL, echo=False)

# Import models
from app.models import Player, Team, WellnessData, TrainingSession, Organization
from app.models.player import PlayerRole

print("=" * 60)
print("QUICK SEEDING - Football Club Platform")
print("=" * 60)

with OrmSession(engine) as session:
    # 1. Create or get organization
    print("\n[1] Creating/getting organization...")
    org = session.query(Organization).filter(Organization.slug == "fc-demo").first()
    if org:
        print(f"[EXISTS] Organization already exists: {org.name} (ID: {org.id})")
    else:
        org = Organization(
            name="Football Club Demo",
            slug="fc-demo"
        )
        session.add(org)
        session.commit()
        session.refresh(org)
        print(f"[OK] Organization created: {org.name} (ID: {org.id})")

    # 2. Create a team
    print("\n[2] Creating team...")
    team = Team(
        name="Squadra A",
        category="U19",
        organization_id=org.id
    )
    session.add(team)
    session.commit()
    session.refresh(team)
    print(f"[OK] Team created: {team.name} (ID: {team.id})")

    # 3. Create 5 players
    print("\n[3] Creating 5 players...")
    players = []
    player_names = [
        ("Marco", "Rossi", PlayerRole.FW),
        ("Luca", "Bianchi", PlayerRole.MF),
        ("Andrea", "Verdi", PlayerRole.DF),
        ("Matteo", "Neri", PlayerRole.MF),
        ("Giovanni", "Esposito", PlayerRole.GK),
    ]

    for first_name, last_name, role in player_names:
        player = Player(
            first_name=first_name,
            last_name=last_name,
            date_of_birth=date(2005, random.randint(1, 12), random.randint(1, 28)),
            role_primary=role,
            shirt_number=random.randint(1, 99),
            height_cm=random.randint(165, 195),
            weight_kg=random.randint(65, 85),
            phone=f"+39 33{random.randint(10000000, 99999999)}",
            email=f"{first_name.lower()}.{last_name.lower()}@footballclub.com",
            is_active=True,
            team_id=team.id,
            organization_id=org.id
        )
        session.add(player)
        players.append(player)
        print(f"    - {player.first_name} {player.last_name} ({player.role_primary.value})")

    session.commit()
    print(f"[OK] {len(players)} players created")

    # 4. Create wellness data for last 7 days
    print("\n[4] Creating wellness data for last 7 days...")
    today = date.today()
    wellness_count = 0

    for player in players:
        for days_ago in range(7):
            record_date = today - timedelta(days=days_ago)

            # Generate realistic wellness data
            wellness = WellnessData(
                player_id=player.id,
                date=record_date,
                sleep_hours=round(random.uniform(6.0, 9.0), 1),
                sleep_quality=random.randint(3, 5),  # 3=Normal, 4=Good, 5=Excellent
                fatigue_rating=random.randint(3, 8),  # 1=Min, 10=Max
                doms_rating=random.randint(1, 6),  # Muscle soreness
                stress_level=random.randint(2, 6),
                mood_rating=random.randint(5, 9),
                source="app",
                organization_id=org.id
            )
            session.add(wellness)
            wellness_count += 1

    session.commit()
    print(f"[OK] {wellness_count} wellness records created ({len(players)} players x 7 days)")

    session_count = 0  # Training sessions skipped due to schema issues

print("\n" + "=" * 60)
print("SEEDING COMPLETED SUCCESSFULLY!")
print("=" * 60)
print(f"""
Summary:
   - 1 Organization
   - 1 Team
   - 5 Players
   - {wellness_count} Wellness records (7 days per player)

Access the platform:
   Frontend: http://localhost:3000
   Players:  http://localhost:3000/players
   Wellness: http://localhost:3000/wellness
""")
