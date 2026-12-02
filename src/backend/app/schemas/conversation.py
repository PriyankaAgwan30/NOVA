from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class ConversationTurnRequest(BaseModel):
    conversation_id: UUID | None = None

    user_message: str = Field(
        min_length=1,
        max_length=4000,
    )

    assistant_message: str = Field(
        min_length=1,
        max_length=100000,
    )

    model: str = Field(
        min_length=1,
        max_length=100,
    )


class ConversationRenameRequest(BaseModel):
    title: str = Field(
        min_length=1,
        max_length=120,
    )

    @field_validator("title")
    @classmethod
    def validate_title(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("Title cannot be empty.")

        return value


class ConversationSettingsRequest(BaseModel):
    enabled: bool


class ConversationClearRequest(BaseModel):
    confirm: bool = False
