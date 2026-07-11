from __future__ import annotations

from datetime import date
from pathlib import Path
from uuid import uuid4
import zipfile
from xml.sax.saxutils import escape

import pytest

from app.importers import playermaker
from app.models.player import Player
from app.models.source_identity import PlayerSourceKey
from app.models.training_load import TrainingLoad


HEADERS = [
    "Date",
    "Session Id",
    "Session Type",
    "Phase Id",
    "Phase Type",
    "Player Name",
    "Player Id",
    "Age Group",
    "Date of Birth",
    "Position",
    "Player Participation Time (min)",
    "Distance Covered (m)",
    "Work Rate (m/min)",
    "HID Covered (m) Zone 1 [> 5.2(m/s)]",
    "SD Covered (m) [> 6.3(m/s)]",
    "Sprint Count (#)",
    "Top Speed (m/s)",
    "Intense Speed Changes Acc/Decl actions (#) [> 2.6(m/s^2)]",
    "Horizontal Acc Zones (#) Zone 6 [> 3(m/s^2)]",
    "Horizontal Decl Zones (#) Zone 6 [< -3(m/s^2)]",
]


class _FakeScalarSequence:
    def __init__(self, rows):
        self._rows = rows

    def all(self):
        return list(self._rows)


class _FakeResult:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self):
        return _FakeScalarSequence(self._rows)


class _FakeAsyncSession:
    def __init__(self, players=None, loads=None, source_keys=None):
        self.players = players or []
        self.loads = loads or []
        self.source_keys = source_keys or []
        self.commit_calls = 0

    async def execute(self, stmt):
        statement = str(stmt)
        if "FROM players" in statement:
            return _FakeResult(self.players)
        if "FROM player_source_keys" in statement:
            return _FakeResult(self.source_keys)
        if "FROM training_load" in statement:
            return _FakeResult(self.loads)
        raise AssertionError(f"unexpected query: {statement}")

    def add(self, obj):
        if isinstance(obj, Player) and obj not in self.players:
            self.players.append(obj)
        if isinstance(obj, TrainingLoad) and obj not in self.loads:
            self.loads.append(obj)
        if isinstance(obj, PlayerSourceKey) and obj not in self.source_keys:
            self.source_keys.append(obj)

    async def commit(self):
        self.commit_calls += 1


def _cell_ref(col_idx: int, row_idx: int) -> str:
    letters = ""
    col = col_idx + 1
    while col:
        col, rem = divmod(col - 1, 26)
        letters = chr(65 + rem) + letters
    return f"{letters}{row_idx}"


def _write_xlsx(path: Path, rows: list[list]):
    all_rows = [["metadata"], HEADERS, *rows]
    row_xml = []
    for row_idx, row in enumerate(all_rows, 1):
        cells = []
        for col_idx, value in enumerate(row):
            if value is None:
                continue
            ref = _cell_ref(col_idx, row_idx)
            text = escape(str(value))
            cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{text}</t></is></c>')
        row_xml.append(f'<row r="{row_idx}">{"".join(cells)}</row>')
    sheet_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + \
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>' + \
        ''.join(row_xml) + '</sheetData></worksheet>'
    workbook_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + \
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">' + \
        f'<sheets><sheet name="{playermaker.RAW_SHEET_NAME}" sheetId="1" r:id="rId1"/></sheets></workbook>'
    rels_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + \
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + \
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>'
    root_rels = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + \
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + \
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>'
    content_types = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + \
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">' + \
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>' + \
        '<Default Extension="xml" ContentType="application/xml"/>' + \
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>' + \
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>'
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", rels_xml)
        zf.writestr("xl/worksheets/sheet1.xml", sheet_xml)


def _row(*, date_value, session_id, session_type, phase_id, phase_type, player="Mario Rossi", player_id="pm-1", age_group="U17", duration=90, distance=9000, hid=600):
    return [
        date_value,
        session_id,
        session_type,
        phase_id,
        phase_type,
        player,
        player_id,
        age_group,
        "2010-01-10",
        "Midfielders",
        duration,
        distance,
        distance / duration if duration else None,
        hid,
        120,
        12,
        8.1,
        30,
        9,
        7,
    ]


def test_parser_uses_full_phase_and_discards_overlapping_subphase(tmp_path):
    path = tmp_path / "pm.xlsx"
    _write_xlsx(
        path,
        [
            _row(date_value="2026-06-01", session_id="s1", session_type="Training", phase_id="p-full", phase_type="Full Training", distance=9000),
            _row(date_value="2026-06-01", session_id="s1", session_type="Training", phase_id="p-sub", phase_type="Opposed", distance=4000),
        ],
    )

    records, report = playermaker.parse_playermaker_file(path)

    assert len(records) == 1
    assert records[0].total_distance_m == 9000
    assert records[0].aggregated_from_phases is False
    assert report.subphase_rows_discarded == 1


def test_parser_aggregates_match_halves_when_full_match_missing(tmp_path):
    path = tmp_path / "pm_match.xlsx"
    _write_xlsx(
        path,
        [
            _row(date_value="2026-06-02", session_id="m1", session_type="Match", phase_id="h1", phase_type="1st", duration=45, distance=5000, hid=300),
            _row(date_value="2026-06-02", session_id="m1", session_type="Match", phase_id="h2", phase_type="2nd", duration=45, distance=4800, hid=280),
        ],
    )

    records, report = playermaker.parse_playermaker_file(path)

    assert len(records) == 1
    assert records[0].duration_min == 90
    assert records[0].total_distance_m == 9800
    assert records[0].hid_m == 580
    assert records[0].aggregated_from_phases is True
    assert report.rows_total_used == 2


@pytest.mark.asyncio
async def test_import_is_idempotent_on_second_run(tmp_path, monkeypatch):
    path = tmp_path / "pm_idempotent.xlsx"
    org_id = uuid4()
    _write_xlsx(path, [_row(date_value="2026-06-03", session_id="s2", session_type="Training", phase_id="full", phase_type="Full Training")])
    monkeypatch.setattr(playermaker, "_save_report", lambda report: tmp_path / "report.json")
    session = _FakeAsyncSession()

    first = await playermaker.import_playermaker_file(path=path, org_id=org_id, session=session, dry_run=False)
    second = await playermaker.import_playermaker_file(path=path, org_id=org_id, session=session, dry_run=False)

    assert first.players_created == 1
    assert first.training_load_created == 1
    assert len(session.source_keys) == 1
    assert session.source_keys[0].source == "playermaker"
    assert "mario rossi|yob:2010" == session.source_keys[0].source_key
    assert second.players_created == 0
    assert second.training_load_created == 0
    assert second.training_load_unchanged == 1


@pytest.mark.asyncio
async def test_ambiguous_player_name_is_discarded(tmp_path, monkeypatch):
    path = tmp_path / "pm_ambiguous.xlsx"
    org_id = uuid4()
    _write_xlsx(path, [_row(date_value="2026-06-04", session_id="s3", session_type="Training", phase_id="full", phase_type="Full Training")])
    monkeypatch.setattr(playermaker, "_save_report", lambda report: tmp_path / "report.json")
    players = [
        Player(id=uuid4(), first_name="Mario", last_name="Rossi", date_of_birth=date(2009, 1, 1), nationality="IT", role_primary="MF", organization_id=org_id),
        Player(id=uuid4(), first_name="Mario", last_name="Rossi", date_of_birth=date(2009, 1, 1), nationality="IT", role_primary="MF", organization_id=org_id),
    ]

    report = await playermaker.import_playermaker_file(path=path, org_id=org_id, session=_FakeAsyncSession(players=players), dry_run=True)

    assert report.training_load_created == 0
    assert report.rows_discarded[0]["reason"] == "ambiguous_player_name"


def test_pseudonymization_is_stable():
    org_id = uuid4()

    assert playermaker.pseudonym_for_name(" Mario   Rossi ", org_id) == playermaker.pseudonym_for_name("mario rossi", org_id)
    assert playermaker.pseudonym_for_name("Mario Rossi", org_id).startswith("Player-")


def test_playermaker_adapter_yields_canonical_records(tmp_path):
    path = tmp_path / "pm_adapter.xlsx"
    _write_xlsx(path, [_row(date_value="2026-06-05", session_id="s4", session_type="Training", phase_id="full", phase_type="Full Training")])

    records = list(playermaker.PlayermakerImporter().parse(path))

    assert len(records) == 1
    assert records[0].source == "playermaker"
    assert records[0].source_player_key == "mario rossi|yob:2010"
    assert records[0].external_session_id == "s4"
    assert records[0].total_distance_m == 9000
