"""WhatsApp messages model."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlmodel import Column, DateTime, Field, SQLModel
from sqlalchemy import func


class WhatsAppMessage(SQLModel, table=True):
    """WhatsApp message log for audit and conversation tracking."""

    __tablename__ = "whatsapp_messages"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    tenant_id: UUID = Field(foreign_key="organizations.id", index=True)
    player_id: UUID | None = Field(default=None, foreign_key="players.id", index=True)

    direction: str = Field(max_length=10)  # inbound, outbound
    message_type: str = Field(max_length=20)  # wellness_prompt, wellness_response, alert, report
    phone_number: str = Field(max_length=20, index=True)
    message_content: str | None = Field(default=None)

    # Conversation tracking
    conversation_state: str | None = Field(default=None, max_length=30)

    # WhatsApp platform fields
    whatsapp_message_id: str | None = Field(default=None, max_length=100)
    status: str | None = Field(default=None, max_length=20)  # sent, delivered, read, failed

    created_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), server_default=func.now())
    )
