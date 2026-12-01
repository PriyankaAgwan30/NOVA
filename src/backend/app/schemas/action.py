
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class ActionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    command: str = Field(
        min_length=1,
        max_length=300,
    )


class ActionConfirmation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action_id: UUID
    approved: bool = Field(strict=True)
