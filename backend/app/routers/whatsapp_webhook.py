"""
WhatsApp Webhook Router

Handles incoming WhatsApp messages and webhook verification.
Documentation: https://developers.facebook.com/docs/whatsapp/cloud-api/webhooks
"""
import logging
from typing import Dict, Any

from fastapi import APIRouter, Request, HTTPException, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.config import settings
from app.models.player import Player
from app.models.whatsapp_message import WhatsAppMessage
from app.integrations.whatsapp.client import WhatsAppClient
from app.integrations.whatsapp.conversation import (
    get_or_create_conversation,
    cleanup_completed_conversations
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/webhooks/whatsapp", tags=["webhooks"])

# In-memory cache for active conversations
# In production, use Redis for distributed caching
active_conversations: Dict[str, Any] = {}


@router.get("/verify")
async def verify_webhook(
    hub_mode: str = Query(..., alias="hub.mode"),
    hub_verify_token: str = Query(..., alias="hub.verify_token"),
    hub_challenge: str = Query(..., alias="hub.challenge")
):
    """
    Verify webhook endpoint.

    WhatsApp will call this endpoint with a verification token.
    This is required during initial webhook setup in Meta Business Manager.

    Args:
        hub_mode: Should be "subscribe"
        hub_verify_token: Verification token (from settings)
        hub_challenge: Challenge string to echo back

    Returns:
        Challenge string if verification succeeds
    """
    logger.info(f"Webhook verification request: mode={hub_mode}")

    if hub_mode == "subscribe" and hub_verify_token == settings.WHATSAPP_VERIFY_TOKEN:
        logger.info("Webhook verification successful")
        return int(hub_challenge)

    logger.warning(f"Webhook verification failed: invalid token")
    raise HTTPException(status_code=403, detail="Verification failed")


@router.post("/message")
async def receive_message(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """
    Receive incoming WhatsApp messages.

    This endpoint is called by WhatsApp when:
    - User sends a message
    - Message status changes (sent, delivered, read)
    - User interacts with buttons/lists

    Args:
        request: FastAPI request with webhook payload
        db: Database session

    Returns:
        200 OK response (required by WhatsApp)
    """
    try:
        body = await request.json()
        logger.debug(f"Received WhatsApp webhook: {body}")

        # Extract message data
        entry = body.get("entry", [{}])[0]
        changes = entry.get("changes", [{}])[0]
        value = changes.get("value", {})

        # Check if this is a message (not status update)
        if "messages" not in value:
            logger.debug("Webhook is not a message, ignoring")
            return {"status": "ok"}

        message = value["messages"][0]
        phone = message["from"]
        text = message.get("text", {}).get("body", "").strip()
        message_id = message["id"]
        message_type = message.get("type", "text")

        # Only handle text messages for now
        if message_type != "text":
            logger.info(f"Ignoring non-text message type: {message_type}")
            return {"status": "ok"}

        logger.info(f"Received message from {phone}: {text}")

        # Find player by phone number
        phone_normalized = WhatsAppClient.normalize_phone(phone)

        result = await db.execute(
            select(Player).where(Player.phone == phone_normalized)
        )
        player = result.scalar_one_or_none()

        if not player:
            logger.warning(f"No player found with phone {phone_normalized}")
            # Send help message
            client = WhatsAppClient()
            if client.is_configured():
                await client.send_message(
                    phone,
                    "❌ Numero di telefono non registrato. Contatta il tuo allenatore."
                )
            return {"status": "ok"}

        # Check if player has opted in to WhatsApp
        if not player.whatsapp_opted_in:
            logger.warning(f"Player {player.id} has not opted in to WhatsApp")
            return {"status": "ok"}

        # Log incoming message
        await _log_whatsapp_message(
            db=db,
            tenant_id=player.organization_id,
            player_id=player.id,
            phone=phone,
            direction="inbound",
            message_type="wellness_response",
            content=text,
            whatsapp_message_id=message_id
        )

        # Get or create conversation
        conversation = await get_or_create_conversation(
            player_id=player.id,
            organization_id=player.organization_id,
            phone=phone,
            db=db,
            conversations_cache=active_conversations
        )

        # Process message through conversation state machine
        response_text, is_complete = await conversation.process_message(text)

        # Send response
        client = WhatsAppClient()
        if client.is_configured():
            await client.send_message(
                phone,
                response_text,
                reply_to=message_id
            )

            # Mark original message as read
            await client.mark_as_read(message_id)

            # Log outbound message
            await _log_whatsapp_message(
                db=db,
                tenant_id=player.organization_id,
                player_id=player.id,
                phone=phone,
                direction="outbound",
                message_type="wellness_prompt" if not is_complete else "confirmation",
                content=response_text,
                conversation_state=conversation.state.value
            )

        # Cleanup completed conversations periodically
        cleanup_completed_conversations(active_conversations)

        return {"status": "ok"}

    except Exception as e:
        logger.error(f"Error processing WhatsApp webhook: {e}", exc_info=True)
        # Always return 200 to WhatsApp to prevent retries
        return {"status": "error", "message": str(e)}


async def _log_whatsapp_message(
    db: AsyncSession,
    tenant_id: str,
    player_id: str,
    phone: str,
    direction: str,
    message_type: str,
    content: str,
    whatsapp_message_id: str = None,
    conversation_state: str = None
) -> None:
    """
    Log WhatsApp message to database.

    Args:
        db: Database session
        tenant_id: Organization ID
        player_id: Player ID
        phone: Phone number
        direction: "inbound" or "outbound"
        message_type: Type of message
        content: Message content
        whatsapp_message_id: WhatsApp message ID
        conversation_state: Current conversation state
    """
    try:
        message = WhatsAppMessage(
            tenant_id=tenant_id,
            player_id=player_id,
            direction=direction,
            message_type=message_type,
            phone_number=phone,
            message_content=content,
            whatsapp_message_id=whatsapp_message_id,
            conversation_state=conversation_state,
            status="sent" if direction == "outbound" else "received"
        )

        db.add(message)
        await db.commit()

    except Exception as e:
        logger.error(f"Failed to log WhatsApp message: {e}")
        await db.rollback()


@router.post("/send-morning-prompt")
async def send_morning_wellness_prompt(
    player_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Send morning wellness check-in prompt to a player.

    This endpoint can be called by a scheduler (cron job) to send
    daily wellness prompts at a specific time (e.g., 8:00 AM).

    Args:
        player_id: Player UUID
        db: Database session

    Returns:
        Success response
    """
    # Get player
    result = await db.execute(
        select(Player).where(Player.id == player_id)
    )
    player = result.scalar_one_or_none()

    if not player:
        raise HTTPException(status_code=404, detail="Player not found")

    if not player.phone or not player.whatsapp_opted_in:
        raise HTTPException(
            status_code=400,
            detail="Player has no phone or has not opted in to WhatsApp"
        )

    # Create conversation and start it
    conversation = await get_or_create_conversation(
        player_id=player.id,
        organization_id=player.organization_id,
        phone=player.phone,
        db=db,
        conversations_cache=active_conversations
    )

    initial_message = await conversation.start()

    # Send message
    client = WhatsAppClient()
    if not client.is_configured():
        raise HTTPException(
            status_code=500,
            detail="WhatsApp client not configured"
        )

    await client.send_message(player.phone, initial_message)

    # Log message
    await _log_whatsapp_message(
        db=db,
        tenant_id=player.organization_id,
        player_id=player.id,
        phone=player.phone,
        direction="outbound",
        message_type="wellness_prompt",
        content=initial_message,
        conversation_state=conversation.state.value
    )

    logger.info(f"Morning wellness prompt sent to player {player_id}")

    return {
        "status": "success",
        "player_id": str(player_id),
        "phone": player.phone,
        "message_sent": True
    }
