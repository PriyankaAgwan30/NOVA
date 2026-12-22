
import pytest

from app.services.rag.retriever import SemanticRetriever


class FakeEmbeddingService:
    def __init__(self):
        self.calls = []

    def embed_text(self, text):
        self.calls.append(text)
        return [0.1] * 384


class FakeVectorStore:
    def __init__(self, matches=None, count=1):
        self.matches = matches or []
        self.available_count = count
        self.search_calls = []

    def count_document_chunks(self, document_id):
        return self.available_count

    def search(self, query_embedding, top_k, document_id):
        self.search_calls.append({
            "top_k": top_k,
            "document_id": document_id,
        })
        return self.matches


def make_match(
    chunk_id="chunk-1",
    similarity=0.9,
    document_id="document-1",
    text="NOVA is a local AI assistant.",
):
    return {
        "chunk_id": chunk_id,
        "text": text,
        "similarity": similarity,
        "distance": 1.0 - similarity,
        "metadata": {
            "document_id": document_id,
            "filename": "sample.pdf",
            "page_number": 1,
        },
    }


@pytest.fixture
def services():
    embedding = FakeEmbeddingService()
    vector_store = FakeVectorStore(
        matches=[make_match()]
    )

    retriever = SemanticRetriever(
        embedding_service=embedding,
        vector_store=vector_store,
    )

    return retriever, embedding, vector_store


def test_successful_retrieval(services):
    retriever, embedding, vector_store = services

    result = retriever.retrieve(
        "What is NOVA?",
        "document-1",
    )

    assert result["has_evidence"] is True
    assert result["reason"] is None
    assert result["retrieved_count"] == 1
    assert result["accepted_count"] == 1
    assert len(result["sources"]) == 1
    assert embedding.calls == ["What is NOVA?"]


def test_document_not_indexed(services):
    retriever, embedding, vector_store = services
    vector_store.available_count = 0

    result = retriever.retrieve(
        "What is NOVA?",
        "document-1",
    )

    assert result["has_evidence"] is False
    assert result["reason"] == "document_not_indexed"
    assert result["retrieved_count"] == 0
    assert result["sources"] == []
    assert embedding.calls == []
    assert vector_store.search_calls == []


def test_similarity_threshold_filters_results(services):
    retriever, embedding, vector_store = services

    vector_store.matches = [
        make_match("chunk-1", 0.90),
        make_match("chunk-2", 0.50),
        make_match("chunk-3", 0.20),
    ]

    result = retriever.retrieve(
        "What is NOVA?",
        "document-1",
        min_similarity=0.60,
    )

    assert result["retrieved_count"] == 3
    assert result["accepted_count"] == 1
    assert result["sources"][0]["chunk_id"] == "chunk-1"


def test_insufficient_evidence_when_all_scores_are_low(services):
    retriever, embedding, vector_store = services

    vector_store.matches = [
        make_match("chunk-1", 0.20),
        make_match("chunk-2", 0.30),
    ]

    result = retriever.retrieve(
        "What is NOVA?",
        "document-1",
        min_similarity=0.50,
    )

    assert result["has_evidence"] is False
    assert result["reason"] == "insufficient_evidence"
    assert result["accepted_count"] == 0
    assert result["best_similarity"] is None


def test_question_whitespace_is_normalized(services):
    retriever, embedding, vector_store = services

    result = retriever.retrieve(
        "  What is NOVA?  ",
        "document-1",
    )

    assert result["question"] == "What is NOVA?"
    assert embedding.calls == ["What is NOVA?"]


def test_source_references_are_generated(services):
    retriever, embedding, vector_store = services

    vector_store.matches = [
        make_match("chunk-1", 0.95),
        make_match("chunk-2", 0.85),
    ]

    result = retriever.retrieve(
        "Explain NOVA",
        "document-1",
    )

    assert result["sources"][0]["source_id"] == "S1"
    assert result["sources"][1]["source_id"] == "S2"
    assert result["sources"][0]["page_number"] == 1


def test_context_contains_source_information(services):
    retriever, embedding, vector_store = services

    result = retriever.retrieve(
        "Explain NOVA",
        "document-1",
    )

    assert "[Source S1" in result["context"]
    assert "sample.pdf" in result["context"]
    assert "NOVA is a local AI assistant." in result["context"]


def test_invalid_question_is_rejected(services):
    retriever, embedding, vector_store = services

    with pytest.raises(ValueError, match="cannot be empty"):
        retriever.retrieve("", "document-1")

    with pytest.raises(ValueError, match="cannot be empty"):
        retriever.retrieve("   ", "document-1")

    with pytest.raises(ValueError, match="must be text"):
        retriever.retrieve(None, "document-1")


def test_invalid_document_id_is_rejected(services):
    retriever, embedding, vector_store = services

    with pytest.raises(ValueError, match="Document ID"):
        retriever.retrieve("Question?", "")

    with pytest.raises(ValueError, match="Document ID"):
        retriever.retrieve("Question?", None)


def test_invalid_top_k_is_rejected(services):
    retriever, embedding, vector_store = services

    for value in [0, 11, -1, 1.5, True]:
        with pytest.raises(ValueError, match="top_k"):
            retriever.retrieve(
                "Question?",
                "document-1",
                top_k=value,
            )


def test_invalid_similarity_threshold_is_rejected(services):
    retriever, embedding, vector_store = services

    for value in [-0.1, 1.1, float("nan"), float("inf"), True]:
        with pytest.raises(ValueError, match="threshold"):
            retriever.retrieve(
                "Question?",
                "document-1",
                min_similarity=value,
            )


def test_question_length_limit_is_enforced(services):
    retriever, embedding, vector_store = services

    with pytest.raises(ValueError, match="too long"):
        retriever.retrieve(
            "A" * 1001,
            "document-1",
        )


def test_retrieval_respects_requested_top_k(services):
    retriever, embedding, vector_store = services

    retriever.retrieve(
        "Question?",
        "document-1",
        top_k=7,
    )

    assert vector_store.search_calls[0]["top_k"] == 7
    assert vector_store.search_calls[0]["document_id"] == "document-1"
