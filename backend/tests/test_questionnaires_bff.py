from datetime import date
from types import SimpleNamespace
from uuid import uuid4

import app.routers.honest_insights as honest_insights_module
import app.services.questionnaires_bff as bff_module
import httpx
import pytest
from app.dependencies import get_current_user
from app.models.sessions_wellness import AthleteStatus
from app.routers.honest_insights import athlete_forecast, today_insights
from app.routers.honest_insights import router as honest_insights_router
from app.schemas.baseline import AthleteBaselineMetrics
from app.services.athlete_provisioning import provision_player_athlete
from app.services.questionnaires_bff import QuestionnairesBffClient
from fastapi import FastAPI, HTTPException
from pydantic import ValidationError


class FakeHttpResponse:
    def __init__(self, status_code: int, payload) -> None:
        self.status_code = status_code
        self._payload = payload

    def json(self):
        if isinstance(self._payload, ValueError):
            raise self._payload
        return self._payload


class FakeAsyncClient:
    response = FakeHttpResponse(200, {})
    last_request = None

    def __init__(self, **_kwargs) -> None:
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args) -> None:
        return None

    async def request(self, method, path, *, params, json, headers):
        type(self).last_request = (method, path, params, json, headers)
        return type(self).response


class FakeResult:
    def __init__(self, *, scalar=None, rows=None) -> None:
        self.scalar = scalar
        self.rows = rows or []

    def scalar_one_or_none(self):
        return self.scalar

    def all(self):
        return self.rows


class FakeSession:
    def __init__(self, *results: FakeResult) -> None:
        self.results = list(results)

    async def execute(self, _statement):
        return self.results.pop(0)


class FakeBff:
    def __init__(self, payload) -> None:
        self.payload = payload

    async def forecast(self, *_args):
        return self.payload

    async def insights(self, *_args):
        return self.payload


def test_bff_routes_require_auth_instead_of_treating_user_as_query_parameter() -> None:
    app = FastAPI()
    app.include_router(honest_insights_router)
    route = next(
        route
        for route in app.routes
        if getattr(route, "path", "") == "/athletes/{athlete_id}/readiness"
    )
    role_dependency = next(
        dependency
        for dependency in route.dependant.dependencies
        if dependency.name == "current_user"
    )

    assert role_dependency.query_params == []
    assert [dependency.call for dependency in role_dependency.dependencies] == [
        get_current_user
    ]


@pytest.mark.asyncio
async def test_bff_forwards_server_secret_and_real_staff_actor(monkeypatch) -> None:
    monkeypatch.setattr(bff_module.httpx, "AsyncClient", FakeAsyncClient)
    athlete_id = uuid4()
    actor_id = uuid4()
    FakeAsyncClient.response = FakeHttpResponse(
        200,
        {
            "athlete_id": str(athlete_id),
            "state": "baseline",
        },
    )
    client = QuestionnairesBffClient("http://questionnaires:8080/", "secret", 5)

    payload = await client.readiness(athlete_id, actor_id)

    assert payload["state"] == "baseline"
    assert FakeAsyncClient.last_request == (
        "GET",
        f"/athletes/{athlete_id}/readiness",
        None,
        None,
        {
            "Authorization": "Bearer secret",
            "X-Staff-Actor-ID": str(actor_id),
        },
    )


@pytest.mark.asyncio
async def test_metrics_forwards_historical_as_of_without_client_calculation(monkeypatch) -> None:
    monkeypatch.setattr(bff_module.httpx, "AsyncClient", FakeAsyncClient)
    athlete_id = uuid4()
    actor_id = uuid4()
    as_of = date(2026, 8, 4)
    FakeAsyncClient.response = FakeHttpResponse(
        200,
        {"athlete_id": str(athlete_id), "as_of": as_of.isoformat(), "metrics": []},
    )
    client = QuestionnairesBffClient("http://questionnaires:8080", "secret", 5)

    await client.metrics(athlete_id, actor_id, as_of=as_of)

    assert FakeAsyncClient.last_request[2] == {"as_of": "2026-08-04"}


def test_platform_contract_rejects_malformed_upstream_baseline_state() -> None:
    with pytest.raises(ValidationError):
        AthleteBaselineMetrics.model_validate(
            {
                "athlete_id": str(uuid4()),
                "as_of": "2026-08-10",
                "metrics": [
                    {
                        "code": "srpe_load",
                        "current": 420,
                        "baseline_mean": None,
                        "baseline_sd": None,
                        "z": 2.1,
                        "vs_normal": "above",
                        "baseline_ready": False,
                    }
                ],
            }
        )


@pytest.mark.asyncio
async def test_bff_fails_closed_when_service_is_not_configured() -> None:
    client = QuestionnairesBffClient(None, None, 5)

    with pytest.raises(HTTPException) as error:
        await client.readiness(uuid4(), uuid4())

    assert error.value.status_code == 503


@pytest.mark.asyncio
async def test_bff_sanitizes_upstream_network_failures(monkeypatch) -> None:
    class FailingClient(FakeAsyncClient):
        async def request(self, method, path, *, params, json, headers):
            request = httpx.Request("GET", f"http://questionnaires{path}")
            raise httpx.ConnectError("private upstream detail", request=request)

    monkeypatch.setattr(bff_module.httpx, "AsyncClient", FailingClient)
    client = QuestionnairesBffClient("http://questionnaires", "secret", 5)

    with pytest.raises(HTTPException) as error:
        await client.readiness(uuid4(), uuid4())

    assert error.value.status_code == 503
    assert error.value.detail == "questionnaire scoring service is unavailable"
    assert "private" not in error.value.detail


@pytest.mark.asyncio
async def test_router_rejects_unvalidated_forecast_points() -> None:
    organization_id = uuid4()
    athlete_id = uuid4()
    current_user = SimpleNamespace(id=uuid4(), organization_id=organization_id)
    session = FakeSession(
        FakeResult(
            scalar=SimpleNamespace(
                athlete_id=athlete_id,
                tenant_id=organization_id,
            )
        )
    )
    upstream = FakeBff(
        {
            "target": "readiness",
            "model": "unvalidated-v1",
            "status": "unvalidated",
            "days_remaining": None,
            "points": [
                {
                    "horizon_date": "2026-08-15",
                    "point": 0.7,
                    "lower": 0.5,
                    "upper": 0.9,
                }
            ],
        }
    )

    with pytest.raises(HTTPException) as error:
        await athlete_forecast(
            athlete_id,
            current_user,
            session,
            upstream,
            "readiness",
        )

    assert error.value.status_code == 502


@pytest.mark.asyncio
async def test_authorized_insight_view_adds_name_but_never_phone(monkeypatch) -> None:
    organization_id = uuid4()
    team_id = uuid4()
    athlete_id = uuid4()
    current_user = SimpleNamespace(id=uuid4(), organization_id=organization_id)
    athlete = SimpleNamespace(athlete_id=athlete_id, tenant_id=organization_id)
    player = SimpleNamespace(
        first_name="Mario",
        last_name="Rossi",
        phone="+393331234567",
    )
    session = FakeSession(
        FakeResult(scalar=SimpleNamespace(id=team_id, organization_id=organization_id)),
        FakeResult(rows=[(athlete, player)]),
    )
    upstream = FakeBff(
        {
            "cold_start": False,
            "days_remaining": None,
            "cards": [
                {
                    "athlete_id": str(athlete_id),
                    "headline": "Wellness sotto il suo normale — vale un check",
                    "overlay": {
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
                }
            ],
        }
    )

    async def no_objective_cards(*_args):
        return []

    monkeypatch.setattr(
        honest_insights_module,
        "team_objective_insights",
        no_objective_cards,
    )
    response = await today_insights(team_id, current_user, session, upstream)

    assert response.cards[0].athlete_name == "M. Rossi"
    assert "+393331234567" not in response.model_dump_json()


@pytest.mark.asyncio
async def test_cold_start_psychology_does_not_hide_admitted_objective_cards(
    monkeypatch,
) -> None:
    organization_id = uuid4()
    team_id = uuid4()
    athlete_id = uuid4()
    current_user = SimpleNamespace(id=uuid4(), organization_id=organization_id)
    session = FakeSession(
        FakeResult(scalar=SimpleNamespace(id=team_id, organization_id=organization_id)),
    )
    upstream = FakeBff(
        {"cold_start": True, "days_remaining": 28, "cards": []}
    )

    async def objective_cards(*_args):
        return [
            {
                "athlete_id": athlete_id,
                "athlete_name": "A. Test",
                "team_name": "Squadra Test",
                "metric": "touches_per_min",
                "priority": "low",
                "message": "Coinvolgimento tecnico sotto la squadra.",
                "coach_note": "Tocchi al minuto sotto la mediana squadra.",
                "evidence": "tocchi al minuto al 70% della mediana squadra",
                "ratio": 0.7,
                "drill_down_url": "/monitoring",
            }
        ]

    monkeypatch.setattr(
        honest_insights_module,
        "team_objective_insights",
        objective_cards,
    )

    response = await today_insights(team_id, current_user, session, upstream)

    assert response.cold_start is True
    assert response.days_remaining == 28
    assert response.cards == []
    assert len(response.objective_cards) == 1
    assert response.objective_cards[0].ratio == 0.7


@pytest.mark.asyncio
async def test_catalog_client_accepts_only_an_array_of_definitions(monkeypatch) -> None:
    monkeypatch.setattr(bff_module.httpx, "AsyncClient", FakeAsyncClient)
    actor_id = uuid4()
    FakeAsyncClient.response = FakeHttpResponse(
        200,
        [{"code": "daily_wellness", "questions": []}],
    )
    client = QuestionnairesBffClient("http://questionnaires", "secret", 5)

    payload = await client.questionnaire_catalog(actor_id)

    assert payload == [{"code": "daily_wellness", "questions": []}]
    assert FakeAsyncClient.last_request == (
        "GET",
        "/questionnaires/catalog",
        None,
        None,
        {
            "Authorization": "Bearer secret",
            "X-Staff-Actor-ID": str(actor_id),
        },
    )


@pytest.mark.asyncio
async def test_dispatch_capability_uses_read_contract_without_secrets_in_payload(
    monkeypatch,
) -> None:
    monkeypatch.setattr(bff_module.httpx, "AsyncClient", FakeAsyncClient)
    actor_id = uuid4()
    FakeAsyncClient.response = FakeHttpResponse(
        200,
        {
            "channel": "whatsapp",
            "provider": "disabled",
            "status": "disabled",
            "template_configured": True,
            "required_consents": [
                "processing",
                "art9_special",
                "minor_guardian_if_minor",
                "whatsapp_optin",
            ],
        },
    )
    client = QuestionnairesBffClient("http://questionnaires", "secret", 5)

    payload = await client.dispatch_capability(actor_id)

    assert payload["status"] == "disabled"
    assert "api_key" not in payload
    assert FakeAsyncClient.last_request == (
        "GET",
        "/questionnaires/dispatch-capability",
        None,
        None,
        {
            "Authorization": "Bearer secret",
            "X-Staff-Actor-ID": str(actor_id),
        },
    )


@pytest.mark.asyncio
async def test_bff_rejects_cards_in_a_cold_start_feed() -> None:
    organization_id = uuid4()
    team_id = uuid4()
    current_user = SimpleNamespace(id=uuid4(), organization_id=organization_id)
    session = FakeSession(
        FakeResult(scalar=SimpleNamespace(id=team_id, organization_id=organization_id)),
    )
    upstream = FakeBff(
        {
            "cold_start": True,
            "days_remaining": 8,
            "cards": [{"athlete_id": str(uuid4())}],
        }
    )

    with pytest.raises(HTTPException) as error:
        await today_insights(team_id, current_user, session, upstream)

    assert error.value.status_code == 502
    assert error.value.detail == "cold-start insight feed contained cards"


@pytest.mark.asyncio
async def test_provisioning_uses_dedicated_secret_and_minimum_pseudonymous_payload(
    monkeypatch,
) -> None:
    monkeypatch.setattr(bff_module.httpx, "AsyncClient", FakeAsyncClient)
    athlete_id = uuid4()
    team_id = uuid4()
    FakeAsyncClient.response = FakeHttpResponse(
        200,
        {
            "athlete_id": str(athlete_id),
            "team_id": str(team_id),
            "birth_year": 2004,
            "active": True,
        },
    )
    client = QuestionnairesBffClient(
        "http://questionnaires",
        "read-only-secret",
        5,
        "provisioning-secret",
    )

    await client.provision_athlete(
        athlete_id=athlete_id,
        team_id=team_id,
        birth_year=2004,
        active=True,
    )

    method, path, params, body, headers = FakeAsyncClient.last_request
    assert method == "PUT"
    assert path == f"/internal/provisioning/athletes/{athlete_id}"
    assert params is None
    assert body == {
        "athlete_id": str(athlete_id),
        "team_id": str(team_id),
        "birth_year": 2004,
        "active": True,
    }
    assert headers == {"Authorization": "Bearer provisioning-secret"}
    assert not ({"name", "phone", "consent"} & body.keys())


@pytest.mark.asyncio
async def test_platform_soft_removal_provisions_active_false() -> None:
    class CapturingProvisioner:
        payload = None

        async def provision_athlete(self, **payload):
            self.payload = payload
            return payload

    provisioner = CapturingProvisioner()
    athlete_id = uuid4()
    team_id = uuid4()

    await provision_player_athlete(
        provisioner,
        SimpleNamespace(
            team_id=team_id,
            date_of_birth=date(2004, 6, 1),
            is_active=False,
        ),
        SimpleNamespace(
            athlete_id=athlete_id,
            status=AthleteStatus.INACTIVE,
        ),
    )

    assert provisioner.payload == {
        "athlete_id": athlete_id,
        "team_id": team_id,
        "birth_year": 2004,
        "active": False,
    }
