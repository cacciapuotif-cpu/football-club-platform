#!/usr/bin/env python3
"""Read-only, aggregate-only gate for platform/producer roster alignment.

The command intentionally shells into the two local PostgreSQL containers so
database credentials never need to leave their existing runtime boundary. It
loads pseudonymous UUIDs only in memory and never prints them.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any
from uuid import UUID

QueryRunner = Callable[[str, str, str, str], list[str]]


@dataclass(frozen=True, slots=True)
class DatabaseTarget:
    container: str
    user: str
    database: str


PLATFORM_DEFAULT = DatabaseTarget(
    container="football_club_platform_db",
    user="app",
    database="football_club_platform",
)
PRODUCER_DEFAULT = DatabaseTarget(
    container="nextgoal-questionnaires-postgres-1",
    user="postgres",
    database="nextgoal_questionnaires",
)

PRODUCER_DATA_TABLES = (
    "questionnaire_response",
    "wearable_session",
    "derived_score",
    "consent",
    "whatsapp_dispatch_log",
)


def _docker_psql(container: str, user: str, database: str, sql: str) -> list[str]:
    completed = subprocess.run(
        [
            "docker",
            "exec",
            container,
            "psql",
            "-X",
            "-qAt",
            "-v",
            "ON_ERROR_STOP=1",
            "-U",
            user,
            "-d",
            database,
            "-c",
            f"BEGIN TRANSACTION READ ONLY; {sql}; ROLLBACK;",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return [line.strip() for line in completed.stdout.splitlines() if line.strip()]


def _query(target: DatabaseTarget, sql: str, runner: QueryRunner) -> list[str]:
    return runner(target.container, target.user, target.database, sql)


def _uuid_set(target: DatabaseTarget, sql: str, runner: QueryRunner) -> set[UUID]:
    values: set[UUID] = set()
    for line in _query(target, sql, runner):
        try:
            values.add(UUID(line))
        except ValueError as exc:
            raise RuntimeError("database returned a non-UUID identifier") from exc
    return values


def _scalar(target: DatabaseTarget, sql: str, runner: QueryRunner) -> int:
    lines = _query(target, sql, runner)
    if len(lines) != 1:
        raise RuntimeError("aggregate query returned an unexpected row count")
    return int(lines[0])


def _count_by_athlete(
    target: DatabaseTarget,
    table: str,
    runner: QueryRunner,
) -> dict[UUID, int]:
    if table not in PRODUCER_DATA_TABLES:
        raise ValueError("unsupported producer table")
    counts: dict[UUID, int] = {}
    for line in _query(
        target,
        f"SELECT athlete_id::text || ',' || count(*)::text "
        f"FROM core.{table} GROUP BY athlete_id",
        runner,
    ):
        raw_id, raw_count = line.split(",", 1)
        counts[UUID(raw_id)] = int(raw_count)
    return counts


def _distribution(
    target: DatabaseTarget,
    *,
    table: str,
    column: str,
    runner: QueryRunner,
) -> dict[str, int]:
    allowed = {
        ("wearable_session", "source_device"),
        ("derived_score", "pipeline_version"),
        ("questionnaire_response", "channel"),
    }
    if (table, column) not in allowed:
        raise ValueError("unsupported provenance distribution")
    result: dict[str, int] = {}
    for line in _query(
        target,
        f"SELECT coalesce({column}, '<null>') || ',' || count(*)::text "
        f"FROM core.{table} GROUP BY {column} ORDER BY {column}",
        runner,
    ):
        label, raw_count = line.rsplit(",", 1)
        result[label] = int(raw_count)
    return result


def build_report(
    *,
    platform_athletes: set[UUID],
    producer_athletes: set[UUID],
    platform_teams: set[UUID],
    producer_teams: set[UUID],
    platform_linked_players: int,
    platform_orphan_athletes: int,
    platform_active_roster_without_athlete: int,
    producer_active_athletes: int,
    producer_data: Mapping[str, Mapping[UUID, int]],
    provenance: Mapping[str, Mapping[str, int]],
) -> dict[str, Any]:
    shared = platform_athletes & producer_athletes
    platform_only = platform_athletes - producer_athletes
    producer_only = producer_athletes - platform_athletes
    shared_teams = platform_teams & producer_teams
    producer_only_teams = producer_teams - platform_teams

    producer_only_data: dict[str, dict[str, int]] = {}
    producer_only_rows = 0
    for table in PRODUCER_DATA_TABLES:
        counts = producer_data.get(table, {})
        affected = producer_only & set(counts)
        rows = sum(counts[athlete_id] for athlete_id in affected)
        producer_only_rows += rows
        producer_only_data[table] = {
            "rows": rows,
            "athletes": len(affected),
        }

    test_provenance = bool(
        provenance.get("wearable_sources", {}).get("synthetic-test", 0)
        or provenance.get("wearable_sources", {}).get("integration-test", 0)
        or provenance.get("pipeline_versions", {}).get("dev", 0)
    )
    blockers: list[str] = []
    if platform_orphan_athletes:
        blockers.append("platform_orphan_athletes")
    if platform_active_roster_without_athlete:
        blockers.append("active_roster_without_shared_athlete_uuid")
    if producer_only:
        blockers.append("producer_only_legacy_cohort")
    if producer_only_rows:
        blockers.append("producer_only_cohort_has_data")
    if producer_only_teams:
        blockers.append("producer_team_ids_not_in_platform")
    if test_provenance:
        blockers.append("test_provenance_present_in_producer")
    if platform_only:
        blockers.append("platform_roster_not_provisioned")

    return {
        "contract": "pilot-roster-readiness-v1",
        "read_only": True,
        "contains_pii": False,
        "identities": {
            "platform_athletes": len(platform_athletes),
            "platform_linked_players": platform_linked_players,
            "producer_athletes": len(producer_athletes),
            "producer_active_athletes": producer_active_athletes,
            "shared_athlete_ids": len(shared),
            "platform_only_athlete_ids": len(platform_only),
            "producer_only_athlete_ids": len(producer_only),
        },
        "teams": {
            "platform_team_ids": len(platform_teams),
            "producer_team_ids": len(producer_teams),
            "shared_team_ids": len(shared_teams),
            "producer_only_team_ids": len(producer_only_teams),
        },
        "platform_integrity": {
            "orphan_athletes": platform_orphan_athletes,
            "active_roster_without_athlete": platform_active_roster_without_athlete,
        },
        "producer_only_data": producer_only_data,
        "producer_only_data_rows": producer_only_rows,
        "provenance": {key: dict(value) for key, value in provenance.items()},
        "test_provenance_detected": test_provenance,
        "roster_reconciled": not blockers,
        "blockers": blockers,
        "required_action": (
            "quarantine_legacy_test_cohort_before_platform_provisioning"
            if producer_only or test_provenance
            else "repair_platform_roster_integrity"
            if platform_orphan_athletes or platform_active_roster_without_athlete
            else "provision_platform_roster"
            if platform_only
            else "none"
        ),
    }


def audit(
    platform: DatabaseTarget,
    producer: DatabaseTarget,
    *,
    runner: QueryRunner = _docker_psql,
) -> dict[str, Any]:
    platform_athletes = _uuid_set(platform, "SELECT athlete_id::text FROM athletes", runner)
    producer_athletes = _uuid_set(
        producer,
        "SELECT athlete_id::text FROM core.athlete",
        runner,
    )
    platform_teams = _uuid_set(platform, "SELECT id::text FROM teams", runner)
    producer_teams = _uuid_set(
        producer,
        "SELECT DISTINCT team_id::text FROM core.athlete",
        runner,
    )
    producer_data = {
        table: _count_by_athlete(producer, table, runner)
        for table in PRODUCER_DATA_TABLES
    }
    provenance = {
        "wearable_sources": _distribution(
            producer,
            table="wearable_session",
            column="source_device",
            runner=runner,
        ),
        "pipeline_versions": _distribution(
            producer,
            table="derived_score",
            column="pipeline_version",
            runner=runner,
        ),
        "response_channels": _distribution(
            producer,
            table="questionnaire_response",
            column="channel",
            runner=runner,
        ),
    }
    return build_report(
        platform_athletes=platform_athletes,
        producer_athletes=producer_athletes,
        platform_teams=platform_teams,
        producer_teams=producer_teams,
        platform_linked_players=_scalar(
            platform,
            "SELECT count(*) FROM athletes WHERE player_id IS NOT NULL",
            runner,
        ),
        platform_orphan_athletes=_scalar(
            platform,
            "SELECT count(*) FROM athletes WHERE player_id IS NULL",
            runner,
        ),
        platform_active_roster_without_athlete=_scalar(
            platform,
            "SELECT count(*) FROM players p LEFT JOIN athletes a ON a.player_id=p.id "
            "WHERE p.is_active AND p.team_id IS NOT NULL AND a.athlete_id IS NULL",
            runner,
        ),
        producer_active_athletes=_scalar(
            producer,
            "SELECT count(*) FROM core.athlete WHERE active",
            runner,
        ),
        producer_data=producer_data,
        provenance=provenance,
    )


def _target_from_args(args: argparse.Namespace, prefix: str) -> DatabaseTarget:
    default = PLATFORM_DEFAULT if prefix == "platform" else PRODUCER_DEFAULT
    return DatabaseTarget(
        container=getattr(args, f"{prefix}_container") or default.container,
        user=getattr(args, f"{prefix}_user") or default.user,
        database=getattr(args, f"{prefix}_database") or default.database,
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audit roster alignment without printing UUIDs or PII.",
    )
    for prefix, default in (
        ("platform", PLATFORM_DEFAULT),
        ("producer", PRODUCER_DEFAULT),
    ):
        parser.add_argument(f"--{prefix}-container", default=default.container)
        parser.add_argument(f"--{prefix}-user", default=default.user)
        parser.add_argument(f"--{prefix}-database", default=default.database)
    args = parser.parse_args()
    report = audit(
        _target_from_args(args, "platform"),
        _target_from_args(args, "producer"),
    )
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["roster_reconciled"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
