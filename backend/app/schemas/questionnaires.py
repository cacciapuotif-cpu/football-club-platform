"""Questionnaire schemas for API request/response validation."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.questionnaires import QuestionnaireArea, InputType


# ============================================
# QUESTIONNAIRE ITEM SCHEMAS
# ============================================


class QuestionnaireItemBase(BaseModel):
    """Base questionnaire item fields."""

    label: str = Field(..., min_length=1, max_length=500)
    code: str = Field(..., min_length=1, max_length=100)
    input_type: InputType
    order_index: int = 0
    help_text: str | None = Field(default=None, max_length=500)
    is_required: bool = True


class QuestionnaireItemCreate(QuestionnaireItemBase):
    """Schema for creating a questionnaire item."""

    pass


class QuestionnaireItemRead(QuestionnaireItemBase):
    """Schema for questionnaire item response."""

    id: UUID
    questionnaire_id: UUID

    class Config:
        from_attributes = True


# ============================================
# QUESTIONNAIRE SCHEMAS
# ============================================


class QuestionnaireBase(BaseModel):
    """Base questionnaire fields."""

    name: str = Field(..., min_length=1, max_length=200)
    description: str | None = None
    area: QuestionnaireArea = QuestionnaireArea.OTHER
    is_active: bool = True


class QuestionnaireCreate(QuestionnaireBase):
    """Schema for creating a questionnaire."""

    items: list[QuestionnaireItemCreate] = []


class QuestionnaireUpdate(BaseModel):
    """Schema for updating a questionnaire."""

    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    area: QuestionnaireArea | None = None
    is_active: bool | None = None


class QuestionnaireRead(QuestionnaireBase):
    """Schema for questionnaire response."""

    id: UUID
    organization_id: UUID
    created_at: datetime
    updated_at: datetime
    items: list[QuestionnaireItemRead] = []

    class Config:
        from_attributes = True


# ============================================
# QUESTIONNAIRE LINK SCHEMAS
# ============================================


class QuestionnaireLinkCreate(BaseModel):
    """Schema for creating a questionnaire link."""

    questionnaire_id: UUID
    player_id: UUID | None = None
    team_id: UUID | None = None
    expires_at: datetime | None = None
    max_uses: int | None = None


class QuestionnaireLinkRead(BaseModel):
    """Schema for questionnaire link response."""

    id: UUID
    questionnaire_id: UUID
    player_id: UUID | None = None
    team_id: UUID | None = None
    token: str
    expires_at: datetime | None = None
    max_uses: int | None = None
    used_count: int
    created_at: datetime

    class Config:
        from_attributes = True


# ============================================
# PUBLIC FORM SCHEMAS (No Auth)
# ============================================


class QuestionnairePublicItemView(BaseModel):
    """Public view of a questionnaire item (for athletes)."""

    id: UUID
    label: str
    code: str
    input_type: InputType
    order_index: int
    help_text: str | None = None
    is_required: bool


class PlayerOption(BaseModel):
    """Player option for team links."""

    id: UUID
    name: str


class QuestionnairePublicView(BaseModel):
    """Public view of a questionnaire (for athletes filling out form)."""

    name: str
    description: str | None = None
    area: QuestionnaireArea
    player_hint: str | None = Field(
        default=None,
        description="Personalized message for the athlete (e.g., 'Ciao Mario, 2 minuti')",
    )
    requires_player_selection: bool = Field(
        default=False,
        description="True if link is for team and player must be selected",
    )
    available_players: list[PlayerOption] = Field(
        default_factory=list,
        description="Available players when link is for team",
    )
    items: list[QuestionnairePublicItemView]


# ============================================
# SUBMIT SCHEMAS
# ============================================


class QuestionnaireAnswerSubmit(BaseModel):
    """Schema for submitting an answer."""

    item_id: UUID
    value_str: str | None = None
    value_num: float | None = None


class QuestionnaireSubmitRequest(BaseModel):
    """Schema for submitting a questionnaire response."""

    player_id: UUID | None = Field(
        default=None,
        description="Player ID (required when link is for team, not specific player)",
    )
    answers: list[QuestionnaireAnswerSubmit]


class QuestionnaireSubmitResponse(BaseModel):
    """Schema for submit response."""

    success: bool
    message: str
    response_id: UUID | None = None


# ============================================
# ANSWER & RESPONSE READ SCHEMAS
# ============================================


class QuestionnaireAnswerRead(BaseModel):
    """Schema for answer response."""

    id: UUID
    response_id: UUID
    item_id: UUID
    value_str: str | None = None
    value_num: float | None = None

    class Config:
        from_attributes = True


class QuestionnaireResponseRead(BaseModel):
    """Schema for response read."""

    id: UUID
    questionnaire_id: UUID
    player_id: UUID
    link_id: UUID | None = None
    submitted_at: datetime
    answers: list[QuestionnaireAnswerRead] = []

    class Config:
        from_attributes = True
