
from __future__ import annotations

import io
import json
import math
import re
import statistics
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from pypdf import PdfWriter
from pypdf.generic import (
    DecodedStreamObject,
    DictionaryObject,
    NameObject,
)

from app.services.rag.document_storage import DocumentStorage
from app.services.rag.chunk_storage import ChunkStorage
from app.services.rag.embedding_service import EmbeddingService
from app.services.rag.text_chunker import TextChunker
from app.services.rag.vector_store import VectorStore
from app.services.rag.rag_service import RAGService


ROOT = Path(__file__).resolve().parents[2]
RESULT_DIR = ROOT / "deployment" / "benchmarks" / "results" / "rag"

TARGETS = [2000, 4000, 6000, 7000]
POSITIONS = [
    ("start", 0.02),
    ("25_percent", 0.25),
    ("middle", 0.50),
    ("75_percent", 0.75),
    ("end", 0.95),
]

TOP_K = 5
SEED_TEXT = (
    "The engineering department maintains local software records. "
    "System components are reviewed for reliability, document indexing, "
    "data integrity, retrieval performance, and operational consistency. "
    "Each module follows documented validation procedures. "
)


def make_pdf(text: str) -> io.BytesIO:
    """Create a searchable one-page PDF without external PDF libraries."""

    writer = PdfWriter()
    page = writer.add_blank_page(width=595, height=842)

    font = DictionaryObject({
        NameObject("/Type"): NameObject("/Font"),
        NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica"),
    })

    font_ref = writer._add_object(font)

    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({
            NameObject("/F1"): font_ref,
        }),
    })

    escaped = (
        text.replace("\\", "\\\\")
        .replace("(", "\\(")
        .replace(")", "\\)")
    )

    stream = DecodedStreamObject()
    stream.set_data(
        f"BT /F1 8 Tf 30 800 Td ({escaped}) Tj ET".encode("ascii")
    )
    page[NameObject("/Contents")] = writer._add_object(stream)

    output = io.BytesIO()
    writer.write(output)
    output.seek(0)
    return output


def build_document(
    embedding: EmbeddingService,
    target: int,
    position: float,
    code: str,
) -> tuple[str, str, int]:

    evidence = (
        f"The verified archive reference code is {code}. "
        "This reference belongs to the document indexing validation record."
    )

    filler = SEED_TEXT * max(1, math.ceil(target / 35))

    evidence_tokens = embedding.count_tokens(evidence)
    filler_tokens = embedding.count_tokens(filler)

    while filler_tokens < target + 100:
        filler += SEED_TEXT
        filler_tokens = embedding.count_tokens(filler)

    words = filler.split()
    insert_at = int(len(words) * position)

    text = (
        " ".join(words[:insert_at])
        + " "
        + evidence
        + " "
        + " ".join(words[insert_at:])
    )

    actual_tokens = embedding.count_tokens(text)
    return text, evidence, actual_tokens


def make_source(match: dict) -> dict:
    metadata = match["metadata"]

    return {
        "chunk_id": match["chunk_id"],
        "document_id": metadata["document_id"],
        "filename": metadata.get("filename", ""),
        "page_number": metadata.get("page_number", 1),
        "similarity": match["similarity"],
        "text": match["text"],
    }


def reciprocal_rank(results: list[dict], gold_ids: set[str]) -> float:
    for rank, result in enumerate(results, start=1):
        if result["chunk_id"] in gold_ids:
            return 1.0 / rank
    return 0.0


def main() -> None:
    RESULT_DIR.mkdir(parents=True, exist_ok=True)

    embedding = EmbeddingService()
    chunker = TextChunker(
        chunk_size=800,
        chunk_overlap=150,
        min_chunk_size=50,
        token_counter=embedding.count_tokens,
        max_tokens=min(240, embedding.max_sequence_length),
    )

    reranker = RAGService.__new__(RAGService)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    output_file = RESULT_DIR / f"rag-{timestamp}.jsonl"

    records = []
    print("NOVA long-context RAG benchmark")
    print("Targets:", TARGETS)
    print("Evidence positions:", len(POSITIONS))

    with tempfile.TemporaryDirectory(prefix="nova-rag-benchmark-") as temp:
        base = Path(temp)

        storage = DocumentStorage(base / "documents")
        chunk_storage = ChunkStorage(base / "documents", chunker)
        vector_store = VectorStore(base / "vectors")

        for target in TARGETS:
            for position_name, position in POSITIONS:
                case_id = f"{target}_{position_name}"
                code = f"NOVA-{target}-{position_name.upper()}"

                question = (
                    f"What is the verified archive reference code "
                    f"for the {position_name.replace('_', ' ')} "
                    f"document record?"
                )

                text, evidence, actual_tokens = build_document(
                    embedding, target, position, code
                )

                pdf = make_pdf(text)

                started = time.perf_counter()
                saved = storage.save_document(
                    f"{case_id}.pdf", pdf
                )
                document_id = saved["document_id"]

                chunk_result = chunk_storage.generate_chunks(document_id)
                chunks = chunk_result["chunks"]

                vectors = embedding.embed_texts(
                    [chunk["text"] for chunk in chunks]
                )
                vector_store.add_chunks(chunks, vectors)
                indexing_seconds = time.perf_counter() - started

                gold_ids = {
                    chunk["chunk_id"]
                    for chunk in chunks
                    if code in chunk["text"]
                }

                if not gold_ids:
                    raise RuntimeError(
                        f"Evidence code not found in chunks: {case_id}"
                    )

                query_vector = embedding.embed_text(question)

                retrieval_started = time.perf_counter()
                matches = vector_store.search(
                    query_vector,
                    top_k=TOP_K,
                    document_id=document_id,
                )
                retrieval_seconds = (
                    time.perf_counter() - retrieval_started
                )

                raw_sources = [make_source(item) for item in matches]

                rerank_started = time.perf_counter()
                reranked = reranker.rerank_sources(
                    question, raw_sources
                )
                rerank_seconds = time.perf_counter() - rerank_started

                raw_hit = any(
                    item["chunk_id"] in gold_ids
                    for item in raw_sources
                )
                reranked_hit = any(
                    item["chunk_id"] in gold_ids
                    for item in reranked[:TOP_K]
                )

                record = {
                    "type": "evaluation",
                    "case_id": case_id,
                    "target_tokens": target,
                    "actual_tokens": actual_tokens,
                    "position": position_name,
                    "question": question,
                    "expected_answer": code,
                    "document_id": document_id,
                    "chunk_count": len(chunks),
                    "gold_chunk_ids": sorted(gold_ids),
                    "raw_recall_at_5": int(raw_hit),
                    "raw_mrr": reciprocal_rank(raw_sources, gold_ids),
                    "reranked_recall_at_5": int(reranked_hit),
                    "reranked_mrr": reciprocal_rank(reranked, gold_ids),
                    "retrieval_seconds": retrieval_seconds,
                    "rerank_seconds": rerank_seconds,
                    "indexing_seconds": indexing_seconds,
                    "raw_top5": [
                        {
                            "chunk_id": item["chunk_id"],
                            "similarity": item["similarity"],
                        }
                        for item in raw_sources
                    ],
                    "reranked_top5": [
                        {
                            "chunk_id": item["chunk_id"],
                            "similarity": item["similarity"],
                        }
                        for item in reranked[:TOP_K]
                    ],
                }

                records.append(record)

                print(
                    f"{case_id}: tokens={actual_tokens}, "
                    f"chunks={len(chunks)}, "
                    f"raw_hit={raw_hit}, "
                    f"reranked_hit={reranked_hit}"
                )

        summary = {
            "type": "summary",
            "timestamp": timestamp,
            "cases": len(records),
            "raw_recall_at_5": statistics.mean(
                r["raw_recall_at_5"] for r in records
            ),
            "reranked_recall_at_5": statistics.mean(
                r["reranked_recall_at_5"] for r in records
            ),
            "raw_mrr": statistics.mean(r["raw_mrr"] for r in records),
            "reranked_mrr": statistics.mean(
                r["reranked_mrr"] for r in records
            ),
            "mean_retrieval_seconds": statistics.mean(
                r["retrieval_seconds"] for r in records
            ),
            "mean_rerank_seconds": statistics.mean(
                r["rerank_seconds"] for r in records
            ),
            "mean_indexing_seconds": statistics.mean(
                r["indexing_seconds"] for r in records
            ),
        }

        with output_file.open("w", encoding="utf-8") as handle:
            for record in records:
                handle.write(json.dumps(record) + "\n")
            handle.write(json.dumps(summary) + "\n")

    print("\nSUMMARY")
    print(json.dumps(summary, indent=2))
    print("\nResults saved:", output_file)


if __name__ == "__main__":
    main()
