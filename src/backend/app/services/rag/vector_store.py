
import os
from pathlib import Path

os.environ["ANONYMIZED_TELEMETRY"] = "False"

import chromadb
import numpy as np

from chromadb.config import Settings
from app.core.config import settings


class VectorStore:
    """Persistent local vector storage for document RAG."""

    COLLECTION_NAME = "nova_documents"
    EMBEDDING_DIMENSION = 384
    MODEL_NAME = "all-MiniLM-L6-v2"

    def __init__(
        self,
        storage_dir: Path | None = None,
    ):
        self.storage_dir = (
            Path(storage_dir)
            if storage_dir is not None
            else settings.vectors_dir
        )

        self.storage_dir.mkdir(
            parents=True,
            exist_ok=True,
            mode=0o700,
        )

        self.client = chromadb.PersistentClient(
            path=str(self.storage_dir),
            settings=Settings(
                anonymized_telemetry=False,
            ),
        )

        self.collection = self.client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            embedding_function=None,
            configuration={
                "hnsw": {
                    "space": "cosine",
                },
            },
            metadata={
                "embedding_model": self.MODEL_NAME,
                "embedding_dimension": self.EMBEDDING_DIMENSION,
                "distance_metric": "cosine",
            },
        )

        metadata = self.collection.metadata or {}

        if (
            metadata.get("embedding_model") != self.MODEL_NAME
            or metadata.get("embedding_dimension")
            != self.EMBEDDING_DIMENSION
            or metadata.get("distance_metric") != "cosine"
        ):
            raise RuntimeError(
                "Incompatible vector collection configuration."
            )

    def _validate_embeddings(
        self,
        embeddings: list[list[float]],
        expected_count: int,
    ) -> list[list[float]]:
        """Validate vector dimensions and numerical values."""

        matrix = np.asarray(
            embeddings,
            dtype=np.float32,
        )

        expected_shape = (
            expected_count,
            self.EMBEDDING_DIMENSION,
        )

        if matrix.shape != expected_shape:
            raise ValueError(
                "Invalid embedding dimensions."
            )

        if not np.isfinite(matrix).all():
            raise ValueError(
                "Embeddings contain invalid values."
            )

        norms = np.linalg.norm(
            matrix,
            axis=1,
        )

        if not np.allclose(
            norms,
            1.0,
            atol=1e-5,
        ):
            raise ValueError(
                "Embeddings must be normalized."
            )

        return matrix.tolist()

    def add_chunks(
        self,
        chunks: list[dict],
        embeddings: list[list[float]],
    ) -> int:
        """Insert or update document chunks and vectors."""

        if len(chunks) != len(embeddings):
            raise ValueError(
                "Chunk and embedding counts must match."
            )

        if not chunks:
            return 0

        validated = self._validate_embeddings(
            embeddings,
            len(chunks),
        )

        ids = [
            chunk["chunk_id"]
            for chunk in chunks
        ]

        if len(ids) != len(set(ids)):
            raise ValueError(
                "Duplicate chunk identifiers."
            )

        documents = [
            chunk["text"]
            for chunk in chunks
        ]

        if any(
            not isinstance(text, str) or not text.strip()
            for text in documents
        ):
            raise ValueError(
                "Chunk text cannot be empty."
            )

        metadatas = [
            {
                "document_id": chunk["document_id"],
                "filename": chunk["filename"],
                "page_number": chunk["page_number"],
                "chunk_index": chunk["chunk_index"],
                "character_count": chunk["character_count"],
                "start_char": chunk["start_char"],
                "end_char": chunk["end_char"],
                "embedding_model": self.MODEL_NAME,
            }
            for chunk in chunks
        ]

        self.collection.upsert(
            ids=ids,
            embeddings=validated,
            documents=documents,
            metadatas=metadatas,
        )

        return len(ids)

    def search(
        self,
        query_embedding: list[float],
        top_k: int = 3,
        document_id: str | None = None,
    ) -> list[dict]:
        """Retrieve the most semantically similar chunks."""

        if type(top_k) is not int or top_k <= 0:
            raise ValueError(
                "top_k must be a positive integer."
            )

        validated = self._validate_embeddings(
            [query_embedding],
            1,
        )

        if document_id is not None:
            available = self.count_document_chunks(
                document_id
            )
        else:
            available = self.count()

        if available == 0:
            return []

        query_options = {
            "query_embeddings": validated,
            "n_results": min(top_k, available),
            "include": [
                "documents",
                "metadatas",
                "distances",
            ],
        }

        if document_id is not None:
            query_options["where"] = {
                "document_id": document_id,
            }

        result = self.collection.query(
            **query_options
        )

        matches = []

        for index, chunk_id in enumerate(
            result["ids"][0]
        ):
            distance = float(
                result["distances"][0][index]
            )

            similarity = max(
                -1.0,
                min(1.0, 1.0 - distance),
            )

            matches.append({
                "chunk_id": chunk_id,
                "text": result["documents"][0][index],
                "metadata": result["metadatas"][0][index],
                "distance": distance,
                "similarity": similarity,
            })

        return matches

    def count(self) -> int:
        """Return the total number of stored chunks."""

        return self.collection.count()

    def count_document_chunks(
        self,
        document_id: str,
    ) -> int:
        """Count chunks belonging to one document."""

        result = self.collection.get(
            where={
                "document_id": document_id,
            },
            include=[],
        )

        return len(result["ids"])

    def delete_document(
        self,
        document_id: str,
    ) -> int:
        """Delete all vectors belonging to one document."""

        count = self.count_document_chunks(
            document_id
        )

        if count > 0:
            self.collection.delete(
                where={
                    "document_id": document_id,
                },
            )

        return count
