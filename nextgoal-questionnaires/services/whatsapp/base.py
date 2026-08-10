from dataclasses import dataclass
from typing import Literal, Protocol


@dataclass(frozen=True, slots=True)
class ProviderResult:
    status: Literal["sent", "failed"]
    provider_msg_id: str | None = None
    error_code: str | None = None


class WhatsAppProvider(Protocol):
    name: str

    async def send_template(
        self,
        phone_e164: str,
        template_name: str,
        params: dict[str, str],
    ) -> ProviderResult: ...
