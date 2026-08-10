from fastapi.testclient import TestClient

from app.main import create_app
from db.engine import DatabaseEngines
from tests.conftest import FakeEngine, FakeResources


def test_health_returns_200_only_when_both_engines_are_available(
    settings,
    healthy_resources,
) -> None:
    with TestClient(create_app(settings=settings, resources=healthy_resources)) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "databases": {
            "core": {
                "status": "ok",
                "role": "app_role",
                "database": "nextgoal_questionnaires",
            },
            "identity": {
                "status": "ok",
                "role": "identity_service_role",
                "database": "nextgoal_questionnaires",
            },
        },
    }


def test_health_returns_503_when_one_engine_is_unavailable(settings) -> None:
    resources = FakeResources(
        engines=DatabaseEngines(
            core=FakeEngine("app_role"),  # type: ignore[arg-type]
            identity=FakeEngine("identity_service_role", error=ConnectionError()),  # type: ignore[arg-type]
        )
    )

    with TestClient(create_app(settings=settings, resources=resources)) as client:
        response = client.get("/health")

    assert response.status_code == 503
    assert response.json()["status"] == "degraded"
    assert response.json()["databases"]["identity"] == {
        "status": "unavailable",
        "role": None,
        "database": None,
    }
