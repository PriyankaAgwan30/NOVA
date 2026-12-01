
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class DocumentMetadata(BaseModel):
    """Metadata for a locally stored document."""

    document_id: UUID
    filename: str = Field(min_length=1)
    file_size: int = Field(gt=0)
    total_pages: int = Field(gt=0)
    processed_pages: int = Field(gt=0)
    total_characters: int = Field(gt=0)
    created_at: datetime

    status: Literal[
        "processed",
        "indexed",
        "failed",
    ]


class DocumentUploadResponse(BaseModel):
    """Response returned after successful document upload."""

    success: bool = True
    message: str = "Document uploaded successfully."
    data: DocumentMetadata


class DocumentListResponse(BaseModel):
    """Response containing locally stored documents."""

    success: bool = True
    message: str = "Documents retrieved successfully."
    data: list[DocumentMetadata] = Field(default_factory=list)


class DocumentDetailResponse(BaseModel):
    """Response containing individual document metadata."""

    success: bool = True
    message: str = "Document retrieved successfully."
    data: DocumentMetadata
