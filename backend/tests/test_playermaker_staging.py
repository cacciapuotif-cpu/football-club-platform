from __future__ import annotations

import json
import zipfile
from dataclasses import asdict
from pathlib import Path
from xml.sax.saxutils import escape

from app.importers.playermaker_staging import load_privacy_safe_export


HEADERS = [
    "Date",
    "Session Id",
    "Session Type",
    "Phase Id",
    "Phase Type",
    "Player Name",
    "Player Id",
    "Player Participation Time (min)",
    "Distance Covered (m)",
    "Work Rate (m/min)",
    "HID Covered (m) Zone 1 [> 5.5(m/s)]",
    "SD Covered (m) [> 7.0(m/s)]",
    "Sprint Count (#)",
    "Top Speed (m/s)",
    "Intense Speed Changes Acc/Decl actions (#) [> 3.0(m/s^2)]",
    "Horizontal Acc Zones (#) Zone 6 [> 3(m/s^2)]",
    "Horizontal Decl Zones (#) Zone 6 [> 3(m/s^2)]",
    "Total Touches (#)",
    "Date of Birth",
]


def _cell_ref(column: int, row: int) -> str:
    letters = ""
    number = column + 1
    while number:
        number, remainder = divmod(number - 1, 26)
        letters = chr(65 + remainder) + letters
    return f"{letters}{row}"


def _write_xlsx(path: Path, rows: list[list[object]]) -> None:
    xml_rows: list[str] = []
    for row_number, row in enumerate([["metadata"], HEADERS, *rows], 1):
        cells = []
        for column, value in enumerate(row):
            if value is None:
                continue
            cells.append(
                f'<c r="{_cell_ref(column, row_number)}" t="inlineStr"><is><t>'
                f"{escape(str(value))}</t></is></c>"
            )
        xml_rows.append(f'<row r="{row_number}">{"".join(cells)}</row>')
    sheet = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<sheetData>{"".join(xml_rows)}</sheetData></worksheet>'
    )
    workbook = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets><sheet name="Raw Data Dump" sheetId="1" r:id="rId1"/></sheets></workbook>'
    )
    relationships = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
        'Target="worksheets/sheet1.xml"/></Relationships>'
    )
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("xl/workbook.xml", workbook)
        archive.writestr("xl/_rels/workbook.xml.rels", relationships)
        archive.writestr("xl/worksheets/sheet1.xml", sheet)


def _source_row(name: str = "Mario Rossi", source_player_id: str = "real-player-1") -> list[object]:
    return [
        "2026-08-01",
        "source-session-99",
        "Training",
        "phase-1",
        "Full Training",
        name,
        source_player_id,
        90,
        7432.5,
        82.6,
        432.0,
        126.0,
        9,
        8.4,
        24,
        7,
        6,
        321,
        "2008-04-03",
    ]


def test_privacy_boundary_is_stable_and_drops_all_source_identity(tmp_path: Path) -> None:
    source = tmp_path / "source.xlsx"
    _write_xlsx(source, [_source_row()])

    loads, report = load_privacy_safe_export(source, hmac_secret="s" * 32)
    repeated, _ = load_privacy_safe_export(source, hmac_secret="s" * 32)
    rotated, _ = load_privacy_safe_export(source, hmac_secret="t" * 32)

    assert len(loads) == 1
    assert loads[0].athlete_id == repeated[0].athlete_id
    assert loads[0].athlete_id != rotated[0].athlete_id
    assert loads[0].total_distance_m == 7432.5
    assert loads[0].metrics_extra["pm_touches_total"] == 321
    assert report.catalog_metric_codes == 93
    assert report.export_metric_columns_matched >= 1

    serialized = json.dumps(
        {"loads": [asdict(load) for load in loads], "report": asdict(report)},
        default=str,
    )
    for forbidden in (
        "Mario Rossi",
        "real-player-1",
        "source-session-99",
        "2008-04-03",
        "phase-1",
    ):
        assert forbidden not in serialized
    assert "rpe" not in serialized.casefold()


def test_out_of_range_physical_row_is_rejected_without_identity_in_report(tmp_path: Path) -> None:
    source = tmp_path / "source.xlsx"
    row = _source_row(name="Sensitive Name", source_player_id="sensitive-id")
    row[8] = 999_999
    _write_xlsx(source, [row])

    loads, report = load_privacy_safe_export(source, hmac_secret="s" * 32)

    assert loads == []
    assert report.records_rejected == 1
    serialized = json.dumps(asdict(report))
    assert "Sensitive Name" not in serialized
    assert "sensitive-id" not in serialized
