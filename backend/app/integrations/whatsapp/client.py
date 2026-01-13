"""
WhatsApp Cloud API Client

Documentation: https://developers.facebook.com/docs/whatsapp/cloud-api
"""
import logging
from typing import Optional, Dict, Any

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class WhatsAppClient:
    """
    Client for WhatsApp Cloud API.

    Handles sending messages, templates, and media via WhatsApp Business Platform.
    """

    BASE_URL = "https://graph.facebook.com/v18.0"

    def __init__(
        self,
        phone_number_id: Optional[str] = None,
        access_token: Optional[str] = None
    ):
        """
        Initialize WhatsApp client.

        Args:
            phone_number_id: WhatsApp Business Phone Number ID
            access_token: WhatsApp Business API Access Token
        """
        self.phone_number_id = phone_number_id or settings.WHATSAPP_PHONE_NUMBER_ID
        self.access_token = access_token or settings.WHATSAPP_ACCESS_TOKEN

        if not self.phone_number_id or not self.access_token:
            logger.warning(
                "WhatsApp credentials not configured. "
                "Set WHATSAPP_PHONE_NUMBER_ID and WHATSAPP_ACCESS_TOKEN in .env"
            )

    async def send_message(
        self,
        to: str,
        message: str,
        reply_to: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Send a text message.

        Args:
            to: Recipient phone number (international format, e.g., "393331234567")
            message: Message text (max 4096 characters)
            reply_to: Optional message ID to reply to

        Returns:
            API response dict with message ID and status

        Raises:
            httpx.HTTPError: If request fails
        """
        url = f"{self.BASE_URL}/{self.phone_number_id}/messages"

        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "text",
            "text": {"body": message}
        }

        if reply_to:
            payload["context"] = {"message_id": reply_to}

        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }

        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()

                logger.info(f"WhatsApp message sent to {to}: {data}")
                return data

            except httpx.HTTPError as e:
                logger.error(f"Failed to send WhatsApp message to {to}: {e}")
                raise

    async def send_template(
        self,
        to: str,
        template_name: str,
        language: str = "it",
        components: Optional[list] = None
    ) -> Dict[str, Any]:
        """
        Send a message using a pre-approved template.

        Templates must be created and approved in the WhatsApp Business Manager.

        Args:
            to: Recipient phone number
            template_name: Name of the approved template
            language: Language code (default: "it" for Italian)
            components: Optional template components (buttons, headers, etc.)

        Returns:
            API response dict
        """
        url = f"{self.BASE_URL}/{self.phone_number_id}/messages"

        payload = {
            "messaging_product": "whatsapp",
            "to": to,
            "type": "template",
            "template": {
                "name": template_name,
                "language": {"code": language}
            }
        }

        if components:
            payload["template"]["components"] = components

        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }

        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()

                logger.info(f"WhatsApp template '{template_name}' sent to {to}")
                return data

            except httpx.HTTPError as e:
                logger.error(f"Failed to send template to {to}: {e}")
                raise

    async def mark_as_read(self, message_id: str) -> Dict[str, Any]:
        """
        Mark a message as read.

        Args:
            message_id: WhatsApp message ID

        Returns:
            API response dict
        """
        url = f"{self.BASE_URL}/{self.phone_number_id}/messages"

        payload = {
            "messaging_product": "whatsapp",
            "status": "read",
            "message_id": message_id
        }

        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            return response.json()

    @staticmethod
    def normalize_phone(phone: str) -> str:
        """
        Normalize phone number to international format.

        Args:
            phone: Phone number (various formats)

        Returns:
            Normalized phone number (e.g., "393331234567")

        Examples:
            "+39 333 1234567" -> "393331234567"
            "333 1234567" -> "393331234567" (assumes IT)
            "00393331234567" -> "393331234567"
        """
        # Remove all non-digit characters
        phone = ''.join(filter(str.isdigit, phone))

        # Remove leading zeros
        phone = phone.lstrip('0')

        # If doesn't start with country code, assume Italy (+39)
        if not phone.startswith('39'):
            phone = '39' + phone

        return phone

    def is_configured(self) -> bool:
        """Check if WhatsApp client is properly configured."""
        return bool(self.phone_number_id and self.access_token)
