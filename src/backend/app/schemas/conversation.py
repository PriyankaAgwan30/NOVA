from uuid import UUID
from typing import Literal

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


class ConversationSaveMessage(BaseModel):
    role: Literal["user", "assistant"]

    content: str = Field(
        min_length=1,
        max_length=100000,
    )

    model: str | None = Field(
        default=None,
        max_length=100,
    )

    @field_validator("content")
    @classmethod
    def validate_content(cls, value):
        if not value.strip():
            raise ValueError("Message cannot be empty.")
        return value


class ConversationSaveRequest(BaseModel):
    conversation_id: UUID

    messages: list[ConversationSaveMessage] = Field(
        min_length=1,
        max_length=500,
    )

    model: str = Field(
        min_length=1,
        max_length=100,
    )

    confirm: Literal[True]

    @field_validator("confirm", mode="before")
    @classmethod
    def validate_explicit_consent(cls, value):
        if value is not True:
            raise ValueError("Explicit saving consent is required.")
        return value

    @field_validator("messages")
    @classmethod
    def validate_messages(cls, messages):
        if len(messages) % 2 != 0:
            raise ValueError(
                "Only completed conversation turns can be saved."
            )

        for index, message in enumerate(messages):
            expected = "user" if index % 2 == 0 else "assistant"

            if message.role != expected:
                raise ValueError("Invalid conversation message order.")

            if message.role == "user" and len(message.content) > 4000:
                raise ValueError("User message exceeds the allowed length.")

        if sum(len(message.content) for message in messages) > 2000000:
            raise ValueError("Conversation exceeds the storage limit.")

        return messages
