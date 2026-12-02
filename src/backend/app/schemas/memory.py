from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


MemoryType = Literal["profile", "conversation"]


class MemoryCreateRequest(BaseModel):
    text: str = Field(min_length=1, max_length=800)
    category: str = Field(default="general", max_length=50)
    importance: int = Field(default=50, ge=0, le=100)
    confidence: float = Field(default=0.8, ge=0, le=1)
    source: Literal["manual", "conversation"] = "manual"
    profile: bool = True
    sensitive: bool = False
    metadata: Optional[dict] = None

    @field_validator("text")
    @classmethod
    def validate_text(cls, value):
        if not value.strip():
            raise ValueError("Memory cannot be empty.")
        return value.strip()


class MemoryUpdateRequest(BaseModel):
    memory_type: MemoryType = "profile"
    text: Optional[str] = Field(
        default=None, min_length=1, max_length=800
    )
    category: Optional[str] = Field(
        default=None, max_length=50
    )
    importance: Optional[int] = Field(
        default=None, ge=0, le=100
    )
    confidence: Optional[float] = Field(
        default=None, ge=0, le=1
    )
    archived: Optional[bool] = None
    pinned: Optional[bool] = None
    sensitive: Optional[bool] = None

    @field_validator("text")
    @classmethod
    def validate_text(cls, value):
        if value is not None:
            value = value.strip()
            if not value:
                raise ValueError("Memory cannot be empty.")
        return value


class MemorySearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    limit: int = Field(default=5, ge=1, le=20)


class ForgetMemoriesRequest(BaseModel):
    memory_ids: list[int] = Field(
        min_length=1, max_length=100
    )
    memory_type: MemoryType = "profile"


class ClearMemoriesRequest(BaseModel):
    confirm: bool = False


class MemorySettingsRequest(BaseModel):
    enabled: bool


class MemoryProposalRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
