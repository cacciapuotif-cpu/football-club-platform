"""Questionnaire models for psychological and wellness assessments."""

from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Optional
from uuid import UUID, uuid4

from sqlmodel import Column, DateTime, Field, Relationship, SQLModel, Text
from sqlalchemy import func

if TYPE_CHECKING:
    from app.models.player import Player


class QuestionnaireArea(str, Enum):
    """Area of the questionnaire."""

    PSYCHOLOGICAL = "psychological"
    WELLNESS = "wellness"
    LIFESTYLE = "lifestyle"
    NUTRITION = "nutrition"
    RECOVERY = "recovery"
    MOTIVATION = "motivation"
    OTHER = "other"


class InputType(str, Enum):
    """Input type for questionnaire items."""

    SCALE_1_10 = "scale_1_10"
    SCALE_1_5 = "scale_1_5"
    LIKERT_5 = "likert_5"
    BOOLEAN = "boolean"
    TEXT = "text"
    NUMBER = "number"


class Questionnaire(SQLModel, table=True):
    """
    Questionnaire template model.

    Represents a template for collecting data from athletes.
    Typically used for psychological assessments, wellness checks,
    lifestyle questionnaires, etc.
    """

    __tablename__ = "questionnaires"

    id: UUID = Field(default_factory=uuid4, primary_key=True)

    # Multi-tenancy
    organization_id: UUID = Field(foreign_key="organizations.id", index=True)

    # Basic info
    name: str = Field(max_length=200)
    description: str | None = Field(default=None, sa_column=Column(Text))
    area: QuestionnaireArea = Field(default=QuestionnaireArea.OTHER, index=True)

    # Status
    is_active: bool = Field(default=True)

    # Relationships
    items: list["QuestionnaireItem"] = Relationship(
        back_populates="questionnaire",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )
    links: list["QuestionnaireLink"] = Relationship(
        back_populates="questionnaire",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )
    responses: list["QuestionnaireResponse"] = Relationship(
        back_populates="questionnaire",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )

    # Timestamps
    created_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), server_default=func.now())
    )
    updated_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    )

    class Config:
        use_enum_values = True


class QuestionnaireItem(SQLModel, table=True):
    """
    Questionnaire item (question) model.

    Represents a single question within a questionnaire.
    """

    __tablename__ = "questionnaire_items"

    id: UUID = Field(default_factory=uuid4, primary_key=True)

    # Foreign keys
    questionnaire_id: UUID = Field(foreign_key="questionnaires.id", index=True)

    # Question details
    label: str = Field(max_length=500, description="Question text")
    code: str = Field(max_length=100, description="Internal code (e.g., MOOD, STRESS)")
    input_type: InputType = Field(description="Type of input (scale, boolean, text, etc.)")
    order_index: int = Field(default=0, description="Display order")

    # Optional
    help_text: str | None = Field(default=None, max_length=500)
    is_required: bool = Field(default=True)

    # Relationships
    questionnaire: Questionnaire = Relationship(back_populates="items")
    answers: list["QuestionnaireAnswer"] = Relationship(
        back_populates="item",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )

    class Config:
        use_enum_values = True


class QuestionnaireLink(SQLModel, table=True):
    """
    Questionnaire link model.

    Represents a shareable link for athletes to fill out a questionnaire.
    Links can be scoped to a specific player or to all players in a team.
    """

    __tablename__ = "questionnaire_links"

    id: UUID = Field(default_factory=uuid4, primary_key=True)

    # Foreign keys
    questionnaire_id: UUID = Field(foreign_key="questionnaires.id", index=True)

    # Scope (either player_id OR team_id, not both)
    player_id: UUID | None = Field(default=None, foreign_key="players.id", index=True)
    team_id: UUID | None = Field(default=None, foreign_key="teams.id", index=True)

    # Token for public access (no auth required)
    token: str = Field(max_length=255, unique=True, index=True)

    # Expiration & usage limits
    expires_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True))
    )
    max_uses: int | None = Field(default=None, description="Max number of responses (null = unlimited)")
    used_count: int = Field(default=0)

    # Relationships
    questionnaire: Questionnaire = Relationship(back_populates="links")
    responses: list["QuestionnaireResponse"] = Relationship(
        back_populates="link",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )

    # Timestamps
    created_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), server_default=func.now())
    )

    class Config:
        use_enum_values = True


class QuestionnaireResponse(SQLModel, table=True):
    """
    Questionnaire response model.

    Represents a single submission of a questionnaire by an athlete.
    """

    __tablename__ = "questionnaire_responses"

    id: UUID = Field(default_factory=uuid4, primary_key=True)

    # Foreign keys
    questionnaire_id: UUID = Field(foreign_key="questionnaires.id", index=True)
    player_id: UUID = Field(foreign_key="players.id", index=True)
    link_id: UUID | None = Field(default=None, foreign_key="questionnaire_links.id")

    # Timestamps
    submitted_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), server_default=func.now())
    )

    # Relationships
    questionnaire: Questionnaire = Relationship(back_populates="responses")
    link: Optional["QuestionnaireLink"] = Relationship(back_populates="responses")
    answers: list["QuestionnaireAnswer"] = Relationship(
        back_populates="response",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )


class QuestionnaireAnswer(SQLModel, table=True):
    """
    Questionnaire answer model.

    Represents a single answer to a question within a response.
    """

    __tablename__ = "questionnaire_answers"

    id: UUID = Field(default_factory=uuid4, primary_key=True)

    # Foreign keys
    response_id: UUID = Field(foreign_key="questionnaire_responses.id", index=True)
    item_id: UUID = Field(foreign_key="questionnaire_items.id", index=True)

    # Answer values (use appropriate field based on input_type)
    value_str: str | None = Field(default=None, max_length=1000, description="Text answers, likert")
    value_num: float | None = Field(default=None, description="Numeric answers, scales, boolean (0/1)")

    # Relationships
    response: QuestionnaireResponse = Relationship(back_populates="answers")
    item: QuestionnaireItem = Relationship(back_populates="answers")
