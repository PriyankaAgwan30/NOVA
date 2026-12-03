from typing import Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
)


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


class OpenApplicationAction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["open_application"]

    application: Literal[
        "calculator",
        "notes",
        "textedit",
    ]


class SystemInformationAction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["system_information"]

    resource: Literal[
        "battery",
        "memory",
        "cpu",
        "storage",
        "all",
    ]


class OpenFolderAction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["open_folder"]

    location: Literal[
        "desktop",
        "documents",
        "downloads",
        "workspace",
    ]


class CreateFolderAction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["create_folder"]

    location: Literal["workspace"]

    name: str = Field(
        min_length=1,
        max_length=100,
    )


class SearchFilesAction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["search_files"]

    location: Literal["workspace"]

    query: str = Field(
        min_length=1,
        max_length=100,
    )


class MoveFileAction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["move_file"]
    location: Literal["workspace"]

    source: str = Field(
        min_length=1,
        max_length=500,
    )

    destination_folder: str = Field(
        min_length=1,
        max_length=500,
    )
