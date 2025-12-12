#!/usr/bin/env python3
"""
Seed script isolato per dati demo player progress - senza dipendenze ML
"""

import asyncio
import logging
import random
from datetime import date, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

# Simula i modelli necessari senza importare il modulo ML
class MockPlayer:
    def __init__(self, id, first_name, last_name):
        self.id = id
        self.first_name = first_name
        self.last_name = last_name

class MockTrainingSession:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)

class MockPlayerSession:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)

class MockWellnessData:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)

class MockPlayerTrainingStats:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)

class MockMatch:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)

class MockAttendance:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)

class MockPlayerStats:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)

# Mock DB session
class MockSession:
    def __init__(self):
        self.objects = []

    def add(self, obj):
        self.objects.append(obj)
        # Simula ID assignment
        if not hasattr(obj, 'id') or obj.id is None:
            obj.id = uuid4()

    async def commit(self):
        print(f"Mock commit: {len(self.objects)} oggetti salvati")
        pass

    async def flush(self):
        pass

# Genera giocatori demo
def create_demo_players():
    players = []
    names = [
        ("Marco", "Rossi"), ("Luca", "Bianchi"), ("Giovanni", "Verdi"),
        ("Alessandro", "Neri"), ("Andrea", "Gialli"), ("Matteo", "Blu"),
        ("Davide", "Rosa"), ("Simone", "Azzurri")
    ]

    for first, last in names:
        player = MockPlayer(uuid4(), first, last)
        players.append(player)

    return players

# Genera dati demo
def generate_demo_data():
    print("Generazione dati demo player progress...")

    # Crea giocatori demo
    players = create_demo_players()
    print(f"Creati {len(players)} giocatori demo")

    # Simula seeding
    db = MockSession()

    # Simula sessioni di allenamento e dati wellness per ogni giocatore
    for player in players:
        print(f"Generazione dati per {player.first_name} {player.last_name}")

        # Simula 60 giorni di dati
        today = date.today()
        for i in range(60):
            session_date = today - timedelta(days=59-i)
            dt = datetime.combine(session_date, datetime.min.time())

            # Training session
            session = MockTrainingSession(
                session_date=dt,
                session_type="TRAINING",
                duration_min=random.randint(60, 100),
                team_id=uuid4(),  # mock team
                organization_id=uuid4()  # mock org
            )
            db.add(session)

            # Player session (RPE)
            rpe = random.randint(3, 8)
            load = rpe * session.duration_min
            player_session = MockPlayerSession(
                player_id=player.id,
                session_id=session.id,
                rpe=rpe,
                session_load=load
            )
            db.add(player_session)

            # Wellness data
            wellness = MockWellnessData(
                date=session_date,
                player_id=player.id,
                sleep_hours=round(random.uniform(6.0, 9.0), 1),
                sleep_quality=random.randint(1, 5),
                doms_rating=random.randint(1, 5),
                fatigue_rating=random.randint(1, 5),
                stress_rating=random.randint(1, 5),
                mood_rating=random.randint(1, 5),
                motivation_rating=random.randint(1, 5),
                training_load=load
            )
            db.add(wellness)

            # Training stats (coach ratings)
            if i % 7 == 0:  # Weekly
                trend = random.choice(["improving", "stable", "declining"])
                base_tech = random.randint(5, 8)
                base_tact = random.randint(5, 8)
                base_psych = random.randint(5, 8)

                # Adjust based on trend
                if trend == "improving":
                    base_tech = min(10, base_tech + 1)
                    base_tact = min(10, base_tact + 1)
                    base_psych = min(10, base_psych + 1)
                elif trend == "declining":
                    base_tech = max(1, base_tech - 1)
                    base_tact = max(1, base_tact - 1)
                    base_psych = max(1, base_psych - 1)

                stats = MockPlayerTrainingStats(
                    player_id=player.id,
                    training_session_id=session.id,
                    technical_rating=base_tech,
                    tactical_execution=base_tact,
                    mental_focus=base_psych,
                    attitude_rating=random.randint(5, 9),
                    teamwork_rating=random.randint(5, 9),
                    performance_trend=trend
                )
                db.add(stats)

        # Simula qualche match
        for i in range(6):
            match_date = today - timedelta(days=random.randint(1, 50))
            match_dt = datetime.combine(match_date, datetime.min.time()) + timedelta(hours=15)

            match = MockMatch(
                match_date=match_dt,
                match_type="LEAGUE",
                team_id=uuid4(),
                opponent_name=f"Squadra {random.randint(1, 20)}",
                is_home=random.choice([True, False]),
                goals_for=random.randint(0, 3),
                goals_against=random.randint(0, 3),
                organization_id=uuid4()
            )
            db.add(match)

            # Player stats per match
            minutes = random.randint(45, 90)
            passes = random.randint(20, 50)
            passes_completed = int(passes * random.uniform(0.6, 0.9))
            shots = random.randint(0, 4)
            duels = random.randint(5, 15)

            player_stats = MockPlayerStats(
                player_id=player.id,
                match_id=match.id,
                season=f"{match_date.year}-{match_date.year+1}",
                date=match_date,
                minutes_played=minutes,
                goals=random.randint(0, 1),
                assists=random.randint(0, 1),
                shots=shots,
                shots_on_target=min(shots, random.randint(0, shots)),
                passes_attempted=passes,
                passes_completed=passes_completed,
                tackles_attempted=random.randint(1, 6),
                tackles_success=random.randint(0, 6),
                interceptions=random.randint(0, 3),
                distance_covered_m=random.randint(8000, 11000),
                sprints=random.randint(10, 30),
                performance_index=round(random.uniform(50, 85), 2)
            )
            db.add(player_stats)

    # Commit simulato
    db.commit()

    print("SUCCESSO: Dati demo generati con successo!")
    print(f"   - {len(players)} giocatori")
    print(f"   - ~{len(players) * 60} sessioni di allenamento")
    print(f"   - ~{len(players) * 60} record wellness")
    print(f"   - ~{len(players) * 8} valutazioni coach")
    print(f"   - ~{len(players) * 6} partite")

    return {"seeded_players": len(players), "status": "success"}

if __name__ == "__main__":
    generate_demo_data()
