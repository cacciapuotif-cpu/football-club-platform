"""
Import PlayerMaker XLSX data into football-club-platform database.

What this script creates:
  - Season "2025/2026"
  - 7 Teams (First Team / U19 / U17 / U16 / U15 / U14 / Academy)
  - Players (unique per team, with external_id = PlayerMaker Player Id)
  - Training Sessions (one per unique PlayerMaker Session Id)
  - Training Attendance + Metrics per player per session

Unit conversions:
  - Distance: m  → km  (÷ 1000)  for  total_distance
  - Speed:    m/s → km/h (× 3.6) for  top_speed
  - HSR:      m   (no conversion)
  - sprint_count, accel_count: count (no conversion)

Run inside the backend container:
    docker exec football_club_platform_backend python scripts/import_playermaker.py
"""

import asyncio
import sys
from datetime import date, datetime
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).parent.parent))

import openpyxl
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session_maker, set_rls_context
from app.models import Organization, Player, Season, Team, TrainingSession
from app.models.player import DominantFoot, PlayerRole
from app.models.session import SessionType
from app.models.training_eav import TrainingAttendance, TrainingMetric

# ─── CONFIG ────────────────────────────────────────────────────────────────────

IMPORTS_BASE = Path(__file__).parent.parent / "imports" / "playermaker"

TEAM_MAP = {
    "First Team (Serie D)": {
        "file": IMPORTS_BASE / "primo team" / "Crema 1908First Team_2025-09-01-2026-02-27.xlsx",
        "category": "Serie D",
    },
    "U19": {
        "file": IMPORTS_BASE / "Juniores U19M" / "Crema 1908U19_2025-09-01-2026-02-27.xlsx",
        "category": "U19",
    },
    "U17": {
        "file": IMPORTS_BASE / "U17M" / "Crema 1908U17_2025-09-01-2026-02-27.xlsx",
        "category": "U17",
    },
    "U16": {
        "file": IMPORTS_BASE / "U16M" / "Crema 1908U16_2025-09-01-2026-02-27.xlsx",
        "category": "U16",
    },
    "U15": {
        "file": IMPORTS_BASE / "U15M" / "Crema 1908U15_2025-09-01-2026-02-27.xlsx",
        "category": "U15",
    },
    "U14": {
        "file": IMPORTS_BASE / "U14M" / "Crema 1908U14_2025-09-01-2026-02-27.xlsx",
        "category": "U14",
    },
    "Academy (U13-U12)": {
        "file": IMPORTS_BASE / "Academy Program M" / "Crema 1908Academy Program_2025-09-01-2026-02-27.xlsx",
        "category": "U13",
    },
}

ROLE_MAP = {
    "Goalkeepers": PlayerRole.GK,
    "Defenders": PlayerRole.DF,
    "Midfielders": PlayerRole.MF,
    "Forwards": PlayerRole.FW,
}

FOOT_MAP = {
    "Right": DominantFoot.RIGHT,
    "Left": DominantFoot.LEFT,
    "Both": DominantFoot.BOTH,
}

PLACEHOLDER_DOB = date(1900, 1, 1)


# ─── HELPERS ───────────────────────────────────────────────────────────────────

def parse_player_name(name: str) -> tuple[str, str]:
    """Split 'E. Bettinelli' → ('E.', 'Bettinelli'). Handles multi-word surnames."""
    parts = name.strip().split(" ", 1)
    if len(parts) == 1:
        return parts[0], parts[0]
    return parts[0], parts[1]


def parse_dob(dob_val) -> date:
    """Parse DOB from PlayerMaker. Format 'DD/MM/YY' or datetime or returns placeholder."""
    if not dob_val or dob_val == "N/A" or dob_val == 0:
        return PLACEHOLDER_DOB
    if isinstance(dob_val, datetime):
        return dob_val.date()
    if isinstance(dob_val, date):
        return dob_val
    if isinstance(dob_val, str) and dob_val not in ("N/A", ""):
        try:
            parts = dob_val.split("/")
            if len(parts) == 3:
                day, month, year_2d = int(parts[0]), int(parts[1]), int(parts[2])
                year = 2000 + year_2d if year_2d < 50 else 1900 + year_2d
                return date(year, month, day)
        except Exception:
            pass
    return PLACEHOLDER_DOB


def safe_float(val) -> float | None:
    """Convert to float, return None if 0/null/invalid."""
    try:
        f = float(val)
        return f if f != 0.0 else None
    except (TypeError, ValueError):
        return None


def safe_int(val, max_val: int | None = None) -> int | None:
    """Convert to int, optionally capped at max_val."""
    try:
        i = int(float(val))
        if max_val is not None:
            i = min(i, max_val)
        return i if i > 0 else None
    except (TypeError, ValueError):
        return None


def read_xlsx(path: Path) -> tuple[list, list[list]]:
    """Read XLSX, returning (headers_row8, data_rows_from_9)."""
    wb = openpyxl.load_workbook(str(path), read_only=True, data_only=True)
    ws = wb.active
    headers: list = []
    rows: list[list] = []
    for i, row in enumerate(ws.iter_rows(values_only=True), 1):
        if i == 8:
            headers = list(row)
        elif i > 8:
            rows.append(list(row))
    wb.close()
    return headers, rows


def to_datetime(val) -> datetime:
    """Ensure val is datetime."""
    if isinstance(val, datetime):
        return val
    if isinstance(val, date):
        return datetime(val.year, val.month, val.day)
    return datetime.now()


# ─── DB OPERATIONS ─────────────────────────────────────────────────────────────

async def get_organization(session: AsyncSession) -> Organization:
    result = await session.execute(select(Organization).limit(1))
    org = result.scalar_one_or_none()
    if not org:
        raise RuntimeError("No organization found. Run seed_demo_data.py first.")
    return org


async def get_or_create_season(session: AsyncSession, org_id) -> Season:
    result = await session.execute(
        select(Season).where(Season.name == "2025/2026", Season.organization_id == org_id)
    )
    season = result.scalar_one_or_none()
    if not season:
        season = Season(
            name="2025/2026",
            start_date=date(2025, 9, 1),
            end_date=date(2026, 6, 30),
            is_active=True,
            organization_id=org_id,
        )
        session.add(season)
        await session.flush()
        print("  [+] Stagione creata: 2025/2026")
    else:
        print("  [=] Stagione esistente: 2025/2026")
    return season


async def get_or_create_team(
    session: AsyncSession, name: str, category: str, season_id, org_id
) -> Team:
    result = await session.execute(
        select(Team).where(
            Team.name == name,
            Team.organization_id == org_id,
            Team.season_id == season_id,
        )
    )
    team = result.scalar_one_or_none()
    if not team:
        team = Team(name=name, category=category, season_id=season_id, organization_id=org_id)
        session.add(team)
        await session.flush()
        print(f"  [+] Team creato: {name} ({category})")
    else:
        print(f"  [=] Team esistente: {name}")
    return team


async def get_or_create_player(
    session: AsyncSession, pdata: dict, team_id, org_id
) -> Player:
    external_id = str(pdata["player_id"])
    result = await session.execute(
        select(Player).where(Player.external_id == external_id)
    )
    player = result.scalar_one_or_none()
    if not player:
        first_name, last_name = parse_player_name(pdata["name"])
        dob = parse_dob(pdata.get("dob"))
        role = ROLE_MAP.get(pdata.get("pos_category", ""), PlayerRole.MF)
        foot = FOOT_MAP.get(pdata.get("dominant_leg", "Right"), DominantFoot.RIGHT)
        h = safe_float(pdata.get("height"))
        w = safe_float(pdata.get("weight"))
        player = Player(
            external_id=external_id,
            first_name=first_name,
            last_name=last_name,
            date_of_birth=dob,
            nationality="IT",
            role_primary=role,
            dominant_foot=foot,
            height_cm=h,
            weight_kg=w,
            team_id=team_id,
            organization_id=org_id,
            is_active=True,
            consent_given=False,
        )
        session.add(player)
        await session.flush()
    return player


async def get_or_create_training_session(
    session: AsyncSession, sdata: dict, team_id, org_id
) -> TrainingSession:
    desc_marker = f"pm_id:{sdata['session_id']}"
    result = await session.execute(
        select(TrainingSession).where(
            TrainingSession.team_id == team_id,
            TrainingSession.description == desc_marker,
        )
    )
    ts = result.scalar_one_or_none()
    if not ts:
        is_match = sdata.get("session_type") == "Match"
        focus = (
            f"Partita - {sdata.get('opponent', 'N/A')}"
            if is_match
            else (sdata.get("phase_type") or "Training")
        )
        duration = safe_int(sdata.get("duration_min")) or 60
        ts = TrainingSession(
            session_date=to_datetime(sdata["date"]),
            session_type=SessionType.TRAINING,
            duration_min=duration,
            team_id=team_id,
            organization_id=org_id,
            focus=focus,
            description=desc_marker,
        )
        session.add(ts)
        await session.flush()
    return ts


async def upsert_attendance_and_metrics(
    session: AsyncSession,
    training_session_id,
    player_id,
    org_id,
    row: list,
) -> bool:
    """Create attendance + metrics for one player row. Returns True if created."""
    result = await session.execute(
        select(TrainingAttendance).where(
            TrainingAttendance.training_session_id == training_session_id,
            TrainingAttendance.player_id == player_id,
        )
    )
    attendance = result.scalar_one_or_none()
    if attendance:
        return False  # already imported

    minutes = safe_int(row[27], max_val=300)  # Player Participation Time

    attendance = TrainingAttendance(
        training_session_id=training_session_id,
        player_id=player_id,
        organization_id=org_id,
        status="present",
        minutes=minutes,
    )
    session.add(attendance)
    await session.flush()

    # Build metrics list with unit conversions
    distance_m = safe_float(row[55])
    top_speed_ms = safe_float(row[54])

    metrics: list[tuple[str, float | None, str]] = [
        # GPS standard metrics (match catalog units)
        ("total_distance", (distance_m / 1000) if distance_m else None, "km"),
        ("top_speed", (top_speed_ms * 3.6) if top_speed_ms else None, "km/h"),
        ("sprint_count", safe_float(row[61]), "#"),
        ("hsr", safe_float(row[57]), "m"),                           # HID Covered (m)
        ("accel_count", safe_float(row[69]), "#"),                   # Intense Acc/Decl
        # PlayerMaker ball-sensor metrics (custom keys with pm_ prefix)
        ("pm_work_rate", safe_float(row[56]), "m/min"),
        ("pm_total_touches", safe_float(row[28]), "#"),
        ("pm_touches_left", safe_float(row[29]), "#"),
        ("pm_touches_right", safe_float(row[30]), "#"),
        ("pm_releases", safe_float(row[32]), "#"),
        ("pm_releases_left", safe_float(row[33]), "#"),
        ("pm_releases_right", safe_float(row[34]), "#"),
        ("pm_total_possessions", safe_float(row[42]), "#"),
        ("pm_one_touch", safe_float(row[43]), "#"),
        ("pm_successful_passes", safe_float(row[51]), "#"),
        ("pm_lost_possessions", safe_float(row[52]), "#"),
        ("pm_regains", safe_float(row[53]), "#"),
        ("pm_release_velocity_avg", safe_float(row[100]), "m/s"),
        ("pm_release_velocity_max", safe_float(row[99]), "m/s"),
        ("pm_release_index_beta_total", safe_float(row[171]), "score"),
        ("pm_release_index_beta_l", safe_float(row[172]), "score"),
        ("pm_release_index_beta_r", safe_float(row[173]), "score"),
        ("pm_touches_per_min", safe_float(row[31]), "#/min"),
        ("pm_hid_per_min", safe_float(row[58]), "m/min"),
        ("pm_sprint_distance", safe_float(row[59]), "m"),            # SD Covered >7 m/s
    ]

    for key, value, unit in metrics:
        if value is not None and value != 0.0:
            m = TrainingMetric(
                training_attendance_id=attendance.id,
                metric_key=key,
                metric_value=value,
                unit=unit,
                validity="valid",
                tags="source:playermaker",
            )
            session.add(m)

    return True


# ─── TEAM IMPORT ───────────────────────────────────────────────────────────────

async def import_team(
    session: AsyncSession,
    team_name: str,
    team_config: dict,
    season: Season,
    org: Organization,
) -> dict:
    print(f"\n{'─' * 55}")
    print(f"Importo: {team_name}")

    team = await get_or_create_team(
        session, team_name, team_config["category"], season.id, org.id
    )

    _, rows = read_xlsx(team_config["file"])

    # ── 1. Extract unique players ────────────────────────────────────────────
    pm_players: dict[str, dict] = {}
    for row in rows:
        pid = row[174]
        if pid and str(pid) not in pm_players:
            pm_players[str(pid)] = {
                "player_id": pid,
                "name": row[17] or "Unknown",
                "dominant_leg": row[20],
                "height": row[21],
                "weight": row[22],
                "dob": row[23],
                "pos_category": row[25],
            }

    # Create / fetch players
    players_cache: dict[str, Player] = {}
    new_players = 0
    for pid_str, pdata in pm_players.items():
        before_flush = await session.execute(
            select(Player).where(Player.external_id == str(pdata["player_id"]))
        )
        existing = before_flush.scalar_one_or_none()
        player = await get_or_create_player(session, pdata, team.id, org.id)
        players_cache[pid_str] = player
        if not existing:
            new_players += 1

    print(f"  Giocatori: {len(players_cache)} totali, {new_players} nuovi")

    # ── 2. Group rows by session ─────────────────────────────────────────────
    sessions_meta: dict[str, dict] = {}
    sessions_rows: dict[str, list[list]] = {}

    for row in rows:
        sid = row[3]  # Session Id
        if not sid:
            continue
        sid_str = str(sid)
        if sid_str not in sessions_meta:
            sessions_meta[sid_str] = {
                "session_id": sid,
                "date": row[1],
                "session_type": row[4],
                "phase_type": row[6],
                "duration_min": row[9],
                "opponent": row[10],
            }
            sessions_rows[sid_str] = []
        sessions_rows[sid_str].append(row)

    # ── 3. Create sessions + attendance + metrics ────────────────────────────
    new_sessions = 0
    new_attendance = 0

    for sid_str, sdata in sessions_meta.items():
        before = await session.execute(
            select(TrainingSession).where(
                TrainingSession.team_id == team.id,
                TrainingSession.description == f"pm_id:{sdata['session_id']}",
            )
        )
        existing_session = before.scalar_one_or_none()
        ts = await get_or_create_training_session(session, sdata, team.id, org.id)
        if not existing_session:
            new_sessions += 1

        for row in sessions_rows[sid_str]:
            pid_str = str(row[174]) if row[174] else None
            if pid_str not in players_cache:
                continue
            created = await upsert_attendance_and_metrics(
                session, ts.id, players_cache[pid_str].id, org.id, row
            )
            if created:
                new_attendance += 1

    print(f"  Sessioni: {len(sessions_meta)} totali, {new_sessions} nuove")
    print(f"  Presenze+metriche: {new_attendance} nuove")

    return {
        "team": team_name,
        "players": len(players_cache),
        "new_players": new_players,
        "sessions": len(sessions_meta),
        "new_sessions": new_sessions,
        "new_attendance": new_attendance,
    }


# ─── MAIN ──────────────────────────────────────────────────────────────────────

async def main():
    print("=" * 55)
    print("IMPORT PLAYERMAKER → Football Club Platform")
    print("Club: Crema 1908  |  Stagione: 2025/2026")
    print("=" * 55)

    summary = []

    async with async_session_maker() as session:
        org = await get_organization(session)
        await set_rls_context(session, tenant_id=str(org.id))
        print(f"\nOrganizzazione: {org.name}  ({org.id})")

        print("\nStagione:")
        season = await get_or_create_season(session, org.id)

        for team_name, team_config in TEAM_MAP.items():
            result = await import_team(session, team_name, team_config, season, org)
            summary.append(result)

        await session.commit()

    print("\n" + "=" * 55)
    print("RIEPILOGO IMPORT")
    print("=" * 55)
    total_players = total_sessions = total_attendance = 0
    for r in summary:
        print(
            f"  {r['team']:<30} "
            f"P:{r['players']:>3} (+{r['new_players']:>2})  "
            f"S:{r['sessions']:>3} (+{r['new_sessions']:>2})  "
            f"A:+{r['new_attendance']:>4}"
        )
        total_players += r["new_players"]
        total_sessions += r["new_sessions"]
        total_attendance += r["new_attendance"]

    print(f"\n  TOTALI NUOVI: {total_players} giocatori | {total_sessions} sessioni | {total_attendance} presenze")
    print("\n[OK] Import completato!")


if __name__ == "__main__":
    asyncio.run(main())
