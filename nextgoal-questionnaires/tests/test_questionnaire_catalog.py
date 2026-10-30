from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

import pytest

from api.auth import StaffPrincipal
from api.questionnaires import dispatch_capability, questionnaire_catalog


class MappingResult:
    def __init__(self, rows):
        self.rows = rows

    def mappings(self):
        return self.rows


class FakeSession:
    def __init__(self, rows):
        self.rows = rows

    async def execute(self, _statement):
        return MappingResult(self.rows)


@pytest.mark.asyncio
async def test_catalog_returns_definitions_without_response_data() -> None:
    questionnaire_id = uuid4()
    rows = [
        {
            "id": questionnaire_id,
            "code": "daily_wellness",
            "name": "Wellness giornaliero",
            "type": "daily_wellness",
            "version": "v1",
            "is_active": True,
            "question_code": "fatigue",
            "question_text": "Quanto ti senti affaticato oggi?",
            "scale": "likert5",
            "min": Decimal("1"),
            "max": Decimal("5"),
            "reverse_scored": True,
            "ord": 2,
        }
    ]

    result = await questionnaire_catalog(
        StaffPrincipal(actor_id="staff-test"),
        FakeSession(rows),
    )

    assert len(result) == 1
    assert result[0].questions[0].model_dump() == {
        "code": "fatigue",
        "text": "Quanto ti senti affaticato oggi?",
        "scale": "likert5",
        "min": 1.0,
        "max": 5.0,
        "reverse_scored": True,
        "order": 2,
    }
    serialized = result[0].model_dump_json()
    assert "response" not in serialized
    assert "athlete" not in serialized


@pytest.mark.asyncio
async def test_dispatch_capability_is_explicitly_disabled_without_leaking_secrets(
    settings,
) -> None:
    request = SimpleNamespace(
        app=SimpleNamespace(state=SimpleNamespace(settings=settings)),
    )

    result = await dispatch_capability(
        request,
        StaffPrincipal(actor_id="staff-test"),
    )

    assert result.status == "disabled"
    assert result.provider == "disabled"
    assert result.required_consents == [
        "processing",
        "art9_special",
        "minor_guardian_if_minor",
        "whatsapp_optin",
    ]
    serialized = result.model_dump_json()
    assert "staff-test-key" not in serialized
    assert "phone" not in serialized
