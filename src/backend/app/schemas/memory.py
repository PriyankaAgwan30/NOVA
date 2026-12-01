from typing import Optional

from pydantic import BaseModel, Field


class MemoryCreateRequest(BaseModel):
    text: str = Field(..., min_length=1)
    category: str = "general"
    importance: int = 50
    confidence: float = 0.8
    source: str = "manual"
    profile: bool = False
    sensitive: bool = False
    metadata: Optional[dict] = None


class MemoryUpdateRequest(BaseModel):
    memory_type: Optional[str] = "profile"
    text: Optional[str] = None
    category: Optional[str] = None
    importance: Optional[int] = None
    confidence: Optional[float] = None
    archived: Optional[bool] = None
    pinned: Optional[bool] = None
    sensitive: Optional[bool] = None
    metadata: Optional[dict] = None


class MemorySearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    limit: int = 5


class ForgetMemoriesRequest(BaseModel):
    memory_ids: list[int]
    memory_type: Optional[str] = "profile"


class ClearMemoriesRequest(BaseModel):
    confirm: bool = False
