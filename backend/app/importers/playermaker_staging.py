"""Privacy boundary for throwaway Playermaker staging imports.

The source workbook is allowed to contain identity columns, but values from
those columns may only be used as transient HMAC input.  The objects returned
by this module contain metric data and synthetic identifiers only; they are the
only objects the staging loader is allowed to persist or report.
"""

from __future__ import annotations

import hashlib
import hmac
import math
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any
from uuid import UUID

from app.importers.base import BaseLoadImporter, CanonicalSessionLoad, parse_float
from app.importers.playermaker import (
    FULL_PHASES,
    _iter_xlsx_rows,
    _norm_header,
    normalize_player_name,
    parse_playermaker_file,
)
from app.services.playermaker_parser import COLUMN_TO_METRIC

SOURCE_DEVICE = "playermaker-staging"


@dataclass(frozen=True, slots=True)
class PseudonymousSessionLoad:
    athlete_id: UUID
    player_id: UUID
    synthetic_label: str
    platform_session_id: UUID
    wearable_session_id: UUID
    external_session_id: str
    session_date: date
    session_type: str
    duration_min: int
    total_distance_m: float | None
    work_rate_m_min: float | None
    hid_m: float | None
    sprint_distance_m: float | None
    sprint_count: int | None
    top_speed_ms: float | None
    intense_accel_count: int | None
    high_accel_efforts: int | None
    high_decel_efforts: int | None
    aggregated_from_phases: bool
    metrics_extra: dict[str, float]


@dataclass(frozen=True, slots=True)
class PrivacySafeImportReport:
    input_sha256: str
    rows_read: int
    records_selected: int
    records_rejected: int
    pseudonymous_athletes: int
    date_min: str | None
    date_max: str | None
    catalog_metric_codes: int
    export_metric_columns_matched: int
    metric_values_retained: int


def _digest(secret: bytes, domain: str, value: str) -> bytes:
    return hmac.new(secret, f"{domain}:{value}".encode(), hashlib.sha256).digest()


def _uuid_from_digest(digest: bytes) -> UUID:
    raw = bytearray(digest[:16])
    raw[6] = (raw[6] & 0x0F) | 0x40
    raw[8] = (raw[8] & 0x3F) | 0x80
    return UUID(bytes=bytes(raw))


def _synthetic_ids(
    secret: bytes,
    *,
    source_identity: str,
    source_session_id: str,
) -> tuple[UUID, UUID, str, UUID, UUID, str]:
    athlete_digest = _digest(secret, "athlete", source_identity)
    session_digest = _digest(secret, "session", source_session_id)
    athlete_id = _uuid_from_digest(athlete_digest)
    player_id = _uuid_from_digest(_digest(secret, "player", source_identity))
    platform_session_id = _uuid_from_digest(session_digest)
    wearable_session_id = _uuid_from_digest(
        _digest(secret, "wearable", f"{athlete_id}:{source_session_id}")
    )
    return (
        athlete_id,
        player_id,
        f"STG-{athlete_digest.hex()[:10]}",
        platform_session_id,
        wearable_session_id,
        f"pm-stg-{session_digest.hex()[:24]}",
    )


def _metric_extras(
    path: Path,
    selected_keys: set[tuple[str, str]],
) -> tuple[dict[tuple[str, str], dict[str, float]], int, int]:
    rows = iter(_iter_xlsx_rows(path))
    headers: list[Any] | None = None
    for row_number, row in enumerate(rows, 1):
        normalized = {_norm_header(value) for value in row if value not in (None, "")}
        if "session id" in normalized and "player name" in normalized:
            headers = list(row)
            break
        if row_number > 30:
            break
    if headers is None:
        raise ValueError("Playermaker header row not found")

    header_index = {_norm_header(value): idx for idx, value in enumerate(headers)}
    player_idx = header_index[_norm_header("Player Name")]
    session_idx = header_index[_norm_header("Session Id")]
    phase_idx = header_index[_norm_header("Phase Type")]
    mapped_columns = [
        (idx, metric_code)
        for source_column, metric_code in COLUMN_TO_METRIC.items()
        if metric_code is not None
        and (idx := header_index.get(_norm_header(source_column))) is not None
    ]

    extras: dict[tuple[str, str], dict[str, float]] = {}
    retained = 0
    for row in rows:
        def cell(index: int) -> Any:
            return row[index] if index < len(row) else None

        if str(cell(phase_idx) or "").strip().casefold() not in FULL_PHASES:
            continue
        key = (
            normalize_player_name(str(cell(player_idx) or "")),
            str(cell(session_idx) or "").strip(),
        )
        if key not in selected_keys or key in extras:
            continue
        values: dict[str, float] = {}
        for index, metric_code in mapped_columns:
            value = parse_float(cell(index))
            if value is not None and math.isfinite(value):
                values[metric_code] = value
        retained += len(values)
        extras[key] = values
    return extras, len(mapped_columns), retained


def _canonical_record(record: Any) -> CanonicalSessionLoad:
    """Build a temporary canonical value solely for range validation."""

    return CanonicalSessionLoad(
        source=SOURCE_DEVICE,
        source_player_name="discarded",
        source_player_key="discarded",
        date=record.date,
        duration_min=record.duration_min,
        session_type=record.session_type,
        external_session_id="discarded",
        total_distance_m=record.total_distance_m,
        work_rate_m_min=record.work_rate_m_min,
        hid_m=record.hid_m,
        sprint_distance_m=record.sprint_distance_m,
        sprint_count=record.sprint_count,
        top_speed_ms=record.top_speed_ms,
        intense_accel_count=record.intense_accel_count,
        high_accel_efforts=record.high_accel_efforts,
        high_decel_efforts=record.high_decel_efforts,
    )


def load_privacy_safe_export(
    path: Path,
    *,
    hmac_secret: str,
) -> tuple[list[PseudonymousSessionLoad], PrivacySafeImportReport]:
    """Return staging-safe metrics; no source identity leaves this function."""

    if len(hmac_secret) < 32:
        raise ValueError("PLAYMAKER_STAGING_HMAC_SECRET must be at least 32 characters")
    secret = hmac_secret.encode()
    records, parser_report = parse_playermaker_file(path)
    selected_keys = {
        (normalize_player_name(record.player_name), record.session_id)
        for record in records
    }
    extras, matched_columns, retained_values = _metric_extras(path, selected_keys)
    validator = _StagingValidator()
    safe_records: list[PseudonymousSessionLoad] = []
    rejected = 0

    for record in records:
        try:
            validator.validate(_canonical_record(record))
        except ValueError:
            rejected += 1
            continue

        source_identity = (
            f"id:{record.player_external_ref.strip()}"
            if record.player_external_ref and record.player_external_ref.strip()
            else f"name:{normalize_player_name(record.player_name)}"
        )
        (
            athlete_id,
            player_id,
            synthetic_label,
            platform_session_id,
            wearable_session_id,
            external_session_id,
        ) = _synthetic_ids(
            secret,
            source_identity=source_identity,
            source_session_id=record.session_id,
        )
        safe_records.append(
            PseudonymousSessionLoad(
                athlete_id=athlete_id,
                player_id=player_id,
                synthetic_label=synthetic_label,
                platform_session_id=platform_session_id,
                wearable_session_id=wearable_session_id,
                external_session_id=external_session_id,
                session_date=record.date,
                session_type=record.session_type,
                duration_min=record.duration_min,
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
                metrics_extra=extras.get(
                    (normalize_player_name(record.player_name), record.session_id),
                    {},
                ),
            )
        )

    report = PrivacySafeImportReport(
        input_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        rows_read=parser_report.rows_read,
        records_selected=len(safe_records),
        records_rejected=rejected,
        pseudonymous_athletes=len({record.athlete_id for record in safe_records}),
        date_min=min((record.session_date for record in safe_records), default=None).isoformat()
        if safe_records
        else None,
        date_max=max((record.session_date for record in safe_records), default=None).isoformat()
        if safe_records
        else None,
        catalog_metric_codes=len({code for code in COLUMN_TO_METRIC.values() if code}),
        export_metric_columns_matched=matched_columns,
        metric_values_retained=retained_values,
    )
    return safe_records, report


class _StagingValidator(BaseLoadImporter):
    source = SOURCE_DEVICE

    def parse(self, _file_or_stream):
        return iter(())
