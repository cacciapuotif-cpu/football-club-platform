"""Permanent Playermaker Raw Data Dump importer.

This importer is intentionally product code, not a one-off migration script.
It imports player-session external load from the "Raw Data Dump" sheet while
preserving the absence of internal load: RPE and sRPE remain NULL when the
source file does not provide them.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session_maker, set_rls_context
from app.importers.base import BaseLoadImporter, CanonicalSessionLoad
from app.models.player import DominantArm, DominantFoot, Player, PlayerRole
from app.models.source_identity import PlayerSourceKey
from app.models.training_load import TrainingLoad

SOURCE = "playermaker"
RAW_SHEET_NAME = "Raw Data Dump"
FULL_PHASES = {"full training", "full match"}
MATCH_TIME_PHASES = {"1st", "2nd", "3rd", "3th", "4th"}
MINOR_AGE_GROUP_RE = re.compile(r"^U(1[2-9])\b", re.IGNORECASE)
PLACEHOLDER_DOB = date(1900, 1, 1)

REQUIRED_COLUMN_ALIASES: dict[str, tuple[str, ...]] = {
    "player_name": ("Player Name", "Player"),
    "session_id": ("Session Id", "Session ID"),
    "phase_id": ("Phase Id", "Phase ID"),
    "phase_type": ("Phase Type",),
    "session_type": ("Session Type",),
    "date": ("Date", "Session Date"),
    "duration_min": ("Player Participation Time (min)", "Participation Time (min)", "Phase Duration (min)"),
    "age_group": ("Age Group",),
    "dob": ("Date of Birth", "DOB"),
    "position": ("Position", "Position Category"),
    "player_id": ("Player Id", "Player ID"),
    "total_distance_m": ("Distance Covered (m)", "Total Distance (m)"),
    "work_rate_m_min": ("Work Rate (m/min)",),
    "hid_m": ("HID Covered (m) Zone 1 [> 5.2(m/s)]", "HID Covered (m) Zone 1 [> 5.5(m/s)]"),
    "sprint_distance_m": ("SD Covered (m) [> 6.3(m/s)]", "SD Covered (m) [> 7.0(m/s)]"),
    "sprint_count": ("Sprint Count (#)",),
    "top_speed_ms": ("Top Speed (m/s)",),
    "intense_accel_count": (
        "Intense Speed Changes Acc/Decl actions (#) [> 2.6(m/s^2)]",
        "Intense Speed Changes Acc/Decl actions (#) [> 3.0(m/s^2)]",
    ),
    "high_accel_efforts": ("Horizontal Acc Zones (#) Zone 6 [> 3(m/s^2)]",),
    "high_decel_efforts": (
        "Horizontal Decl Zones (#) Zone 6 [< -3(m/s^2)]",
        "Horizontal Decl Zones (#) Zone 6 [> 3(m/s^2)]",
    ),
}


def _norm_header(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip()).lower()


def normalize_player_name(name: str) -> str:
    return re.sub(r"\s+", " ", name.strip()).casefold()


def pseudonym_for_name(name: str, org_id: UUID) -> str:
    digest = hashlib.sha256(f"{org_id}:{normalize_player_name(name)}".encode("utf-8")).hexdigest()[:10]
    return f"Player-{digest}"


def make_source_player_key(name: str, dob: date | None) -> str:
    yob = dob.year if dob else "unknown"
    return f"{normalize_player_name(name)}|yob:{yob}"


def is_minor_age_group(age_group: str | None) -> bool:
    if not age_group:
        return False
    return bool(MINOR_AGE_GROUP_RE.match(age_group.strip()))


def map_role(position: str | None) -> PlayerRole:
    value = (position or "").casefold()
    if "goal" in value or value == "gk":
        return PlayerRole.GK
    if "def" in value or value in {"cb", "lb", "rb"}:
        return PlayerRole.DF
    if "for" in value or "striker" in value or "wing" in value or value in {"fw", "st"}:
        return PlayerRole.FW
    return PlayerRole.MF


def split_player_name(name: str) -> tuple[str, str]:
    parts = re.sub(r"\s+", " ", name.strip()).split(" ", 1)
    if len(parts) == 1:
        return parts[0], ""
    return parts[0], parts[1]


def parse_date(value: Any) -> date | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    serial_date = _excel_serial_to_date(text)
    if serial_date is not None:
        return serial_date
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d/%m/%y", "%m/%d/%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def parse_float(value: Any) -> float | None:
    if value in (None, "", "N/A", "-"):
        return None
    try:
        return float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return None


def parse_int(value: Any) -> int | None:
    parsed = parse_float(value)
    if parsed is None:
        return None
    return int(round(parsed))


@dataclass
class PlayermakerLoadRecord:
    player_name: str
    session_id: str
    phase_id: str | None
    session_type: str
    date: date
    duration_min: int
    age_group: str | None = None
    dob: date | None = None
    position: str | None = None
    player_external_ref: str | None = None
    total_distance_m: float | None = None
    work_rate_m_min: float | None = None
    hid_m: float | None = None
    sprint_distance_m: float | None = None
    sprint_count: int | None = None
    top_speed_ms: float | None = None
    intense_accel_count: int | None = None
    high_accel_efforts: int | None = None
    high_decel_efforts: int | None = None
    aggregated_from_phases: bool = False
    source_rows: int = 1


@dataclass
class ParseReport:
    rows_read: int = 0
    rows_total_used: int = 0
    load_records_selected: int = 0
    subphase_rows_discarded: int = 0
    rows_discarded: list[dict[str, Any]] = field(default_factory=list)
    date_min: str | None = None
    date_max: str | None = None
    age_group_breakdown: dict[str, int] = field(default_factory=dict)


@dataclass
class ImportReport:
    file: str
    org_id: str
    dry_run: bool
    pseudonymize: bool
    parser: dict[str, Any]
    players_created: int = 0
    players_matched: int = 0
    minors_imported: int = 0
    training_load_created: int = 0
    training_load_updated: int = 0
    training_load_unchanged: int = 0
    rows_discarded: list[dict[str, Any]] = field(default_factory=list)
    report_path: str | None = None


def _column_index(headers: list[Any]) -> dict[str, int]:
    normalized = {_norm_header(header): idx for idx, header in enumerate(headers)}
    index: dict[str, int] = {}
    for field_name, aliases in REQUIRED_COLUMN_ALIASES.items():
        for alias in aliases:
            found = normalized.get(_norm_header(alias))
            if found is not None:
                index[field_name] = found
                break
    return index


def _cell(row: tuple[Any, ...], columns: dict[str, int], field_name: str) -> Any:
    idx = columns.get(field_name)
    if idx is None or idx >= len(row):
        return None
    return row[idx]


def _find_header_row(worksheet) -> tuple[int, list[Any]]:
    for row_number, row in enumerate(worksheet.iter_rows(values_only=True), 1):
        normalized = {_norm_header(value) for value in row if value not in (None, "")}
        if "session id" in normalized and "player name" in normalized:
            return row_number, list(row)
        if row_number > 30:
            break
    raise ValueError("Cannot find Raw Data Dump header row with Session Id and Player Name")


def _raw_to_record(row: tuple[Any, ...], columns: dict[str, int], *, aggregated: bool = False, source_rows: int = 1) -> PlayermakerLoadRecord | None:
    player_name = str(_cell(row, columns, "player_name") or "").strip()
    session_id = str(_cell(row, columns, "session_id") or "").strip()
    session_date = parse_date(_cell(row, columns, "date"))
    duration = parse_int(_cell(row, columns, "duration_min"))
    if not player_name or not session_id or session_date is None or duration is None or duration <= 0:
        return None
    session_type = str(_cell(row, columns, "session_type") or "Training").strip().lower()
    return PlayermakerLoadRecord(
        player_name=player_name,
        session_id=session_id,
        phase_id=str(_cell(row, columns, "phase_id") or "").strip() or None,
        session_type="match" if "match" in session_type else "training",
        date=session_date,
        duration_min=duration,
        age_group=str(_cell(row, columns, "age_group") or "").strip() or None,
        dob=parse_date(_cell(row, columns, "dob")),
        position=str(_cell(row, columns, "position") or "").strip() or None,
        player_external_ref=str(_cell(row, columns, "player_id") or "").strip() or None,
        total_distance_m=parse_float(_cell(row, columns, "total_distance_m")),
        work_rate_m_min=parse_float(_cell(row, columns, "work_rate_m_min")),
        hid_m=parse_float(_cell(row, columns, "hid_m")),
        sprint_distance_m=parse_float(_cell(row, columns, "sprint_distance_m")),
        sprint_count=parse_int(_cell(row, columns, "sprint_count")),
        top_speed_ms=parse_float(_cell(row, columns, "top_speed_ms")),
        intense_accel_count=parse_int(_cell(row, columns, "intense_accel_count")),
        high_accel_efforts=parse_int(_cell(row, columns, "high_accel_efforts")),
        high_decel_efforts=parse_int(_cell(row, columns, "high_decel_efforts")),
        aggregated_from_phases=aggregated,
        source_rows=source_rows,
    )


def _sum(values: list[float | int | None]) -> float | None:
    usable = [float(value) for value in values if value is not None]
    return sum(usable) if usable else None


def _sum_int(values: list[int | None]) -> int | None:
    usable = [int(value) for value in values if value is not None]
    return sum(usable) if usable else None


def _aggregate_match_phases(records: list[PlayermakerLoadRecord]) -> PlayermakerLoadRecord:
    first = records[0]
    duration = sum(record.duration_min for record in records)
    total_distance = _sum([record.total_distance_m for record in records])
    work_rate = total_distance / duration if total_distance is not None and duration > 0 else None
    return PlayermakerLoadRecord(
        player_name=first.player_name,
        session_id=first.session_id,
        phase_id=None,
        session_type="match",
        date=first.date,
        duration_min=duration,
        age_group=first.age_group,
        dob=first.dob,
        position=first.position,
        player_external_ref=first.player_external_ref,
        total_distance_m=total_distance,
        work_rate_m_min=work_rate,
        hid_m=_sum([record.hid_m for record in records]),
        sprint_distance_m=_sum([record.sprint_distance_m for record in records]),
        sprint_count=_sum_int([record.sprint_count for record in records]),
        top_speed_ms=max([record.top_speed_ms for record in records if record.top_speed_ms is not None], default=None),
        intense_accel_count=_sum_int([record.intense_accel_count for record in records]),
        high_accel_efforts=_sum_int([record.high_accel_efforts for record in records]),
        high_decel_efforts=_sum_int([record.high_decel_efforts for record in records]),
        aggregated_from_phases=True,
        source_rows=len(records),
    )



_XLSX_NS = {"main": "http://schemas.openxmlformats.org/spreadsheetml/2006/main", "rel": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
_REL_NS = {"rel": "http://schemas.openxmlformats.org/package/2006/relationships"}


def _excel_serial_to_date(value: str) -> date | None:
    parsed = parse_float(value)
    if parsed is None or parsed < 30000 or parsed > 70000:
        return None
    from datetime import timedelta

    return date(1899, 12, 30) + timedelta(days=int(parsed))


def _column_number(cell_ref: str) -> int:
    letters = "".join(ch for ch in cell_ref if ch.isalpha()).upper()
    total = 0
    for ch in letters:
        total = total * 26 + (ord(ch) - ord("A") + 1)
    return max(total - 1, 0)


def _read_shared_strings(zf: zipfile.ZipFile) -> list[str]:
    try:
        root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
    except KeyError:
        return []
    strings: list[str] = []
    for si in root.findall("main:si", _XLSX_NS):
        strings.append("".join(node.text or "" for node in si.findall(".//main:t", _XLSX_NS)))
    return strings


def _target_for_sheet(zf: zipfile.ZipFile, sheet_name: str) -> str:
    workbook = ET.fromstring(zf.read("xl/workbook.xml"))
    wanted_rid: str | None = None
    first_rid: str | None = None
    for sheet in workbook.findall(".//main:sheet", _XLSX_NS):
        rid = sheet.attrib.get(f"{{{_XLSX_NS['rel']}}}id")
        if first_rid is None:
            first_rid = rid
        if sheet.attrib.get("name") == sheet_name:
            wanted_rid = rid
            break
    rid = wanted_rid or first_rid
    if rid is None:
        raise ValueError("Workbook has no sheets")
    rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
    for rel in rels.findall("rel:Relationship", _REL_NS):
        if rel.attrib.get("Id") == rid:
            target = rel.attrib["Target"].lstrip("/")
            return target if target.startswith("xl/") else f"xl/{target}"
    raise ValueError(f"Cannot resolve sheet relationship {rid}")


def _iter_xlsx_rows_stdlib(path: Path):
    with zipfile.ZipFile(path) as zf:
        shared_strings = _read_shared_strings(zf)
        sheet_path = _target_for_sheet(zf, RAW_SHEET_NAME)
        root = ET.fromstring(zf.read(sheet_path))
        for row in root.findall(".//main:sheetData/main:row", _XLSX_NS):
            values: list[Any] = []
            for cell in row.findall("main:c", _XLSX_NS):
                idx = _column_number(cell.attrib.get("r", "A1"))
                while len(values) <= idx:
                    values.append(None)
                cell_type = cell.attrib.get("t")
                if cell_type == "inlineStr":
                    values[idx] = "".join(node.text or "" for node in cell.findall(".//main:t", _XLSX_NS))
                    continue
                value_node = cell.find("main:v", _XLSX_NS)
                raw_value = value_node.text if value_node is not None else None
                if cell_type == "s" and raw_value is not None:
                    values[idx] = shared_strings[int(raw_value)]
                else:
                    values[idx] = raw_value
            yield values


def _iter_xlsx_rows(path: Path):
    try:
        from openpyxl import load_workbook  # type: ignore
    except ModuleNotFoundError:
        yield from _iter_xlsx_rows_stdlib(path)
        return

    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        worksheet = workbook[RAW_SHEET_NAME] if RAW_SHEET_NAME in workbook.sheetnames else workbook.active
        for row in worksheet.iter_rows(values_only=True):
            yield list(row)
    finally:
        workbook.close()

def parse_playermaker_file(path: Path) -> tuple[list[PlayermakerLoadRecord], ParseReport]:
    rows_iter = enumerate(_iter_xlsx_rows(path), 1)
    header_row: int | None = None
    headers: list[Any] | None = None
    for row_number, row in rows_iter:
        normalized = {_norm_header(value) for value in row if value not in (None, "")}
        if "session id" in normalized and "player name" in normalized:
            header_row = row_number
            headers = list(row)
            break
        if row_number > 30:
            break
    if header_row is None or headers is None:
        raise ValueError("Cannot find Raw Data Dump header row with Session Id and Player Name")

    columns = _column_index(headers)
    missing_required = [name for name in ("player_name", "session_id", "phase_type", "session_type", "date", "duration_min") if name not in columns]
    if missing_required:
        raise ValueError(f"Missing required Playermaker columns: {', '.join(missing_required)}")

    report = ParseReport()
    full_records: dict[tuple[str, str], PlayermakerLoadRecord] = {}
    match_phase_records: dict[tuple[str, str], list[PlayermakerLoadRecord]] = {}

    for row_number, row in rows_iter:
        if not any(value not in (None, "") for value in row):
            continue
        report.rows_read += 1
        phase_type = str(_cell(tuple(row), columns, "phase_type") or "").strip()
        phase_norm = phase_type.casefold()
        record = _raw_to_record(tuple(row), columns)
        if record is None:
            report.rows_discarded.append({"row": row_number, "reason": "missing_required_fields"})
            continue
        key = (normalize_player_name(record.player_name), record.session_id)
        if phase_norm in FULL_PHASES:
            full_records.setdefault(key, record)
            report.rows_total_used += 1
        elif record.session_type == "match" and phase_norm in MATCH_TIME_PHASES:
            match_phase_records.setdefault(key, []).append(record)
        else:
            report.subphase_rows_discarded += 1

    selected = list(full_records.values())
    for key, phase_records in match_phase_records.items():
        if key in full_records:
            report.subphase_rows_discarded += len(phase_records)
            continue
        selected.append(_aggregate_match_phases(phase_records))
        report.rows_total_used += len(phase_records)

    report.load_records_selected = len(selected)
    dates = [record.date for record in selected]
    if dates:
        report.date_min = min(dates).isoformat()
        report.date_max = max(dates).isoformat()
    for record in selected:
        age_group = record.age_group or "unknown"
        report.age_group_breakdown[age_group] = report.age_group_breakdown.get(age_group, 0) + 1
    return selected, report

class PlayermakerImporter(BaseLoadImporter):
    source = SOURCE

    def parse(self, file_or_stream: str | Path | Any):
        if not isinstance(file_or_stream, (str, Path)):
            raise TypeError("PlayermakerImporter expects a filesystem path")
        records, _report = parse_playermaker_file(Path(file_or_stream))
        for record in records:
            yield self.validate(_to_canonical(record))


def _to_canonical(record: PlayermakerLoadRecord) -> CanonicalSessionLoad:
    return CanonicalSessionLoad(
        source=SOURCE,
        source_player_name=record.player_name,
        source_player_key=make_source_player_key(record.player_name, record.dob),
        source_player_yob=record.dob.year if record.dob else None,
        source_player_external_ref=record.player_external_ref,
        phase_id=record.phase_id,
        date=record.date,
        duration_min=record.duration_min,
        session_type=record.session_type if record.session_type in {"training", "match"} else "other",
        external_session_id=record.session_id,
        age_group=record.age_group,
        dob=record.dob,
        position=record.position,
        total_distance_m=record.total_distance_m,
        work_rate_m_min=record.work_rate_m_min,
        hid_m=record.hid_m,
        sprint_distance_m=record.sprint_distance_m,
        sprint_count=record.sprint_count,
        top_speed_ms=record.top_speed_ms,
        intense_accel_count=record.intense_accel_count,
        high_accel_efforts=record.high_accel_efforts,
        high_decel_efforts=record.high_decel_efforts,
        aggregated_from_phases=record.aggregated_from_phases,
        source_rows=record.source_rows,
    )


def _load_fields(record: PlayermakerLoadRecord) -> dict[str, Any]:
    return {
        "duration_min": record.duration_min,
        "rpe": None,
        "srpe_load": None,
        "session_type": record.session_type,
        "total_distance_m": record.total_distance_m,
        "work_rate_m_min": record.work_rate_m_min,
        "hid_m": record.hid_m,
        "sprint_distance_m": record.sprint_distance_m,
        "sprint_count": record.sprint_count,
        "top_speed_ms": record.top_speed_ms,
        "intense_accel_count": record.intense_accel_count,
        "high_accel_efforts": record.high_accel_efforts,
        "high_decel_efforts": record.high_decel_efforts,
        "session_source": SOURCE,
        "external_session_id": record.session_id,
        "aggregated_from_phases": record.aggregated_from_phases,
        "metrics_extra": None,
    }


def _load_changed(existing: TrainingLoad, fields: dict[str, Any]) -> bool:
    for key, value in fields.items():
        if getattr(existing, key) != value:
            return True
    return False


async def _fetch_players(session: AsyncSession, org_id: UUID) -> list[Player]:
    result = await session.execute(select(Player).where(Player.organization_id == org_id))
    return list(result.scalars().all())


async def _fetch_player_source_keys(session: AsyncSession, org_id: UUID, source_keys: set[str]) -> list[PlayerSourceKey]:
    if not source_keys:
        return []
    result = await session.execute(
        select(PlayerSourceKey).where(
            PlayerSourceKey.org_id == org_id,
            PlayerSourceKey.source == SOURCE,
            PlayerSourceKey.source_key.in_(source_keys),
        )
    )
    return list(result.scalars().all())


async def _fetch_existing_loads(session: AsyncSession, org_id: UUID, external_session_ids: set[str]) -> list[TrainingLoad]:
    if not external_session_ids:
        return []
    result = await session.execute(
        select(TrainingLoad).where(
            TrainingLoad.org_id == org_id,
            TrainingLoad.external_session_id.in_(external_session_ids),
        )
    )
    return list(result.scalars().all())


async def import_playermaker_file(
    *,
    path: Path,
    org_id: UUID,
    pseudonymize: bool = False,
    dry_run: bool = False,
    session: AsyncSession,
) -> ImportReport:
    records, parse_report = parse_playermaker_file(path)
    report = ImportReport(
        file=str(path),
        org_id=str(org_id),
        dry_run=dry_run,
        pseudonymize=pseudonymize,
        parser=asdict(parse_report),
        rows_discarded=list(parse_report.rows_discarded),
    )

    players = await _fetch_players(session, org_id)
    players_by_id = {player.id: player for player in players}
    player_index: dict[str, list[Player]] = {}
    for player in players:
        player_index.setdefault(normalize_player_name(f"{player.first_name} {player.last_name}"), []).append(player)

    source_keys = {make_source_player_key(record.player_name, record.dob) for record in records}
    source_key_rows = await _fetch_player_source_keys(session, org_id, source_keys)
    source_key_index = {row.source_key: row for row in source_key_rows}

    existing_loads = await _fetch_existing_loads(session, org_id, {record.session_id for record in records})
    load_index = {
        (load.player_id, load.date, load.external_session_id): load
        for load in existing_loads
        if load.external_session_id is not None
    }

    planned_new_players: dict[str, Player] = {}
    planned_source_keys: set[str] = set()
    planned_load_keys: set[tuple[UUID, date, str]] = set()

    for idx, record in enumerate(records, 1):
        import_name = pseudonym_for_name(record.player_name, org_id) if pseudonymize else record.player_name
        normalized_name = normalize_player_name(import_name)
        source_key = make_source_player_key(record.player_name, record.dob)
        source_key_row = source_key_index.get(source_key)
        player = players_by_id.get(source_key_row.player_id) if source_key_row else None
        if player is not None:
            report.players_matched += 1
            if record.player_external_ref and not player.external_ref:
                player.external_ref = record.player_external_ref
                if not dry_run:
                    session.add(player)
        else:
            matches = player_index.get(normalized_name, [])
            if len(matches) > 1:
                report.rows_discarded.append({"record": idx, "player": import_name, "session_id": record.session_id, "reason": "ambiguous_player_name"})
                continue
            if matches:
                player = matches[0]
                report.players_matched += 1
                if record.player_external_ref and not player.external_ref:
                    player.external_ref = record.player_external_ref
                    if not dry_run:
                        session.add(player)
            elif normalized_name in planned_new_players:
                player = planned_new_players[normalized_name]
                report.players_matched += 1
            else:
                first_name, last_name = split_player_name(import_name)
                player = Player(
                    id=uuid4(),
                    first_name=first_name,
                    last_name=last_name,
                    date_of_birth=record.dob or PLACEHOLDER_DOB,
                    nationality="IT",
                    role_primary=map_role(record.position),
                    dominant_foot=DominantFoot.RIGHT,
                    dominant_arm=DominantArm.RIGHT,
                    is_minor=is_minor_age_group(record.age_group),
                    age_group=record.age_group,
                    external_ref=record.player_external_ref,
                    organization_id=org_id,
                )
                planned_new_players[normalized_name] = player
                player_index.setdefault(normalized_name, []).append(player)
                players_by_id[player.id] = player
                report.players_created += 1
                if not dry_run:
                    session.add(player)

        if source_key not in source_key_index and source_key not in planned_source_keys:
            planned_source_keys.add(source_key)
            source_key_index[source_key] = PlayerSourceKey(org_id=org_id, player_id=player.id, source=SOURCE, source_key=source_key)
            if not dry_run:
                session.add(source_key_index[source_key])

        if is_minor_age_group(record.age_group):
            report.minors_imported += 1

        fields = _load_fields(record)
        key = (player.id, record.date, record.session_id)
        existing = load_index.get(key)
        if existing is None and key not in planned_load_keys:
            report.training_load_created += 1
            planned_load_keys.add(key)
            if not dry_run:
                load = TrainingLoad(
                    id=uuid4(),
                    org_id=org_id,
                    player_id=player.id,
                    session_id=None,
                    date=record.date,
                    **fields,
                )
                session.add(load)
                load_index[key] = load
        elif existing is not None and _load_changed(existing, fields):
            report.training_load_updated += 1
            if not dry_run:
                for field_name, value in fields.items():
                    setattr(existing, field_name, value)
                session.add(existing)
        else:
            report.training_load_unchanged += 1

    if not dry_run:
        await session.commit()
    report.report_path = str(_save_report(report))
    return report


def _project_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _save_report(report: ImportReport) -> Path:
    reports_dir = _project_root() / "data" / "imports" / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    suffix = "dry_run" if report.dry_run else "import"
    path = reports_dir / f"playermaker_{suffix}_{timestamp}.json"
    path.write_text(json.dumps(asdict(report), indent=2, sort_keys=True, default=str))
    return path


async def _run_cli(args: argparse.Namespace) -> ImportReport:
    async with async_session_maker() as session:
        await set_rls_context(session, tenant_id=str(args.org))
        return await import_playermaker_file(
            path=Path(args.file),
            org_id=UUID(str(args.org)),
            pseudonymize=args.pseudonymize,
            dry_run=args.dry_run,
            session=session,
        )


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Import Playermaker Raw Data Dump into training_load")
    parser.add_argument("--file", required=True, help="Path to the Playermaker XLSX export")
    parser.add_argument("--org", required=True, help="Destination organization UUID")
    parser.add_argument("--pseudonymize", action="store_true", help="Replace player names with stable Player-<hash> aliases")
    parser.add_argument("--dry-run", action="store_true", help="Build and save the report without writing to the database")
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    report = asyncio.run(_run_cli(args))
    print(json.dumps(asdict(report), indent=2, sort_keys=True, default=str))


if __name__ == "__main__":
    main()
