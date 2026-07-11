"""Source-agnostic external load importer contract."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Iterator


@dataclass
class CanonicalSessionLoad:
    """Canonical player-session external load independent from vendor schemas."""

    source: str
    source_player_name: str
    source_player_key: str
    date: date
    duration_min: int
    session_type: str
    external_session_id: str
    source_player_yob: int | None = None
    source_player_external_ref: str | None = None
    phase_id: str | None = None
    age_group: str | None = None
    dob: date | None = None
    position: str | None = None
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
    metrics_extra: dict[str, Any] = field(default_factory=dict)

    @property
    def player_name(self) -> str:
        return self.source_player_name

    @property
    def session_id(self) -> str:
        return self.external_session_id

    @property
    def player_external_ref(self) -> str | None:
        return self.source_player_external_ref


def parse_date(value: Any) -> date | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    serial_date = excel_serial_to_date(text)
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


def excel_serial_to_date(value: str) -> date | None:
    parsed = parse_float(value)
    if parsed is None or parsed < 30000 or parsed > 70000:
        return None
    return date(1899, 12, 30) + timedelta(days=int(parsed))


class BaseLoadImporter(ABC):
    """Small importer interface for source adapters."""

    source: str
    PHYSICAL_RANGES: dict[str, tuple[float, float]] = {
        "duration_min": (1, 240),
        "total_distance_m": (0, 25000),
        "work_rate_m_min": (0, 250),
        "hid_m": (0, 15000),
        "sprint_distance_m": (0, 8000),
        "sprint_count": (0, 300),
        "top_speed_ms": (0, 12.5),
        "intense_accel_count": (0, 500),
        "high_accel_efforts": (0, 300),
        "high_decel_efforts": (0, 300),
    }

    @abstractmethod
    def parse(self, file_or_stream: str | Path | Any) -> Iterator[CanonicalSessionLoad]:
        """Yield canonical player-session loads from a source file or stream."""

    def validate(self, record: CanonicalSessionLoad) -> CanonicalSessionLoad:
        errors: list[str] = []
        for field_name, (minimum, maximum) in self.PHYSICAL_RANGES.items():
            value = getattr(record, field_name)
            if value is None:
                continue
            if value < minimum or value > maximum:
                errors.append(f"{field_name}={value} outside plausible range {minimum}-{maximum}")
        if record.session_type not in {"training", "match", "other"}:
            errors.append(f"session_type={record.session_type!r} is not canonical")
        if errors:
            raise ValueError("; ".join(errors))
        return record
