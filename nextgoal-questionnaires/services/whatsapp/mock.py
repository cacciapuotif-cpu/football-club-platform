from collections import deque
from dataclasses import dataclass

from services.whatsapp.base import ProviderResult


@dataclass(frozen=True, slots=True)
class TemplateCall:
    phone_e164: str
    template_name: str
    params: dict[str, str]


class MockProvider:
    name = "mock"

    def __init__(self, results: list[ProviderResult] | None = None) -> None:
        self.calls: list[TemplateCall] = []
        self._results = deque(results or [])

    async def send_template(
        self,
        phone_e164: str,
        template_name: str,
        params: dict[str, str],
    ) -> ProviderResult:
        self.calls.append(
            TemplateCall(
                phone_e164=phone_e164,
                template_name=template_name,
                params=dict(params),
            )
        )
        if self._results:
            return self._results.popleft()
        return ProviderResult(
            status="sent",
            provider_msg_id=f"mock-{len(self.calls)}",
        )
