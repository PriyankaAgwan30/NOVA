
import pytest

from app.services.rag.rag_service import RAGService


DOCUMENT_ID = "test-document-001"


def make_source(
    text="The project uses Python.",
    similarity=0.9,
    source_id="S1",
    page_number=1,
):
    return {
        "text": text,
        "similarity": similarity,
        "source_id": source_id,
        "page_number": page_number,
    }


class FakeRetriever:

    def __init__(self, sources=None, question="What language is used?"):
        self.sources = sources or []
        self.question = question
        self.calls = []

    def retrieve(self, question, document_id, top_k):
        self.calls.append((question, document_id, top_k))

        return {
            "question": self.question,
            "sources": self.sources,
            "reason": None if self.sources else "document_not_indexed",
        }


class FakeLLM:

    def __init__(self, responses=None):
        self.responses = list(responses or [])
        self.calls = []

    async def chat_response(self, messages, model=None):
        self.calls.append({
            "messages": messages,
            "model": model,
        })

        if not self.responses:
            raise RuntimeError("No fake response configured")

        response = self.responses.pop(0)

        if isinstance(response, Exception):
            raise response

        return response


def make_service(sources=None, responses=None, question="What language is used?"):
    retriever = FakeRetriever(
        sources=sources,
        question=question,
    )
    llm = FakeLLM(responses)

    service = RAGService(
        retriever=retriever,
        llm_service=llm,
    )

    return service, retriever, llm


# --------------------------------------------------
# Keyword extraction
# --------------------------------------------------

def test_extract_keywords_removes_stop_words():
    service, _, _ = make_service()

    result = service.extract_keywords(
        "What is the NOVA project using Python and SQLite?"
    )

    assert result == {"project", "using", "python", "sqlite"}


def test_extract_keywords_removes_short_words():
    service, _, _ = make_service()

    result = service.extract_keywords("AI is a tool for ML")

    assert result == {"tool"}


def test_extract_keywords_handles_punctuation_and_case():
    service, _, _ = make_service()

    result = service.extract_keywords("Python, PYTHON! SQLite.")

    assert result == {"python", "sqlite"}


# --------------------------------------------------
# Source reranking
# --------------------------------------------------

def test_rerank_sources_prioritizes_keyword_overlap():
    service, _, _ = make_service()

    sources = [
        make_source(
            "The system uses Java.",
            similarity=0.90,
        ),
        make_source(
            "The system uses Python.",
            similarity=0.80,
        ),
    ]

    result = service.rerank_sources(
        "Which language uses Python?",
        sources,
    )

    assert result[0]["text"] == "The system uses Python."
    assert result[0]["source_id"] == "S1"


def test_rerank_sources_limits_context_to_four():
    service, _, _ = make_service()

    sources = [
        make_source(f"Python project detail {i}", 0.9 - i * 0.01)
        for i in range(6)
    ]

    result = service.rerank_sources(
        "What is the Python project?",
        sources,
    )

    assert len(result) == 4


def test_rerank_sources_reassigns_source_ids():
    service, _, _ = make_service()

    sources = [
        make_source("Python information", 0.9, "OLD1"),
        make_source("SQLite information", 0.8, "OLD2"),
    ]

    result = service.rerank_sources(
        "What is Python and SQLite?",
        sources,
    )

    assert [item["source_id"] for item in result] == ["S1", "S2"]


def test_rerank_sources_handles_empty_list():
    service, _, _ = make_service()

    assert service.rerank_sources("What is Python?", []) == []


# --------------------------------------------------
# Prompt construction
# --------------------------------------------------

def test_build_messages_contains_question_and_sources():
    service, _, _ = make_service()

    sources = [make_source("Python is used by NOVA.")]

    messages = service.build_messages(
        "What language does NOVA use?",
        sources,
    )

    assert len(messages) == 2
    assert messages[0]["role"] == "system"
    assert messages[1]["role"] == "user"
    assert "Python is used by NOVA." in messages[1]["content"]
    assert "What language does NOVA use?" in messages[1]["content"]
    assert "[S1]" in messages[1]["content"]


def test_build_messages_retry_adds_citation_instruction():
    service, _, _ = make_service()

    messages = service.build_messages(
        "What is Python?",
        [make_source()],
        retry=True,
    )

    assert "at least one valid source citation" in messages[1]["content"]


def test_build_messages_normal_prompt_has_no_retry_instruction():
    service, _, _ = make_service()

    messages = service.build_messages(
        "What is Python?",
        [make_source()],
        retry=False,
    )

    assert "at least one valid source citation" not in messages[1]["content"]


# --------------------------------------------------
# Insufficient evidence
# --------------------------------------------------

@pytest.mark.parametrize(
    "answer",
    [
        "",
        "   ",
        "INSUFFICIENT_EVIDENCE",
        "insufficient evidence",
        "Insufficient information.",
        "not enough information!",
    ],
)
def test_is_insufficient_detects_missing_evidence(answer):
    service, _, _ = make_service()

    assert service.is_insufficient(answer) is True


def test_is_insufficient_accepts_normal_answer():
    service, _, _ = make_service()

    assert service.is_insufficient("Python is used. [S1]") is False


# --------------------------------------------------
# Citation validation
# --------------------------------------------------

def test_validate_citations_accepts_valid_citation():
    service, _, _ = make_service()

    sources = [
        make_source(source_id="S1"),
        make_source("SQLite is used.", source_id="S2"),
    ]

    result = service.validate_citations(
        "NOVA uses Python. [S1]",
        sources,
    )

    assert len(result) == 1
    assert result[0]["source_id"] == "S1"


def test_validate_citations_accepts_multiple_valid_citations():
    service, _, _ = make_service()

    sources = [
        make_source(source_id="S1"),
        make_source("SQLite is used.", source_id="S2"),
    ]

    result = service.validate_citations(
        "NOVA uses Python and SQLite. [S1] [S2]",
        sources,
    )

    assert {item["source_id"] for item in result} == {"S1", "S2"}


def test_validate_citations_rejects_missing_citation():
    service, _, _ = make_service()

    result = service.validate_citations(
        "NOVA uses Python.",
        [make_source()],
    )

    assert result == []


def test_validate_citations_rejects_unknown_citation():
    service, _, _ = make_service()

    result = service.validate_citations(
        "NOVA uses Python. [S9]",
        [make_source(source_id="S1")],
    )

    assert result == []


def test_validate_citations_rejects_mixed_valid_and_invalid_ids():
    service, _, _ = make_service()

    sources = [
        make_source(source_id="S1"),
        make_source("SQLite is used.", source_id="S2"),
    ]

    result = service.validate_citations(
        "NOVA uses Python. [S1] [S9]",
        sources,
    )

    assert result == []


# --------------------------------------------------
# Exact identifier extraction
# --------------------------------------------------

def test_extract_exact_answer_extracts_project_code():
    service, _, _ = make_service()

    sources = [
        make_source(
            "Project code: NOVA-316",
        )
    ]

    result = service.extract_exact_answer(
        "What is the project code?",
        sources,
    )

    assert result is not None
    assert result["answer"] == "The project code is NOVA-316. [S1]"


def test_extract_exact_answer_returns_none_without_supported_field():
    service, _, _ = make_service()

    result = service.extract_exact_answer(
        "What is the project name?",
        [make_source("Project name: NOVA")],
    )

    assert result is None


def test_extract_exact_answer_rejects_conflicting_values():
    service, _, _ = make_service()

    sources = [
        make_source("Project code: NOVA-316", source_id="S1"),
        make_source("Project code: NOVA-219", source_id="S2"),
    ]

    result = service.extract_exact_answer(
        "What is the project code?",
        sources,
    )

    assert result is None


def test_extract_exact_answer_returns_none_when_question_format_differs():
    service, _, _ = make_service()

    result = service.extract_exact_answer(
        "Tell me the project code",
        [make_source("Project code: NOVA-316")],
    )

    assert result is None


# --------------------------------------------------
# Asynchronous answer generation
# --------------------------------------------------

@pytest.mark.anyio
async def test_answer_returns_insufficient_when_no_sources_exist():
    service, retriever, llm = make_service()

    result = await service.answer(
        "What is Python?",
        DOCUMENT_ID,
    )

    assert result["success"] is True
    assert result["has_evidence"] is False
    assert result["answer"] == service.INSUFFICIENT_ANSWER
    assert result["reason"] == "document_not_indexed"
    assert llm.calls == []
    assert retriever.calls[0][1] == DOCUMENT_ID


@pytest.mark.anyio
async def test_answer_returns_exact_identifier_without_llm():
    sources = [
        make_source(
            "Project code: NOVA-316",
        )
    ]

    service, _, llm = make_service(
        sources=sources,
        question="What is the project code?",
    )

    result = await service.answer(
        "What is the project code?",
        DOCUMENT_ID,
    )

    assert result["has_evidence"] is True
    assert result["answer"] == "The project code is NOVA-316. [S1]"
    assert result["reason"] is None
    assert len(llm.calls) == 0


@pytest.mark.anyio
async def test_answer_accepts_valid_generated_response():
    sources = [
        make_source("NOVA uses Python for its backend.")
    ]

    service, _, llm = make_service(
        sources=sources,
        responses=["NOVA uses Python. [S1]"],
    )

    result = await service.answer(
        "Which language does NOVA use?",
        DOCUMENT_ID,
    )

    assert result["has_evidence"] is True
    assert result["answer"] == "NOVA uses Python. [S1]"
    assert result["reason"] is None
    assert len(llm.calls) == 1
    assert llm.calls[0]["model"] == service.model


@pytest.mark.anyio
async def test_answer_retries_after_missing_citation():
    sources = [
        make_source("NOVA uses Python.")
    ]

    service, _, llm = make_service(
        sources=sources,
        responses=[
            "NOVA uses Python.",
            "NOVA uses Python. [S1]",
        ],
    )

    result = await service.answer(
        "Which language does NOVA use?",
        DOCUMENT_ID,
    )

    assert result["has_evidence"] is True
    assert result["answer"] == "NOVA uses Python. [S1]"
    assert len(llm.calls) == 2

    first_prompt = llm.calls[0]["messages"][1]["content"]
    second_prompt = llm.calls[1]["messages"][1]["content"]

    assert "at least one valid source citation" not in first_prompt
    assert "at least one valid source citation" in second_prompt


@pytest.mark.anyio
async def test_answer_rejects_json_and_retries():
    sources = [
        make_source("NOVA uses Python.")
    ]

    service, _, llm = make_service(
        sources=sources,
        responses=[
            '{"answer": "Python", "source": "S1"}',
            "NOVA uses Python. [S1]",
        ],
    )

    result = await service.answer(
        "Which language does NOVA use?",
        DOCUMENT_ID,
    )

    assert result["has_evidence"] is True
    assert result["answer"] == "NOVA uses Python. [S1]"
    assert len(llm.calls) == 2


@pytest.mark.anyio
async def test_answer_returns_insufficient_after_both_attempts_fail():
    sources = [
        make_source("NOVA uses Python.")
    ]

    service, _, llm = make_service(
        sources=sources,
        responses=[
            "INSUFFICIENT_EVIDENCE",
            "INSUFFICIENT_EVIDENCE",
        ],
    )

    result = await service.answer(
        "Which language does NOVA use?",
        DOCUMENT_ID,
    )

    assert result["has_evidence"] is False
    assert result["answer"] == service.INSUFFICIENT_ANSWER
    assert result["reason"] == "insufficient_evidence"
    assert len(llm.calls) == 2


@pytest.mark.anyio
async def test_answer_returns_invalid_citations_after_both_attempts_fail():
    sources = [
        make_source("NOVA uses Python.")
    ]

    service, _, llm = make_service(
        sources=sources,
        responses=[
            "NOVA uses Python. [S9]",
            "NOVA uses Python. [S8]",
        ],
    )

    result = await service.answer(
        "Which language does NOVA use?",
        DOCUMENT_ID,
    )

    assert result["has_evidence"] is False
    assert result["reason"] == "invalid_citations"
    assert len(llm.calls) == 2


@pytest.mark.anyio
async def test_answer_returns_invalid_format_after_both_attempts_fail():
    sources = [
        make_source("NOVA uses Python.")
    ]

    service, _, llm = make_service(
        sources=sources,
        responses=[
            '{"answer": "Python"}',
            '{"answer": "Python"}',
        ],
    )

    result = await service.answer(
        "Which language does NOVA use?",
        DOCUMENT_ID,
    )

    assert result["has_evidence"] is False
    assert result["reason"] == "invalid_answer_format"
    assert len(llm.calls) == 2


@pytest.mark.anyio
async def test_answer_records_timing_information():
    sources = [
        make_source("NOVA uses Python.")
    ]

    service, _, _ = make_service(
        sources=sources,
        responses=["NOVA uses Python. [S1]"],
    )

    result = await service.answer(
        "Which language does NOVA use?",
        DOCUMENT_ID,
    )

    assert result["retrieval_time_ms"] >= 0
    assert result["generation_time_ms"] >= 0
