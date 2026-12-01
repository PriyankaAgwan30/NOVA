
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class RAGRequest(BaseModel):
    document_id: UUID
    question: str = Field(min_length=1, max_length=1000)

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Question cannot be empty.")

        return value


class RAGSource(BaseModel):
    source_id: str
    chunk_id: str
    document_id: UUID
    filename: str
    page_number: int = Field(gt=0)
    similarity: float = Field(ge=-1, le=1)
    text: str


class RAGResponse(BaseModel):
    success: bool = True
    document_id: UUID
    question: str
    answer: str
    model: str
    has_evidence: bool
    reason: str | None = None
    sources: list[RAGSource] = Field(default_factory=list)
    retrieval_time_ms: float = Field(ge=0)
    generation_time_ms: float = Field(ge=0)
