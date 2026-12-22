
import numpy as np
import pytest

from app.services.rag.vector_store import VectorStore


@pytest.fixture
def vector_store(tmp_path):
    return VectorStore(storage_dir=tmp_path / "vectors")


def make_embedding(index=0):
    """Create a deterministic normalized 384-dimensional vector."""
    vector = np.zeros(384, dtype=np.float32)
    vector[index] = 1.0
    return vector.tolist()


def make_chunk(
    chunk_id="chunk-1",
    document_id="document-1",
    text="NOVA is a local AI assistant.",
):
    return {
        "chunk_id": chunk_id,
        "document_id": document_id,
        "filename": "sample.pdf",
        "page_number": 1,
        "chunk_index": 0,
        "character_count": len(text),
        "start_char": 0,
        "end_char": len(text),
        "text": text,
    }


def test_empty_collection_has_zero_chunks(vector_store):
    assert vector_store.count() == 0


def test_add_chunks_successfully(vector_store):
    chunks = [
        make_chunk("chunk-1"),
        make_chunk(
            "chunk-2",
            text="NOVA uses retrieval augmented generation.",
        ),
    ]

    embeddings = [
        make_embedding(0),
        make_embedding(1),
    ]

    count = vector_store.add_chunks(chunks, embeddings)

    assert count == 2
    assert vector_store.count() == 2


def test_search_returns_relevant_chunks(vector_store):
    chunks = [
        make_chunk("chunk-1"),
        make_chunk(
            "chunk-2",
            text="A different passage.",
        ),
    ]

    embeddings = [
        make_embedding(0),
        make_embedding(1),
    ]

    vector_store.add_chunks(chunks, embeddings)

    results = vector_store.search(
        query_embedding=make_embedding(0),
        top_k=2,
    )

    assert len(results) == 2
    assert results[0]["chunk_id"] == "chunk-1"
    assert results[0]["similarity"] == pytest.approx(1.0)
    assert results[0]["text"] == chunks[0]["text"]


def test_search_filters_by_document_id(vector_store):
    chunks = [
        make_chunk(
            "chunk-1",
            document_id="document-1",
        ),
        make_chunk(
            "chunk-2",
            document_id="document-2",
        ),
    ]

    embeddings = [
        make_embedding(0),
        make_embedding(1),
    ]

    vector_store.add_chunks(chunks, embeddings)

    results = vector_store.search(
        query_embedding=make_embedding(0),
        top_k=5,
        document_id="document-2",
    )

    assert len(results) == 1
    assert results[0]["metadata"]["document_id"] == "document-2"


def test_count_document_chunks(vector_store):
    chunks = [
        make_chunk("chunk-1", "document-1"),
        make_chunk("chunk-2", "document-1"),
        make_chunk("chunk-3", "document-2"),
    ]

    embeddings = [
        make_embedding(0),
        make_embedding(1),
        make_embedding(2),
    ]

    vector_store.add_chunks(chunks, embeddings)

    assert vector_store.count_document_chunks("document-1") == 2
    assert vector_store.count_document_chunks("document-2") == 1
    assert vector_store.count_document_chunks("missing") == 0


def test_delete_document_vectors(vector_store):
    chunks = [
        make_chunk("chunk-1", "document-1"),
        make_chunk("chunk-2", "document-1"),
        make_chunk("chunk-3", "document-2"),
    ]

    embeddings = [
        make_embedding(0),
        make_embedding(1),
        make_embedding(2),
    ]

    vector_store.add_chunks(chunks, embeddings)

    deleted = vector_store.delete_document("document-1")

    assert deleted == 2
    assert vector_store.count() == 1
    assert vector_store.count_document_chunks("document-1") == 0


def test_delete_missing_document_returns_zero(vector_store):
    assert vector_store.delete_document("missing") == 0


def test_empty_chunk_list_returns_zero(vector_store):
    assert vector_store.add_chunks([], []) == 0


def test_mismatched_chunk_and_embedding_counts_rejected(vector_store):
    chunks = [make_chunk("chunk-1")]

    with pytest.raises(ValueError, match="counts must match"):
        vector_store.add_chunks(chunks, [])


def test_invalid_embedding_dimension_rejected(vector_store):
    with pytest.raises(ValueError, match="dimensions"):
        vector_store.add_chunks(
            [make_chunk()],
            [[0.1, 0.2, 0.3]],
        )


def test_unnormalized_embedding_rejected(vector_store):
    embedding = [0.0] * 384
    embedding[0] = 2.0

    with pytest.raises(ValueError, match="normalized"):
        vector_store.add_chunks(
            [make_chunk()],
            [embedding],
        )


def test_nan_embedding_rejected(vector_store):
    embedding = make_embedding()
    embedding[0] = float("nan")

    with pytest.raises(ValueError, match="invalid values"):
        vector_store.add_chunks(
            [make_chunk()],
            [embedding],
        )


def test_duplicate_chunk_ids_rejected(vector_store):
    chunks = [
        make_chunk("duplicate"),
        make_chunk("duplicate"),
    ]

    with pytest.raises(ValueError, match="Duplicate"):
        vector_store.add_chunks(
            chunks,
            [
                make_embedding(0),
                make_embedding(1),
            ],
        )


def test_empty_chunk_text_rejected(vector_store):
    with pytest.raises(ValueError, match="cannot be empty"):
        vector_store.add_chunks(
            [make_chunk(text="   ")],
            [make_embedding()],
        )


def test_invalid_top_k_rejected(vector_store):
    with pytest.raises(ValueError, match="top_k"):
        vector_store.search(
            make_embedding(),
            top_k=0,
        )

    with pytest.raises(ValueError, match="top_k"):
        vector_store.search(
            make_embedding(),
            top_k=1.5,
        )


def test_search_with_empty_collection_returns_empty(vector_store):
    results = vector_store.search(
        query_embedding=make_embedding(),
        top_k=3,
    )

    assert results == []


def test_upsert_updates_existing_chunk(vector_store):
    first = make_chunk(text="Original content.")

    vector_store.add_chunks(
        [first],
        [make_embedding(0)],
    )

    updated = make_chunk(text="Updated content.")

    vector_store.add_chunks(
        [updated],
        [make_embedding(1)],
    )

    assert vector_store.count() == 1

    results = vector_store.search(
        make_embedding(1),
        top_k=1,
    )

    assert results[0]["text"] == "Updated content."
