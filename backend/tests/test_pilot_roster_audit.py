import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from uuid import UUID

SCRIPT = Path(__file__).parents[2] / "scripts" / "audit_pilot_roster.py"
SPEC = spec_from_file_location("audit_pilot_roster", SCRIPT)
assert SPEC and SPEC.loader
audit_module = module_from_spec(SPEC)
sys.modules[SPEC.name] = audit_module
SPEC.loader.exec_module(audit_module)


def _id(value: int) -> UUID:
    return UUID(int=value)


def test_report_blocks_legacy_test_cohort_without_exposing_ids() -> None:
    report = audit_module.build_report(
        platform_athletes={_id(1), _id(2)},
        producer_athletes={_id(1), _id(9)},
        platform_teams={_id(101)},
        producer_teams={_id(101), _id(109)},
        platform_linked_players=2,
        platform_orphan_athletes=0,
        platform_active_roster_without_athlete=0,
        producer_active_athletes=2,
        producer_data={
            "wearable_session": {_id(9): 12},
            "derived_score": {_id(9): 3},
        },
        provenance={
            "wearable_sources": {"synthetic-test": 12},
            "pipeline_versions": {"dev": 3},
            "response_channels": {},
        },
    )

    assert report["roster_reconciled"] is False
    assert report["producer_only_data_rows"] == 15
    assert report["required_action"] == (
        "quarantine_legacy_test_cohort_before_platform_provisioning"
    )
    assert "producer_only_cohort_has_data" in report["blockers"]
    assert str(_id(9)) not in str(report)
    assert report["contains_pii"] is False


def test_report_allows_exact_clean_alignment() -> None:
    report = audit_module.build_report(
        platform_athletes={_id(1), _id(2)},
        producer_athletes={_id(1), _id(2)},
        platform_teams={_id(101)},
        producer_teams={_id(101)},
        platform_linked_players=2,
        platform_orphan_athletes=0,
        platform_active_roster_without_athlete=0,
        producer_active_athletes=2,
        producer_data={},
        provenance={
            "wearable_sources": {},
            "pipeline_versions": {},
            "response_channels": {},
        },
    )

    assert report["roster_reconciled"] is True
    assert report["blockers"] == []
    assert report["required_action"] == "none"
