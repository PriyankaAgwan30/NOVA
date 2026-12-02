
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(
        ...,
        min_length=1,
        max_length=4000,
    )


class ChatRequest(BaseModel):
    message: str = Field(
        ...,
        min_length=1,
        max_length=4000,
    )

    model: Optional[str] = Field(
        default=None,
        max_length=100,
    )

    history: list[ChatMessage] = Field(
        default_factory=list,
        max_length=8,
    )

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Message cannot be empty.")

        return value


class ChatResponse(BaseModel):
    success: bool
    response: str
    model: Optional[str] = None

    memories_used: list[dict] = Field(
        default_factory=list,
    )
