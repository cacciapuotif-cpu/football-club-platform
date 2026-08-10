from app.config import Settings
from services.whatsapp.base import WhatsAppProvider
from services.whatsapp.mock import MockProvider
from services.whatsapp.threesixtydialog import ThreeSixtyDialogProvider
from services.whatsapp.twilio import TwilioProvider


def create_whatsapp_provider(settings: Settings) -> WhatsAppProvider:
    provider = settings.whatsapp_provider.strip().lower()
    api_key = (
        settings.whatsapp_api_key.get_secret_value()
        if settings.whatsapp_api_key is not None
        else None
    )
    if provider in {"360dialog", "threesixtydialog"}:
        if not api_key:
            raise ValueError("WHATSAPP_API_KEY is required for 360dialog")
        return ThreeSixtyDialogProvider(
            api_key,
            language=settings.whatsapp_template_language,
        )
    if provider == "twilio":
        if not api_key or not settings.twilio_account_sid or not settings.whatsapp_sender:
            raise ValueError(
                "WHATSAPP_API_KEY, TWILIO_ACCOUNT_SID and WHATSAPP_SENDER "
                "are required for Twilio"
            )
        return TwilioProvider(
            account_sid=settings.twilio_account_sid,
            auth_token=api_key,
            sender=settings.whatsapp_sender,
        )
    if provider == "mock":
        return MockProvider()
    raise ValueError(f"unsupported WHATSAPP_PROVIDER: {provider}")
