"""Generic CSV external load importer driven by a YAML column mapping."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Iterator

import yaml

from app.importers.base import BaseLoadImporter, CanonicalSessionLoad, parse_date, parse_float, parse_int

CANONICAL_NUMERIC_FIELDS = {
    "duration_min": parse_int,
    "source_player_yob": parse_int,
    "total_distance_m": parse_float,
    "work_rate_m_min": parse_float,
    "hid_m": parse_float,
    "sprint_distance_m": parse_float,
    "sprint_count": parse_int,
    "top_speed_ms": parse_float,
    "intense_accel_count": parse_int,
    "high_accel_efforts": parse_int,
    "high_decel_efforts": parse_int,
}

CANONICAL_FIELDS = {
    "source_player_name",
    "source_player_key",
    "source_player_yob",
    "source_player_external_ref",
    "date",
    "duration_min",
    "session_type",
    "external_session_id",
    "age_group",
    "position",
    "total_distance_m",
    "work_rate_m_min",
    "hid_m",
    "sprint_distance_m",
    "sprint_count",
    "top_speed_ms",
    "intense_accel_count",
    "high_accel_efforts",
    "high_decel_efforts",
}


def load_mapping(path: str | Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as handle:
        config = yaml.safe_load(handle) or {}
    if not isinstance(config, dict):
        raise ValueError("CSV mapping config must be a YAML object")
    return config


class GenericCsvLoadImporter(BaseLoadImporter):
    """Import canonical external load from arbitrary club CSV exports."""

    def __init__(self, mapping: dict[str, Any] | str | Path):
        self.config = load_mapping(mapping) if isinstance(mapping, (str, Path)) else mapping
        self.source = str(self.config.get("source") or "generic_csv")
        self.columns: dict[str, str] = dict(self.config.get("columns") or {})
        self.defaults: dict[str, Any] = dict(self.config.get("defaults") or {})
        self.extra_columns: dict[str, str] = dict(self.config.get("metrics_extra") or {})
        self._check_required_mapping()

    def _check_required_mapping(self) -> None:
        missing = [field for field in ("source_player_name", "date", "duration_min") if field not in self.columns]
        if missing:
            raise ValueError(f"Missing required CSV mappings: {', '.join(missing)}")

    def parse(self, file_or_stream: str | Path | Any) -> Iterator[CanonicalSessionLoad]:
        should_close = False
        if isinstance(file_or_stream, (str, Path)):
            handle = Path(file_or_stream).open("r", encoding="utf-8-sig", newline="")
            should_close = True
        else:
            handle = file_or_stream
        try:
            reader = csv.DictReader(handle)
            for row_number, row in enumerate(reader, 2):
                yield self.validate(self._row_to_record(row, row_number))
        finally:
            if should_close:
                handle.close()

    def _value(self, row: dict[str, Any], field: str) -> Any:
        column = self.columns.get(field)
        if column is None:
            return self.defaults.get(field)
        value = row.get(column)
        if value in (None, ""):
            return self.defaults.get(field)
        return value

    def _row_to_record(self, row: dict[str, Any], row_number: int) -> CanonicalSessionLoad:
        parsed: dict[str, Any] = {}
        for field in CANONICAL_FIELDS:
            value = self._value(row, field)
            if field == "date":
                parsed[field] = parse_date(value)
            elif field in CANONICAL_NUMERIC_FIELDS:
                parsed[field] = CANONICAL_NUMERIC_FIELDS[field](value)
            elif value is not None:
                parsed[field] = str(value).strip()
            else:
                parsed[field] = None

        if parsed["date"] is None:
            raise ValueError(f"row {row_number}: invalid or missing date")
        if parsed["duration_min"] is None:
            raise ValueError(f"row {row_number}: invalid or missing duration_min")

        name = parsed["source_player_name"] or ""
        yob = parsed["source_player_yob"]
        source_key = parsed["source_player_key"] or f"{name.strip().casefold()}|yob:{yob or 'unknown'}"
        external_session_id = parsed["external_session_id"] or f"{source_key}|{parsed['date'].isoformat()}|{parsed['session_type'] or 'training'}"
        session_type = (parsed["session_type"] or "training").casefold()
        if session_type not in {"training", "match"}:
            session_type = "other"

        extras = {name: row.get(column) for name, column in self.extra_columns.items() if row.get(column) not in (None, "")}

        return CanonicalSessionLoad(
            source=self.source,
            source_player_name=name,
            source_player_key=source_key,
            source_player_yob=yob,
            source_player_external_ref=parsed["source_player_external_ref"],
            date=parsed["date"],
            duration_min=parsed["duration_min"],
            session_type=session_type,
            external_session_id=external_session_id,
            age_group=parsed["age_group"],
            position=parsed["position"],
            total_distance_m=parsed["total_distance_m"],
            work_rate_m_min=parsed["work_rate_m_min"],
            hid_m=parsed["hid_m"],
            sprint_distance_m=parsed["sprint_distance_m"],
            sprint_count=parsed["sprint_count"],
            top_speed_ms=parsed["top_speed_ms"],
            intense_accel_count=parsed["intense_accel_count"],
            high_accel_efforts=parsed["high_accel_efforts"],
            high_decel_efforts=parsed["high_decel_efforts"],
            metrics_extra=extras,
        )
