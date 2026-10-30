"""Server-side client for the isolated questionnaires/scoring service."""

from __future__ import annotations

from datetime import date
from typing import Any, Literal
from uuid import UUID

import httpx
from app.config import settings
from fastapi import HTTPException, status


class QuestionnairesBffClient:
    def __init__(
        self,
        base_url: str | None,
        api_key: str | None,
        timeout_seconds: float,
        provisioning_api_key: str | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/") if base_url else None
        self.api_key = api_key
        self.timeout_seconds = timeout_seconds
        self.provisioning_api_key = provisioning_api_key

    async def _request(
        self,
        method: str,
        path: str,
        *,
        api_key: str | None,
        actor_id: UUID | None = None,
        params: dict[str, str] | None = None,
        json: dict[str, Any] | None = None,
        response_container: Literal["object", "array"] = "object",
    ) -> dict[str, Any] | list[Any]:
        if not self.base_url or not api_key:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="questionnaire scoring service is not configured",
            )
        headers = {
            "Authorization": f"Bearer {api_key}",
        }
        if actor_id is not None:
            headers["X-Staff-Actor-ID"] = str(actor_id)
        try:
            async with httpx.AsyncClient(
                base_url=self.base_url,
                timeout=self.timeout_seconds,
            ) as client:
                response = await client.request(
                    method,
                    path,
                    params=params,
                    json=json,
                    headers=headers,
                )
        except (httpx.TimeoutException, httpx.NetworkError) as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="questionnaire scoring service is unavailable",
            ) from exc
        if response.status_code == 404:
            raise HTTPException(status_code=404, detail="athlete data not found")
        if response.status_code >= 400:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="questionnaire scoring service rejected the request",
            )
        try:
            payload = response.json()
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="invalid questionnaire scoring response",
            ) from exc
        expected_type = dict if response_container == "object" else list
        if not isinstance(payload, expected_type):
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="invalid questionnaire scoring response",
            )
        return payload

    async def _get(
        self,
        path: str,
        *,
        actor_id: UUID,
        params: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        payload = await self._request(
            "GET",
            path,
            api_key=self.api_key,
            actor_id=actor_id,
            params=params,
        )
        assert isinstance(payload, dict)
        return payload

    async def readiness(self, athlete_id: UUID, actor_id: UUID) -> dict[str, Any]:
        return await self._get(f"/athletes/{athlete_id}/readiness", actor_id=actor_id)

    async def metrics(
        self,
        athlete_id: UUID,
        actor_id: UUID,
        *,
        as_of: date | None = None,
    ) -> dict[str, Any]:
        return await self._get(
            f"/athletes/{athlete_id}/metrics",
            actor_id=actor_id,
            params={"as_of": as_of.isoformat()} if as_of is not None else None,
        )

    async def forecast(
        self,
        athlete_id: UUID,
        actor_id: UUID,
        target: str,
    ) -> dict[str, Any]:
        return await self._get(
            f"/athletes/{athlete_id}/forecast",
            actor_id=actor_id,
            params={"target": target},
        )

    async def insights(
        self,
        team_id: UUID,
        actor_id: UUID,
    ) -> dict[str, Any]:
        return await self._get(
            "/insights/today",
            actor_id=actor_id,
            params={"team_id": str(team_id)},
        )

    async def dispatch_summary(
        self,
        team_id: UUID,
        actor_id: UUID,
        window: str,
    ) -> dict[str, Any]:
        return await self._get(
            "/questionnaires/dispatch-summary",
            actor_id=actor_id,
            params={"team_id": str(team_id), "window": window},
        )

    async def questionnaire_catalog(self, actor_id: UUID) -> list[dict[str, Any]]:
        payload = await self._request(
            "GET",
            "/questionnaires/catalog",
            api_key=self.api_key,
            actor_id=actor_id,
            response_container="array",
        )
        if not isinstance(payload, list):
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="invalid questionnaire catalog response",
            )
        if not all(isinstance(item, dict) for item in payload):
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="invalid questionnaire catalog response",
            )
        return payload

    async def dispatch_capability(self, actor_id: UUID) -> dict[str, Any]:
        return await self._get(
            "/questionnaires/dispatch-capability",
            actor_id=actor_id,
        )

    async def provision_athlete(
        self,
        *,
        athlete_id: UUID,
        team_id: UUID,
        birth_year: int,
        active: bool,
    ) -> dict[str, Any]:
        return await self._request(
            "PUT",
            f"/internal/provisioning/athletes/{athlete_id}",
            api_key=self.provisioning_api_key,
            json={
                "athlete_id": str(athlete_id),
                "team_id": str(team_id),
                "birth_year": birth_year,
                "active": active,
            },
        )


def get_questionnaires_bff_client() -> QuestionnairesBffClient:
    read_secret = settings.QUESTIONNAIRE_BFF_READ_API_KEY
    provisioning_secret = settings.QUESTIONNAIRE_PROVISIONING_API_KEY
    return QuestionnairesBffClient(
        settings.QUESTIONNAIRE_SERVICE_URL,
        read_secret.get_secret_value() if read_secret else None,
        settings.QUESTIONNAIRE_SERVICE_TIMEOUT_SEC,
        (
            provisioning_secret.get_secret_value()
            if provisioning_secret
            else None
        ),
    )
