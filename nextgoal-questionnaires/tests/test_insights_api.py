from datetime import date
from uuid import uuid4

from fastapi.testclient import TestClient

import api.insights as insights_api
from api.dependencies import get_core_session
from app.main import create_app
from services.honest_insight_service import (
    DispatchSummaryResult,
    ForecastResult,
    InsightCardResult,
    InsightFeedResult,
    MetricSnapshot,
    ReadinessFactor,
    ReadinessResult,
)


class AuditSession:
    def __init__(self) -> None:
        self.calls: list[tuple[object, object]] = []

    async def execute(self, statement, parameters=None):
        self.calls.append((statement, parameters))
        return None


def _client(settings, healthy_resources, session: AuditSession) -> TestClient:
    app = create_app(settings=settings, resources=healthy_resources)

    async def override_session():
        yield session

    app.dependency_overrides[get_core_session] = override_session
    return TestClient(app)


def _headers(actor_id: str = "staff-user-42") -> dict[str, str]:
    return {
        "Authorization": "Bearer bff-read-test-key",
        "X-Staff-Actor-ID": actor_id,
    }


def test_honest_insights_reject_unauthenticated_and_staff_admin_tokens(
    settings,
    healthy_resources,
) -> None:
    athlete_id = uuid4()
    app = create_app(settings=settings, resources=healthy_resources)
    with TestClient(app) as client:
        missing = client.get(f"/athletes/{athlete_id}/forecast")
        staff_token = client.get(
            f"/athletes/{athlete_id}/forecast",
            headers={
                "Authorization": "Bearer staff-test-key",
                "X-Staff-Actor-ID": "staff-user-42",
            },
        )

    assert missing.status_code == 401
    assert staff_token.status_code == 401


def test_readiness_is_backend_computed_and_audited_with_forwarded_actor(
    settings,
    healthy_resources,
    monkeypatch,
) -> None:
    athlete_id = uuid4()
    session = AuditSession()

    async def fake_readiness(_session, requested_id, as_of):
        assert requested_id == athlete_id
        return ReadinessResult(
            athlete_id=athlete_id,
            as_of=as_of,
            state="amber",
            baseline_ready=True,
            days_remaining=None,
            factors=[ReadinessFactor("wellness_z", "below", -1.2)],
            metrics=[
                MetricSnapshot(
                    "wellness_index",
                    3.8,
                    4.2,
                    0.5,
                    -0.8,
                    "below",
                    True,
                )
            ],
        )

    monkeypatch.setattr(insights_api, "readiness_for_athlete", fake_readiness)

    with _client(settings, healthy_resources, session) as client:
        response = client.get(
            f"/athletes/{athlete_id}/readiness",
            headers=_headers(),
        )

    assert response.status_code == 200
    assert response.json() == {
        "athlete_id": str(athlete_id),
        "as_of": date.today().isoformat(),
        "state": "amber",
        "baseline_ready": True,
        "days_remaining": None,
        "factors": [
            {"code": "wellness_z", "direction": "below", "vs_baseline": -1.2}
        ],
    }
    audit_parameters = session.calls[-1][1]
    assert audit_parameters[0]["actor_id"] == "staff-user-42"
    assert audit_parameters[0]["athlete_id"] == athlete_id


def test_forecast_never_exposes_points_without_validated_registry(
    settings,
    healthy_resources,
    monkeypatch,
) -> None:
    athlete_id = uuid4()
    session = AuditSession()

    async def fake_forecast(_session, requested_id, target, _as_of):
        assert requested_id == athlete_id
        return ForecastResult(
            target=target,
            model="pipeline-v1",
            status="unvalidated",
            days_remaining=None,
            points=[{"point": 0.9}],
        )

    monkeypatch.setattr(insights_api, "forecast_for_athlete", fake_forecast)

    with _client(settings, healthy_resources, session) as client:
        response = client.get(
            f"/athletes/{athlete_id}/forecast?target=wellness_index",
            headers=_headers(),
        )

    assert response.status_code == 200
    assert response.json() == {
        "target": "wellness_index",
        "model": "pipeline-v1",
        "status": "unvalidated",
        "days_remaining": None,
        "points": [],
    }


def test_metrics_uses_requested_date_and_preserves_uniform_contract(
    settings,
    healthy_resources,
    monkeypatch,
) -> None:
    athlete_id = uuid4()
    requested_date = date(2026, 8, 4)
    session = AuditSession()

    async def fake_readiness(_session, requested_id, as_of):
        assert requested_id == athlete_id
        assert as_of == requested_date
        return ReadinessResult(
            athlete_id=athlete_id,
            as_of=as_of,
            state="baseline",
            baseline_ready=False,
            days_remaining=7,
            factors=[],
            metrics=[
                MetricSnapshot(
                    "sprint_distance",
                    120,
                    120,
                    0,
                    None,
                    "within",
                    True,
                ),
                MetricSnapshot("energy", 4, None, None, None, None, False),
            ],
        )

    monkeypatch.setattr(insights_api, "readiness_for_athlete", fake_readiness)

    with _client(settings, healthy_resources, session) as client:
        response = client.get(
            f"/athletes/{athlete_id}/metrics?as_of={requested_date.isoformat()}",
            headers=_headers(),
        )

    assert response.status_code == 200
    assert response.json()["metrics"] == [
        {
            "code": "sprint_distance",
            "current": 120.0,
            "baseline_mean": 120.0,
            "baseline_sd": 0.0,
            "z": None,
            "vs_normal": "within",
            "baseline_ready": True,
        },
        {
            "code": "energy",
            "current": 4.0,
            "baseline_mean": None,
            "baseline_sd": None,
            "z": None,
            "vs_normal": None,
            "baseline_ready": False,
        },
    ]


def test_insight_feed_returns_only_service_admitted_cards(
    settings,
    healthy_resources,
    monkeypatch,
) -> None:
    athlete_id = uuid4()
    team_id = uuid4()
    session = AuditSession()

    async def fake_feed(_session, requested_team_id, _as_of):
        assert requested_team_id == team_id
        return InsightFeedResult(
            cold_start=False,
            days_remaining=None,
            cards=[
                InsightCardResult(
                    athlete_id=athlete_id,
                    headline="Wellness sotto il suo normale — vale un check",
                    overlay={
                        "unit": "z_score",
                        "series": [
                            {
                                "code": "external_load_z",
                                "label": "Carico esterno",
                                "points": [{"date": "2026-08-09", "value": 1.4}],
                            },
                            {
                                "code": "wellness_z",
                                "label": "Wellness",
                                "points": [{"date": "2026-08-09", "value": -1.2}],
                            },
                        ],
                    },
                )
            ],
            evaluated_athlete_ids=[athlete_id],
        )

    monkeypatch.setattr(insights_api, "insight_feed", fake_feed)

    with _client(settings, healthy_resources, session) as client:
        response = client.get(
            f"/insights/today?team_id={team_id}",
            headers=_headers(),
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["cards"][0]["athlete_name"] is None
    assert payload["cards"][0]["athlete_id"] == str(athlete_id)
    assert "vale un check" in payload["cards"][0]["headline"]


def test_dispatch_summary_is_aggregate_and_contains_no_pii(
    settings,
    healthy_resources,
    monkeypatch,
) -> None:
    team_id = uuid4()
    session = AuditSession()

    async def fake_summary(_session, requested_team_id, window, days):
        assert requested_team_id == team_id
        assert (window, days) == ("7d", 7)
        return DispatchSummaryResult(
            window="7d",
            sent=40,
            delivered=None,
            opted_out=2,
            failed=1,
            responded=31,
            response_rate=0.775,
            unattributed=3,
        )

    monkeypatch.setattr(insights_api, "dispatch_summary", fake_summary)

    with _client(settings, healthy_resources, session) as client:
        response = client.get(
            f"/questionnaires/dispatch-summary?team_id={team_id}&window=7d",
            headers=_headers(),
        )

    assert response.status_code == 200
    assert response.json() == {
        "window": "7d",
        "sent": 40,
        "delivered": None,
        "opted_out": 2,
        "failed": 1,
        "responded": 31,
        "response_rate": 0.775,
        "unattributed": 3,
    }
    body = response.text.lower()
    assert "phone" not in body
    assert "provider_msg_id" not in body


def test_staff_actor_header_rejects_blank_identifiers(
    settings,
    healthy_resources,
) -> None:
    session = AuditSession()
    with _client(settings, healthy_resources, session) as client:
        response = client.get(
            f"/athletes/{uuid4()}/readiness",
            headers=_headers("   "),
        )

    assert response.status_code == 400
