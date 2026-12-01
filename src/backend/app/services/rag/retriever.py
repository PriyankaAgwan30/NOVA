
import math

from app.services.rag.embedding_service import EmbeddingService
from app.services.rag.vector_store import VectorStore


class SemanticRetriever:
    """Retrieve relevant document evidence for local RAG."""

    DEFAULT_TOP_K = 3
    DEFAULT_MIN_SIMILARITY = 0.35
    MAX_TOP_K = 10
    MAX_QUESTION_LENGTH = 1000

    def __init__(
        self,
        embedding_service: EmbeddingService | None = None,
        vector_store: VectorStore | None = None,
    ):
        self.embedding_service = (
            embedding_service or EmbeddingService()
        )

        self.vector_store = (
            vector_store or VectorStore()
        )

    def retrieve(
        self,
        question: str,
        document_id: str,
        top_k: int = DEFAULT_TOP_K,
        min_similarity: float = DEFAULT_MIN_SIMILARITY,
    ) -> dict:
        """Retrieve relevant chunks from a selected document."""

        if not isinstance(question, str):
            raise ValueError("Question must be text.")

        question = question.strip()

        if not question:
            raise ValueError("Question cannot be empty.")

        if len(question) > self.MAX_QUESTION_LENGTH:
            raise ValueError("Question is too long.")

        if (
            not isinstance(document_id, str)
            or not document_id.strip()
        ):
            raise ValueError("Document ID is required.")

        document_id = document_id.strip()

        if (
            type(top_k) is not int
            or not 1 <= top_k <= self.MAX_TOP_K
        ):
            raise ValueError(
                "top_k must be between 1 and 10."
            )

        if (
            isinstance(min_similarity, bool)
            or not isinstance(min_similarity, (int, float))
            or not math.isfinite(min_similarity)
            or not 0.0 <= min_similarity <= 1.0
        ):
            raise ValueError(
                "Similarity threshold must be between 0 and 1."
            )

        available_chunks = (
            self.vector_store.count_document_chunks(
                document_id
            )
        )

        if available_chunks == 0:
            return self._build_result(
                question=question,
                document_id=document_id,
                matches=[],
                retrieved_count=0,
                min_similarity=min_similarity,
                reason="document_not_indexed",
            )

        query_embedding = (
            self.embedding_service.embed_text(question)
        )

        matches = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=top_k,
            document_id=document_id,
        )

        relevant_matches = [
            match
            for match in matches
            if match["similarity"] >= min_similarity
        ]

        return self._build_result(
            question=question,
            document_id=document_id,
            matches=relevant_matches,
            retrieved_count=len(matches),
            min_similarity=min_similarity,
            reason=(
                None
                if relevant_matches
                else "insufficient_evidence"
            ),
        )

    def _build_result(
        self,
        question: str,
        document_id: str,
        matches: list[dict],
        retrieved_count: int,
        min_similarity: float,
        reason: str | None,
    ) -> dict:
        """Prepare retrieved evidence and source references."""

        sources = []
        context_parts = []

        for rank, match in enumerate(matches, start=1):

            metadata = match["metadata"]

            source = {
                "source_id": f"S{rank}",
                "chunk_id": match["chunk_id"],
                "document_id": metadata["document_id"],
                "filename": metadata["filename"],
                "page_number": metadata["page_number"],
                "similarity": match["similarity"],
                "text": match["text"],
            }

            sources.append(source)

            context_parts.append(
                f"[Source S{rank} | "
                f"File: {source['filename']} | "
                f"Page: {source['page_number']}]\n"
                f"{source['text']}"
            )

        return {
            "question": question,
            "document_id": document_id,
            "has_evidence": bool(sources),
            "reason": reason,
            "retrieved_count": retrieved_count,
            "accepted_count": len(sources),
            "min_similarity": min_similarity,
            "best_similarity": (
                sources[0]["similarity"]
                if sources
                else None
            ),
            "context": "\n\n".join(context_parts),
            "sources": sources,
        }
