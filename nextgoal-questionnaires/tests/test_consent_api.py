from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from api.consent import get_consent_service
from app.main import create_app
from models.consent import ConsentType
from services.consent_service import ConsentStatus


class FakeConsentService:
    def __init__(self) -> None:
        self.consent = None
        self.withdrawn = None

    async def grant(self, athlete_id, type, version):
        self.consent = SimpleNamespace(
            consent_id=uuid4(),
            athlete_id=athlete_id,
            type=type,
            version=version,
            granted_at=datetime.now(UTC),
            withdrawn_at=None,
        )
        return self.consent

    async def withdraw(self, athlete_id, type) -> None:
        self.withdrawn = (athlete_id, type)

    async def status(self, _athlete_id):
        return ConsentStatus(processing=True, art9=True, guardian=False)


@pytest.mark.parametrize(
    ("method", "suffix", "body"),
    [
        ("post", "", {"type": "processing", "version": "v1"}),
        ("post", "/withdraw", {"type": "processing"}),
        ("get", "/status", None),
    ],
)
def test_consent_endpoints_require_staff_authentication(
    settings,
    healthy_resources,
    method,
    suffix,
    body,
) -> None:
    athlete_id = uuid4()
    application = create_app(settings=settings, resources=healthy_resources)
    application.dependency_overrides[get_consent_service] = FakeConsentService

    with TestClient(application) as client:
        response = client.request(
            method,
            f"/athletes/{athlete_id}/consent{suffix}",
            json=body,
        )

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_authorized_staff_can_grant_withdraw_and_read_status(
    settings,
    healthy_resources,
) -> None:
    athlete_id = uuid4()
    fake_service = FakeConsentService()
    application = create_app(settings=settings, resources=healthy_resources)
    application.dependency_overrides[get_consent_service] = lambda: fake_service
    headers = {"Authorization": "Bearer staff-test-key"}

    with TestClient(application) as client:
        grant = client.post(
            f"/athletes/{athlete_id}/consent",
            json={"type": "processing", "version": "v1"},
            headers=headers,
        )
        current_status = client.get(
            f"/athletes/{athlete_id}/consent/status",
            headers=headers,
        )
        withdraw = client.post(
            f"/athletes/{athlete_id}/consent/withdraw",
            json={"type": "processing"},
            headers=headers,
        )

    assert grant.status_code == 200
    assert grant.json()["type"] == "processing"
    assert current_status.status_code == 200
    assert current_status.json() == {
        "processing": True,
        "art9": True,
        "guardian": False,
    }
    assert "full_name" not in current_status.text
    assert withdraw.status_code == 204
    assert fake_service.withdrawn == (athlete_id, ConsentType.PROCESSING)
