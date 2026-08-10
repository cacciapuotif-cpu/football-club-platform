from typing import Any

import httpx

from services.whatsapp.base import ProviderResult


class ThreeSixtyDialogProvider:
    name = "360dialog"

    def __init__(
        self,
        api_key: str,
        *,
        language: str = "it",
        base_url: str = "https://waba-v2.360dialog.io",
        timeout_seconds: float = 10.0,
    ) -> None:
        self.api_key = api_key
        self.language = language
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    async def send_template(
        self,
        phone_e164: str,
        template_name: str,
        params: dict[str, str],
    ) -> ProviderResult:
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": phone_e164,
            "type": "template",
            "template": {
                "name": template_name,
                "language": {"code": self.language},
                "components": [
                    {
                        "type": "body",
                        "parameters": [
                            {"type": "text", "text": value}
                            for _, value in sorted(params.items())
                        ],
                    }
                ],
            },
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                response = await client.post(
                    f"{self.base_url}/messages",
                    headers={"D360-API-KEY": self.api_key},
                    json=payload,
                )
        except httpx.HTTPError:
            return ProviderResult(status="failed", error_code="network_error")
        data = _json_object(response)
        if response.is_success:
            messages = data.get("messages")
            message_id = (
                messages[0].get("id")
                if isinstance(messages, list) and messages and isinstance(messages[0], dict)
                else None
            )
            return ProviderResult(status="sent", provider_msg_id=message_id)
        return ProviderResult(
            status="failed",
            error_code=_provider_error_code(data, response.status_code),
        )


def _json_object(response: httpx.Response) -> dict[str, Any]:
    try:
        data = response.json()
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _provider_error_code(data: dict[str, Any], status_code: int) -> str:
    error = data.get("error")
    if isinstance(error, dict) and error.get("code") is not None:
        return str(error["code"])
    return f"http_{status_code}"
