
import pytest

from app.services.rag.text_chunker import TextChunker


@pytest.fixture
def chunker():
    return TextChunker(
        chunk_size=100,
        chunk_overlap=20,
        min_chunk_size=10,
    )


def test_empty_text_returns_no_chunks(chunker):
    assert chunker.split_text("") == []
    assert chunker.split_text("   ") == []


def test_short_text_returns_one_chunk(chunker):
    text = "This is a short document."

    chunks = chunker.split_text(text)

    assert len(chunks) == 1
    assert chunks[0]["text"] == text
    assert chunks[0]["start_char"] == 0
    assert chunks[0]["end_char"] == len(text)


def test_chunk_offsets_match_original_text(chunker):
    text = "word " * 100

    chunks = chunker.split_text(text)

    assert len(chunks) > 1

    for item in chunks:
        assert item["text"] == text[
            item["start_char"]:item["end_char"]
        ]
        assert item["character_count"] == len(item["text"])


def test_chunks_have_overlapping_content(chunker):
    text = "word " * 100

    chunks = chunker.split_text(text)

    assert len(chunks) > 1

    for previous, current in zip(chunks, chunks[1:]):
        assert current["start_char"] < previous["end_char"]


def test_paragraph_boundary_is_preferred(chunker):
    text = "A" * 55 + "\n\n" + "B" * 100

    chunks = chunker.split_text(text)

    assert len(chunks) > 1
    assert chunks[0]["text"].endswith("\n\n")


def test_sentence_boundary_is_preferred(chunker):
    text = "First sentence. " * 15

    chunks = chunker.split_text(text)

    assert len(chunks) > 1
    assert chunks[0]["text"].rstrip().endswith(".")


def test_token_limit_is_enforced():
    chunker = TextChunker(
        chunk_size=200,
        chunk_overlap=20,
        min_chunk_size=10,
        token_counter=lambda text: len(text.split()),
        max_tokens=8,
    )

    text = " ".join(f"word{i}" for i in range(100))

    chunks = chunker.split_text(text)

    assert len(chunks) > 1

    for item in chunks:
        assert len(item["text"].split()) <= 8


def test_chunk_document_preserves_page_metadata(chunker):
    document_id = "document-123"

    pages = [
        {
            "page_number": 1,
            "text": "Page one content. " * 10,
        },
        {
            "page_number": 2,
            "text": "Page two content. " * 10,
        },
    ]

    chunks = chunker.chunk_document(
        document_id=document_id,
        filename="sample.pdf",
        pages=pages,
    )

    assert chunks

    assert all(
        item["document_id"] == document_id
        for item in chunks
    )

    assert all(
        item["filename"] == "sample.pdf"
        for item in chunks
    )

    assert {item["page_number"] for item in chunks} == {1, 2}

    assert all(
        item["chunk_id"].startswith(document_id)
        for item in chunks
    )


def test_duplicate_page_numbers_are_rejected(chunker):
    pages = [
        {"page_number": 1, "text": "First page"},
        {"page_number": 1, "text": "Duplicate page"},
    ]

    with pytest.raises(ValueError, match="Duplicate page"):
        chunker.chunk_document(
            "document-123",
            "sample.pdf",
            pages,
        )


def test_invalid_page_number_is_rejected(chunker):
    pages = [
        {"page_number": 0, "text": "Invalid page"},
    ]

    with pytest.raises(ValueError, match="Invalid page number"):
        chunker.chunk_document(
            "document-123",
            "sample.pdf",
            pages,
        )


def test_invalid_chunk_configuration_is_rejected():
    with pytest.raises(ValueError):
        TextChunker(chunk_size=0)

    with pytest.raises(ValueError):
        TextChunker(
            chunk_size=100,
            chunk_overlap=100,
        )

    with pytest.raises(ValueError):
        TextChunker(
            chunk_size=100,
            min_chunk_size=101,
        )

    with pytest.raises(ValueError):
        TextChunker(max_tokens=0)
