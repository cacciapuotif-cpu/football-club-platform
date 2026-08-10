from uuid import uuid4

from fastapi.testclient import TestClient

import api.provisioning as provisioning_api
from api.dependencies import get_core_session
from app.main import create_app
from services.provisioning_service import ProvisionedAthlete


class EmptySession:
    pass


def _client(settings, healthy_resources, monkeypatch):
    app = create_app(settings=settings, resources=healthy_resources)

    async def override_session():
        yield EmptySession()

    app.dependency_overrides[get_core_session] = override_session
    captured = []

    async def fake_upsert(_session, **payload):
        captured.append(payload)
        return ProvisionedAthlete(**payload)

    monkeypatch.setattr(provisioning_api, "upsert_provisioned_athlete", fake_upsert)
    return TestClient(app), captured


def test_provisioning_rejects_missing_or_read_only_token(
    settings,
    healthy_resources,
    monkeypatch,
) -> None:
    athlete_id = uuid4()
    body = {
        "athlete_id": str(athlete_id),
        "team_id": str(uuid4()),
        "birth_year": 2004,
        "active": True,
    }
    client, captured = _client(settings, healthy_resources, monkeypatch)
    with client:
        missing = client.put(f"/internal/provisioning/athletes/{athlete_id}", json=body)
        wrong_scope = client.put(
            f"/internal/provisioning/athletes/{athlete_id}",
            json=body,
            headers={"Authorization": "Bearer bff-read-test-key"},
        )

    assert missing.status_code == 401
    assert wrong_scope.status_code == 401
    assert captured == []


def test_provisioning_accepts_only_minimum_fields_and_is_repeatable(
    settings,
    healthy_resources,
    monkeypatch,
) -> None:
    athlete_id = uuid4()
    team_id = uuid4()
    body = {
        "athlete_id": str(athlete_id),
        "team_id": str(team_id),
        "birth_year": 2004,
        "active": True,
    }
    headers = {"Authorization": "Bearer provisioning-test-key"}
    client, captured = _client(settings, healthy_resources, monkeypatch)
    with client:
        first = client.put(
            f"/internal/provisioning/athletes/{athlete_id}",
            json=body,
            headers=headers,
        )
        second = client.put(
            f"/internal/provisioning/athletes/{athlete_id}",
            json={**body, "active": False},
            headers=headers,
        )
        pii = client.put(
            f"/internal/provisioning/athletes/{athlete_id}",
            json={**body, "phone": "+390000000000"},
            headers=headers,
        )

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["active"] is False
    assert pii.status_code == 422
    assert captured == [
        {
            "athlete_id": athlete_id,
            "team_id": team_id,
            "birth_year": 2004,
            "active": True,
        },
        {
            "athlete_id": athlete_id,
            "team_id": team_id,
            "birth_year": 2004,
            "active": False,
        },
    ]
