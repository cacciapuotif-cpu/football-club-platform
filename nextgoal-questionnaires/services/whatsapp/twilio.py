import json
from typing import Any

import httpx

from services.whatsapp.base import ProviderResult


class TwilioProvider:
    name = "twilio"

    def __init__(
        self,
        account_sid: str,
        auth_token: str,
        sender: str,
        *,
        base_url: str = "https://api.twilio.com",
        timeout_seconds: float = 10.0,
    ) -> None:
        self.account_sid = account_sid
        self.auth_token = auth_token
        self.sender = _whatsapp_address(sender)
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    async def send_template(
        self,
        phone_e164: str,
        template_name: str,
        params: dict[str, str],
    ) -> ProviderResult:
        form_data = {
            "To": _whatsapp_address(phone_e164),
            "From": self.sender,
            "ContentSid": template_name,
            "ContentVariables": json.dumps(params, separators=(",", ":")),
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                response = await client.post(
                    f"{self.base_url}/2010-04-01/Accounts/"
                    f"{self.account_sid}/Messages.json",
                    data=form_data,
                    auth=(self.account_sid, self.auth_token),
                )
        except httpx.HTTPError:
            return ProviderResult(status="failed", error_code="network_error")
        data = _json_object(response)
        if response.is_success:
            message_id = data.get("sid")
            return ProviderResult(
                status="sent",
                provider_msg_id=str(message_id) if message_id is not None else None,
            )
        error_code = data.get("code")
        return ProviderResult(
            status="failed",
            error_code=(
                str(error_code) if error_code is not None else f"http_{response.status_code}"
            ),
        )


def _whatsapp_address(phone: str) -> str:
    return phone if phone.startswith("whatsapp:") else f"whatsapp:{phone}"


def _json_object(response: httpx.Response) -> dict[str, Any]:
    try:
        data = response.json()
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}
