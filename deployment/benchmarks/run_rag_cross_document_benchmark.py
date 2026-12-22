
from __future__ import annotations

import io
import json
import math
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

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
RESULT_DIR = ROOT / "deployment/benchmarks/results/rag"

TARGETS = [2000, 4000, 6000, 7000]
POSITIONS = [
    ("start", 0.02),
    ("25_percent", 0.25),
    ("middle", 0.50),
    ("75_percent", 0.75),
    ("end", 0.95),
]

TOP_K = 5

# Varied technical paragraphs instead of repeated filler.
TOPICS = [
    "The network operations team audits encrypted communication channels and packet delivery reliability.",
    "Database administrators monitor transaction consistency, indexing performance, and recovery procedures.",
    "The application security group reviews authentication controls, access permissions, and audit records.",
    "The storage team evaluates file integrity, backup schedules, and document retention policies.",
    "The infrastructure team measures processor utilization, memory allocation, and service availability.",
    "Software quality engineers maintain regression tests, defect reports, and release validation records.",
    "The engineering laboratory documents hardware diagnostics, firmware compatibility, and device calibration.",
    "The information retrieval team evaluates semantic search, embedding quality, and ranked document results.",
    "The compliance department maintains access histories, retention schedules, and policy verification reports.",
    "The deployment team reviews package versions, configuration settings, and installation procedures.",
]

EVIDENCE_FACTS = [
    ("archive", "archive reference", "NOVA-731"),
    ("network", "network validation", "NOVA-284"),
    ("database", "database migration", "NOVA-916"),
    ("security", "security audit", "NOVA-452"),
    ("storage", "storage integrity", "NOVA-638"),
    ("software", "software release", "NOVA-175"),
    ("hardware", "hardware calibration", "NOVA-823"),
    ("retrieval", "retrieval evaluation", "NOVA-394"),
    ("compliance", "compliance review", "NOVA-567"),
    ("deployment", "deployment verification", "NOVA-219"),
    ("backup", "backup verification", "NOVA-845"),
    ("access", "access control", "NOVA-362"),
    ("performance", "performance assessment", "NOVA-708"),
    ("recovery", "recovery procedure", "NOVA-491"),
    ("authentication", "authentication review", "NOVA-653"),
    ("indexing", "indexing validation", "NOVA-927"),
    ("firmware", "firmware compatibility", "NOVA-316"),
    ("retention", "retention policy", "NOVA-584"),
    ("diagnostics", "diagnostic inspection", "NOVA-762"),
    ("configuration", "configuration approval", "NOVA-138"),
]


def make_pdf(text: str) -> io.BytesIO:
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
    topic: str,
    description: str,
    code: str,
) -> tuple[str, int]:

    evidence = (
        f"The verified {description} reference code is {code}. "
        f"This code identifies the approved {topic} record."
    )

    paragraphs = []
    tokens = 0
    index = 0

    while tokens < target + 100:
        paragraph = TOPICS[index % len(TOPICS)]
        paragraphs.append(paragraph)
        tokens = embedding.count_tokens(" ".join(paragraphs))
        index += 1

    words = " ".join(paragraphs).split()
    insert_at = int(len(words) * position)

    text = (
        " ".join(words[:insert_at])
        + " "
        + evidence
        + " "
        + " ".join(words[insert_at:])
    )

    return text, embedding.count_tokens(text)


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


def first_gold_rank(results: list[dict], gold_ids: set[str]):
    for rank, item in enumerate(results, start=1):
        if item["chunk_id"] in gold_ids:
            return rank
    return None


def multi_query_retrieve(
    question: str,
    description: str,
    embedding,
    vector_store,
    top_k: int = 10,
) -> list[dict]:
    """Merge multiple retrieval rankings using RRF."""

    queries = [
        question,
        f"Which identifier corresponds to the approved {description} record?",
        f"What code identifies the approved {description} record?",
    ]

    rrf_scores = {}
    source_lookup = {}
    rrf_constant = 60

    for query in queries:
        query_vector = embedding.embed_text(query)
        matches = vector_store.search(
            query_vector,
            top_k=top_k,
        )

        for rank, match in enumerate(matches, start=1):
            chunk_id = match["chunk_id"]

            rrf_scores[chunk_id] = (
                rrf_scores.get(chunk_id, 0.0)
                + 1.0 / (rrf_constant + rank)
            )

            if chunk_id not in source_lookup:
                source_lookup[chunk_id] = match

    ranked_ids = sorted(
        rrf_scores,
        key=lambda chunk_id: rrf_scores[chunk_id],
        reverse=True,
    )

    results = []

    for chunk_id in ranked_ids:
        item = dict(source_lookup[chunk_id])
        item["rrf_score"] = rrf_scores[chunk_id]
        results.append(item)

    return results


def reciprocal_rank(results: list[dict], gold_ids: set[str]) -> float:
    rank = first_gold_rank(results, gold_ids)
    return 0.0 if rank is None else 1.0 / rank


def main():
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


    def experimental_rerank(question, sources, similarity_weight, keyword_weight):
        keywords = reranker.extract_keywords(question)
        ranked = []

        for source in sources:
            source_words = reranker.extract_keywords(source["text"])

            overlap = (
                len(keywords & source_words)
                / max(len(keywords), 1)
            )

            score = (
                similarity_weight * source["similarity"]
                + keyword_weight * overlap
            )

            ranked.append((score, source))

        ranked.sort(key=lambda item: item[0], reverse=True)

        return [source for _, source in ranked[:4]]


    def idf_experimental_rerank(
        question,
        sources,
        similarity_weight=0.75,
        keyword_weight=0.25,
    ):
        keywords = reranker.extract_keywords(question)

        document_frequency = {
            keyword: sum(
                keyword in reranker.extract_keywords(source["text"])
                for source in sources
            )
            for keyword in keywords
        }

        idf_weights = {
            keyword: math.log(
                (len(sources) + 1) / (frequency + 1)
            ) + 1
            for keyword, frequency in document_frequency.items()
        }

        total_weight = sum(idf_weights.values()) or 1

        ranked = []

        for source in sources:
            source_words = reranker.extract_keywords(source["text"])

            weighted_overlap = sum(
                weight
                for keyword, weight in idf_weights.items()
                if keyword in source_words
            ) / total_weight

            score = (
                similarity_weight * source["similarity"]
                + keyword_weight * weighted_overlap
            )

            ranked.append((score, source))

        ranked.sort(
            key=lambda item: item[0],
            reverse=True,
        )

        return [source for _, source in ranked[:4]]


    def discriminative_experimental_rerank(
        question,
        sources,
        similarity_weight=0.75,
        keyword_weight=0.15,
        phrase_weight=0.10,
    ):
        import re
        import math

        query_terms = [
            word
            for word in re.findall(r"[a-z0-9]+", question.lower())
            if len(word) > 2 and word not in reranker.STOP_WORDS
        ]

        unique_terms = set(query_terms)
        total_sources = len(sources)

        document_frequency = {
            term: sum(
                term in set(
                    re.findall(r"[a-z0-9]+", source["text"].lower())
                )
                for source in sources
            )
            for term in unique_terms
        }

        idf = {
            term: math.log(
                (total_sources + 1) / (frequency + 1)
            ) + 1
            for term, frequency in document_frequency.items()
        }

        total_weight = sum(idf.values()) or 1

        ranked = []

        for source in sources:
            text_terms = re.findall(
                r"[a-z0-9]+",
                source["text"].lower(),
            )

            source_words = set(text_terms)

            weighted_overlap = sum(
                idf[term]
                for term in unique_terms
                if term in source_words
            ) / total_weight

            phrase_score = 0.0

            if query_terms:
                for start in range(len(text_terms)):
                    if text_terms[start] != query_terms[0]:
                        continue

                    position = start

                    for term in query_terms[1:]:
                        try:
                            position = text_terms.index(
                                term,
                                position + 1,
                            )
                        except ValueError:
                            break
                    else:
                        extra_words = (
                            position - start + 1 - len(query_terms)
                        )

                        phrase_score = max(
                            phrase_score,
                            1.0 / (1.0 + extra_words),
                        )

            score = (
                similarity_weight * source["similarity"]
                + keyword_weight * weighted_overlap
                + phrase_weight * phrase_score
            )

            ranked.append((score, source))

        ranked.sort(
            key=lambda item: item[0],
            reverse=True,
        )

        return [source for _, source in ranked[:4]]

    def sentence_experimental_rerank(
        question,
        sources,
        similarity_weight=0.70,
        sentence_weight=0.30,
    ):
        import re

        query_terms = {
            word
            for word in re.findall(
                r"[a-z0-9]+",
                question.lower(),
            )
            if len(word) > 2
            and word not in reranker.STOP_WORDS
        }

        ranked = []

        for source in sources:
            sentences = re.split(
                r"(?<=[.!?])\s+",
                source["text"],
            )

            best_sentence_score = 0.0

            for sentence in sentences:
                sentence_terms = {
                    word
                    for word in re.findall(
                        r"[a-z0-9]+",
                        sentence.lower(),
                    )
                    if len(word) > 2
                    and word not in reranker.STOP_WORDS
                }

                if not query_terms:
                    continue

                overlap = (
                    len(query_terms & sentence_terms)
                    / len(query_terms)
                )

                best_sentence_score = max(
                    best_sentence_score,
                    overlap,
                )

            score = (
                similarity_weight * source["similarity"]
                + sentence_weight * best_sentence_score
            )

            ranked.append((score, source))

        ranked.sort(
            key=lambda item: item[0],
            reverse=True,
        )

        return [source for _, source in ranked[:4]]

    def phrase_experimental_rerank(
        question,
        sources,
        similarity_weight=0.75,
        keyword_weight=0.10,
        phrase_weight=0.15,
    ):
        import re

        query_terms = [
            word
            for word in re.findall(r"[a-z0-9]+", question.lower())
            if len(word) > 2 and word not in reranker.STOP_WORDS
        ]

        ranked = []

        for source in sources:
            text_terms = re.findall(
                r"[a-z0-9]+",
                source["text"].lower(),
            )

            source_words = set(text_terms)

            overlap = (
                len(set(query_terms) & source_words)
                / max(len(set(query_terms)), 1)
            )

            phrase_score = 0.0

            if query_terms:
                for start in range(len(text_terms)):
                    if text_terms[start] != query_terms[0]:
                        continue

                    position = start

                    for term in query_terms[1:]:
                        try:
                            position = text_terms.index(
                                term,
                                position + 1,
                            )
                        except ValueError:
                            break
                    else:
                        span_length = position - start + 1
                        extra_words = span_length - len(query_terms)

                        phrase_score = max(
                            phrase_score,
                            1.0 / (1.0 + extra_words),
                        )

            score = (
                similarity_weight * source["similarity"]
                + keyword_weight * overlap
                + phrase_weight * phrase_score
            )

            ranked.append((score, source))

        ranked.sort(
            key=lambda item: item[0],
            reverse=True,
        )

        return [source for _, source in ranked[:4]]

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    output_file = RESULT_DIR / f"cross-document-{timestamp}.jsonl"

    records = []

    print("NOVA cross-document retrieval benchmark")
    print("Documents:", len(TARGETS) * len(POSITIONS))

    with TemporaryDirectory(prefix="nova-cross-rag-") as temp:
        base = Path(temp)

        storage = DocumentStorage(base / "documents")
        chunk_storage = ChunkStorage(base / "documents", chunker)
        vector_store = VectorStore(base / "vectors")

        corpus = []

        # Index all 20 documents into ONE shared vector collection.
        for index, (topic, description, code) in enumerate(EVIDENCE_FACTS):
            target = TARGETS[index // len(POSITIONS)]
            position_name, position = POSITIONS[index % len(POSITIONS)]

            text, actual_tokens = build_document(
                embedding,
                target,
                position,
                topic,
                description,
                code,
            )

            saved = storage.save_document(
                f"document-{index + 1:02}.pdf",
                make_pdf(text),
            )

            document_id = saved["document_id"]
            chunk_result = chunk_storage.generate_chunks(document_id)
            chunks = chunk_result["chunks"]

            vectors = embedding.embed_texts(
                [chunk["text"] for chunk in chunks]
            )

            vector_store.add_chunks(chunks, vectors)

            gold_ids = {
                chunk["chunk_id"]
                for chunk in chunks
                if code in chunk["text"]
            }

            if not gold_ids:
                raise RuntimeError(
                    f"Missing ground truth for {code}"
                )

            corpus.append({
                "case_id": f"{target}_{position_name}_{index + 1}",
                "target_tokens": target,
                "actual_tokens": actual_tokens,
                "position": position_name,
                "document_id": document_id,
                "code": code,
                "description": description,
                "gold_ids": gold_ids,
                "chunk_count": len(chunks),
                "chunk_ids": [chunk["chunk_id"] for chunk in chunks],
                "chunk_vectors": vectors,
            })

            print(
                f"Indexed {index + 1}/20: {code}, "
                f"{actual_tokens} tokens, {len(chunks)} chunks"
            )

        print("Total indexed chunks:", vector_store.count())

        paraphrase_templates = [
            "Which identifier corresponds to the approved {description} record?",
            "Find the reference number associated with {description}.",
            "What code identifies the approved {description} record?",
            "Which reference identifies the record concerning {description}?",
            "Retrieve the identifier assigned to the {description} entry.",
            "I need the code recorded for {description}.",
            "Can you locate the approved record number for {description}?",
            "What is the identifier used to track {description}?",
        ]

        # Search the whole corpus for every query.
        for case in corpus:
            question = (
                f"What is the verified {case['description']} "
                "reference code?"
            )

            query_vector = embedding.embed_text(question)

            direct_scores = []

            for indexed_case in corpus:
                for chunk_id, vector in zip(
                    indexed_case["chunk_ids"],
                    indexed_case["chunk_vectors"],
                ):
                    similarity = math.fsum(
                        a * b for a, b in zip(query_vector, vector)
                    )

                    direct_scores.append({
                        "chunk_id": chunk_id,
                        "similarity": similarity,
                    })

            direct_scores.sort(
                key=lambda item: item["similarity"],
                reverse=True,
            )

            direct_rank = first_gold_rank(
                direct_scores,
                case["gold_ids"],
            )


            # Full-corpus diagnostic (used to inspect the complete ranking)
            diagnostic_matches = vector_store.search(
                query_vector,
                top_k=vector_store.count(),
            )
            diagnostic_sources = [
                make_source(item) for item in diagnostic_matches
            ]

            if case["case_id"] == "7000_25_percent_17":
                keywords = reranker.extract_keywords(question)

                print("\n--- NOVA-316 TEXT COMPARISON ---")

                for rank, source in enumerate(diagnostic_sources[:10], start=1):
                    source_words = reranker.extract_keywords(source["text"])
                    overlap = len(keywords & source_words) / max(len(keywords), 1)

                    is_gold = source["chunk_id"] in case["gold_ids"]

                    print(f"\nRank: {rank}")
                    print(f"Gold: {is_gold}")
                    print(f"Similarity: {source['similarity']:.4f}")
                    print(f"Keyword overlap: {overlap:.4f}")
                    print(f"Matched terms: {sorted(keywords & source_words)}")
                    print(f"Text: {source['text']}")

            # Actual production-sized retrieval measurements
            started = time.perf_counter()
            top5_matches = vector_store.search(query_vector, top_k=5)
            top5_seconds = time.perf_counter() - started

            started = time.perf_counter()
            top10_matches = vector_store.search(query_vector, top_k=10)
            top10_seconds = time.perf_counter() - started

            top5_sources = [make_source(item) for item in top5_matches]
            top10_sources = [make_source(item) for item in top10_matches]


            # Experimental multi-query retrieval
            started = time.perf_counter()

            multi_query_matches = multi_query_retrieve(
                question=question,
                description=case["description"],
                embedding=embedding,
                vector_store=vector_store,
                top_k=10,
            )

            multi_query_seconds = time.perf_counter() - started

            multi_query_sources = [
                make_source(item)
                for item in multi_query_matches
            ]

            multi_query_top10_rank = first_gold_rank(
                multi_query_sources[:10],
                case["gold_ids"],
            )

            multi_query_top4_rank = first_gold_rank(
                multi_query_sources[:4],
                case["gold_ids"],
            )

            multi_query_mrr = reciprocal_rank(
                multi_query_sources[:4],
                case["gold_ids"],
            )

            # Rerank both candidate pools to the final top 4
            started = time.perf_counter()
            reranked_top5 = reranker.rerank_sources(
                question, top5_sources
            )
            rerank_top5_seconds = time.perf_counter() - started

            started = time.perf_counter()
            reranked_top10 = reranker.rerank_sources(
                question, top10_sources
            )

            # Experimental reranker weight comparisons
            experimental_results = {}

            for name, similarity_weight, keyword_weight in [
                ("60_40", 0.60, 0.40),
                ("50_50", 0.50, 0.50),
            ]:
                experimental_results[name] = experimental_rerank(
                    question,
                    top10_sources,
                    similarity_weight,
                    keyword_weight,
                )

            experimental_results["idf_75_25"] = idf_experimental_rerank(
                question,
                top10_sources,
            )

            experimental_results["phrase_75_10_15"] = phrase_experimental_rerank(
                question,
                top10_sources,
            )

            experimental_results["discriminative_75_15_10"] = (
                discriminative_experimental_rerank(
                    question,
                    top10_sources,
                )
            )

            experimental_results["sentence_70_30"] = (
                sentence_experimental_rerank(
                    question,
                    top10_sources,
                )
            )

            rerank_top10_seconds = time.perf_counter() - started

            # Paraphrase robustness experiment
            paraphrase_results = []

            for template in paraphrase_templates:
                paraphrased_question = template.format(
                    description=case["description"]
                )

                paraphrase_vector = embedding.embed_text(
                    paraphrased_question
                )

                paraphrase_matches = vector_store.search(
                    paraphrase_vector,
                    top_k=10,
                )

                paraphrase_sources = [
                    make_source(item)
                    for item in paraphrase_matches
                ]

                paraphrase_raw_rank = first_gold_rank(
                    paraphrase_sources,
                    case["gold_ids"],
                )

                paraphrase_phrase_ranked = phrase_experimental_rerank(
                    paraphrased_question,
                    paraphrase_sources,
                )

                paraphrase_discriminative_ranked = (
                    discriminative_experimental_rerank(
                        paraphrased_question,
                        paraphrase_sources,
                    )
                )

                paraphrase_production_ranked = reranker.rerank_sources(
                    paraphrased_question,
                    paraphrase_sources,
                )

                if (
                    paraphrase_production_ranked
                    and paraphrase_phrase_ranked
                    and first_gold_rank(
                        paraphrase_production_ranked,
                        case["gold_ids"],
                    ) != first_gold_rank(
                        paraphrase_phrase_ranked,
                        case["gold_ids"],
                    )
                ):
                    print("\nPARAPHRASE RANKING DIFFERENCE")
                    print("Case:", case["case_id"])
                    print("Question:", paraphrased_question)

                    print("Production:")
                    for rank, item in enumerate(
                        paraphrase_production_ranked,
                        start=1,
                    ):
                        print(
                            rank,
                            "GOLD:", item["chunk_id"] in case["gold_ids"],
                            "Similarity:", round(item["similarity"], 4),
                        )

                    print("Phrase-aware:")
                    for rank, item in enumerate(
                        paraphrase_phrase_ranked,
                        start=1,
                    ):
                        print(
                            rank,
                            "GOLD:", item["chunk_id"] in case["gold_ids"],
                            "Similarity:", round(item["similarity"], 4),
                        )

                paraphrase_results.append({
                    "question": paraphrased_question,
                    "raw_rank": paraphrase_raw_rank,
                    "raw_recall_at_10": int(
                        paraphrase_raw_rank is not None
                    ),
                    "production_rank": first_gold_rank(
                        paraphrase_production_ranked,
                        case["gold_ids"],
                    ),
                    "phrase_rank": first_gold_rank(
                        paraphrase_phrase_ranked,
                        case["gold_ids"],
                    ),
                    "discriminative_rank": first_gold_rank(
                        paraphrase_discriminative_ranked,
                        case["gold_ids"],
                    ),
                })

            raw_rank = first_gold_rank(
                top5_sources, case["gold_ids"]
            )
            raw10_rank = first_gold_rank(
                top10_sources, case["gold_ids"]
            )
            reranked_rank = first_gold_rank(
                reranked_top5, case["gold_ids"]
            )
            reranked10_rank = first_gold_rank(
                reranked_top10, case["gold_ids"]
            )
            diagnostic_rank = first_gold_rank(
                diagnostic_sources, case["gold_ids"]
            )

            experimental_metrics = {}

            for name, results in experimental_results.items():
                experimental_metrics[name] = {
                    "rank": first_gold_rank(results, case["gold_ids"]),
                    "recall": int(
                        first_gold_rank(results, case["gold_ids"]) is not None
                    ),
                    "mrr": reciprocal_rank(results, case["gold_ids"]),
                    "top4": [
                        {
                            "chunk_id": item["chunk_id"],
                            "document_id": item["document_id"],
                            "similarity": item["similarity"],
                        }
                        for item in results
                    ],
                }

            if case["code"] == "NOVA-219":
                print("\n--- NOVA-219 CHROMA DIAGNOSTIC ---")
                print("Gold IDs:", case["gold_ids"])
                print("Direct cosine rank:", direct_rank)

                print("\nChroma top 10:")
                for rank, item in enumerate(top10_sources, start=1):
                    print(
                        rank,
                        item["chunk_id"],
                        round(item["similarity"], 5),
                    )

                print("\nGold chunks in complete Chroma results:")
                for item in diagnostic_sources:
                    if item["chunk_id"] in case["gold_ids"]:
                        print(item["chunk_id"], item["similarity"])

            if case["code"] == "NOVA-316":
                print("\n--- NOVA-316 TOP-10 DIAGNOSTIC ---")

                for rank, item in enumerate(top10_sources, start=1):
                    print(
                        rank,
                        "Gold:", item["chunk_id"] in case["gold_ids"],
                        "Chunk:", item["chunk_id"],
                        "Similarity:", round(item["similarity"], 4),
                    )

                print("\nReranked top 4 from top 10:")
                for rank, item in enumerate(reranked_top10, start=1):
                    print(rank, item["chunk_id"])

            record = {
                "type": "evaluation",
                "case_id": case["case_id"],
                "target_tokens": case["target_tokens"],
                "actual_tokens": case["actual_tokens"],
                "position": case["position"],
                "question": question,
                "expected_answer": case["code"],
                "expected_document_id": case["document_id"],
                "gold_chunk_ids": sorted(case["gold_ids"]),
                "corpus_documents": len(corpus),
                "corpus_chunks": vector_store.count(),

                "raw_rank_at_5": raw_rank,
                "raw_rank_at_10": raw10_rank,
                "reranked_rank_from_5": reranked_rank,
                "reranked_rank_from_10": reranked10_rank,
                "diagnostic_rank_all": diagnostic_rank,
                "direct_rank": direct_rank,

                "raw_recall_at_5": int(raw_rank is not None),
                "raw_recall_at_10": int(raw10_rank is not None),
                "reranked_recall_at_4_from_5": int(
                    reranked_rank is not None
                ),
                "reranked_recall_at_4_from_10": int(
                    reranked10_rank is not None
                ),

                "raw_mrr_at_5": reciprocal_rank(
                    top5_sources, case["gold_ids"]
                ),
                "raw_mrr_at_10": reciprocal_rank(
                    top10_sources, case["gold_ids"]
                ),
                "reranked_mrr_from_5": reciprocal_rank(
                    reranked_top5, case["gold_ids"]
                ),
                "reranked_mrr_from_10": reciprocal_rank(
                    reranked_top10, case["gold_ids"]
                ),

                "top5_retrieval_seconds": top5_seconds,
                "top10_retrieval_seconds": top10_seconds,
                "rerank_top5_seconds": rerank_top5_seconds,
                "rerank_top10_seconds": rerank_top10_seconds,

                "diagnostic_top20": [
                    {
                        "chunk_id": item["chunk_id"],
                        "document_id": item["document_id"],
                        "similarity": item["similarity"],
                    }
                    for item in diagnostic_sources[:20]
                ],

                "reranked_top4_from_5": [
                    {
                        "chunk_id": item["chunk_id"],
                        "document_id": item["document_id"],
                        "similarity": item["similarity"],
                    }
                    for item in reranked_top5
                ],

                "reranked_top4_from_10": [
                    {
                        "chunk_id": item["chunk_id"],
                        "document_id": item["document_id"],
                        "similarity": item["similarity"],
                    }
                    for item in reranked_top10
                ],
                "experimental_rerankers": experimental_metrics,
                "paraphrase_results": paraphrase_results,
                "multi_query": {
                    "recall_at_10": int(multi_query_top10_rank is not None),
                    "recall_at_4": int(multi_query_top4_rank is not None),
                    "rank": multi_query_top4_rank,
                    "mrr": multi_query_mrr,
                    "latency_seconds": multi_query_seconds,
                },
            }

            records.append(record)

            print(
                f"{case['case_id']}: "
                f"raw@5={raw_rank}, "
                f"raw@10={raw10_rank}, "
                f"reranked@4 from 5={reranked_rank}, "
                f"reranked@4 from 10={reranked10_rank}"
            )

            if case["code"] in {"NOVA-219", "NOVA-708", "NOVA-316"}:
                print(
                    f"  Direct cosine rank: {direct_rank}"
                )
                print(
                    "  Gold similarity:",
                    next(
                        (
                            item["similarity"]
                            for item in direct_scores
                            if item["chunk_id"] in case["gold_ids"]
                        ),
                        None,
                    ),
                )

        summary = {
            "type": "summary",
            "timestamp": timestamp,
            "cases": len(records),
            "corpus_documents": len(corpus),
            "corpus_chunks": vector_store.count(),

            "raw_recall_at_5": statistics.mean(
                r["raw_recall_at_5"] for r in records
            ),
            "raw_recall_at_10": statistics.mean(
                r["raw_recall_at_10"] for r in records
            ),
            "reranked_recall_at_4_from_5": statistics.mean(
                r["reranked_recall_at_4_from_5"] for r in records
            ),
            "reranked_recall_at_4_from_10": statistics.mean(
                r["reranked_recall_at_4_from_10"] for r in records
            ),

            "raw_mrr_at_5": statistics.mean(
                r["raw_mrr_at_5"] for r in records
            ),
            "raw_mrr_at_10": statistics.mean(
                r["raw_mrr_at_10"] for r in records
            ),
            "reranked_mrr_from_5": statistics.mean(
                r["reranked_mrr_from_5"] for r in records
            ),
            "reranked_mrr_from_10": statistics.mean(
                r["reranked_mrr_from_10"] for r in records
            ),

            "mean_top5_retrieval_seconds": statistics.mean(
                r["top5_retrieval_seconds"] for r in records
            ),
            "mean_top10_retrieval_seconds": statistics.mean(
                r["top10_retrieval_seconds"] for r in records
            ),
            "mean_rerank_top5_seconds": statistics.mean(
                r["rerank_top5_seconds"] for r in records
            ),
            "mean_rerank_top10_seconds": statistics.mean(
                r["rerank_top10_seconds"] for r in records
            ),
            "experimental_rerankers": {
                name: {
                    "recall_at_4": statistics.mean(
                        r["experimental_rerankers"][name]["recall"]
                        for r in records
                    ),
                    "mrr": statistics.mean(
                        r["experimental_rerankers"][name]["mrr"]
                        for r in records
                    ),
                }
                for name in (
                    "60_40",
                    "50_50",
                    "idf_75_25",
                    "phrase_75_10_15",
                    "discriminative_75_15_10",
                    "sentence_70_30",
                )
            },
            "multi_query_metrics": {
                "recall_at_10": statistics.mean(
                    r["multi_query"]["recall_at_10"]
                    for r in records
                ),
                "recall_at_4": statistics.mean(
                    r["multi_query"]["recall_at_4"]
                    for r in records
                ),
                "mrr_at_4": statistics.mean(
                    r["multi_query"]["mrr"]
                    for r in records
                ),
                "mean_latency_seconds": statistics.mean(
                    r["multi_query"]["latency_seconds"]
                    for r in records
                ),
            },
            "paraphrase_metrics": {
                "total_queries": sum(
                    len(r["paraphrase_results"])
                    for r in records
                ),
                "retrieval_recall_at_10": statistics.mean(
                    int(p["raw_recall_at_10"])
                    for r in records
                    for p in r["paraphrase_results"]
                ),
                "production_recall_at_4": statistics.mean(
                    int(p["production_rank"] is not None)
                    for r in records
                    for p in r["paraphrase_results"]
                ),
                "phrase_recall_at_4": statistics.mean(
                    int(p["phrase_rank"] is not None)
                    for r in records
                    for p in r["paraphrase_results"]
                ),
                "production_mrr": statistics.mean(
                    0 if p["production_rank"] is None
                    else 1 / p["production_rank"]
                    for r in records
                    for p in r["paraphrase_results"]
                ),
                "phrase_mrr": statistics.mean(
                    0 if p["phrase_rank"] is None
                    else 1 / p["phrase_rank"]
                    for r in records
                    for p in r["paraphrase_results"]
                ),
                "discriminative_recall_at_4": statistics.mean(
                    int(p["discriminative_rank"] is not None)
                    for r in records
                    for p in r["paraphrase_results"]
                ),
                "discriminative_mrr": statistics.mean(
                    0 if p["discriminative_rank"] is None
                    else 1 / p["discriminative_rank"]
                    for r in records
                    for p in r["paraphrase_results"]
                ),
            },
        }

        with output_file.open("w", encoding="utf-8") as handle:
            for record in records:
                handle.write(json.dumps(record) + "\n")
            handle.write(json.dumps(summary) + "\n")

    print("\nSUMMARY")
    print(json.dumps(summary, indent=2))
    print("\nSaved:", output_file)


if __name__ == "__main__":
    main()
