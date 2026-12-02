from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.core.config import settings
from app.services.rag.embedding_service import EmbeddingService


class SemanticMemory:

    def __init__(self, persist_directory=None):
        self.directory = Path(
            persist_directory
            or settings.rag_data_dir / "memory_vectors"
        )

        self.directory.mkdir(
            parents=True,
            exist_ok=True,
            mode=0o700,
        )

        self.embedding_service = EmbeddingService()

        self.client = chromadb.PersistentClient(
            path=str(self.directory),
            settings=ChromaSettings(
                anonymized_telemetry=False,
            ),
        )

        self.collection = self.client.get_or_create_collection(
            name="nova_memories_v2",
            embedding_function=None,
            metadata={
                "hnsw:space": "cosine",
                "embedding_model": "all-MiniLM-L6-v2",
            },
        )

    def embed(self, text):
        text = text.strip()

        if not text:
            raise ValueError("Memory cannot be empty.")

        while (
            self.embedding_service.count_tokens(text)
            > self.embedding_service.max_sequence_length
        ):
            text = text[:max(1, int(len(text) * 0.8))]

        return self.embedding_service.embed_text(text)

    @staticmethod
    def make_id(memory_type, memory_id):
        return f"{memory_type}:{memory_id}"

    def upsert(self, memory):
        memory_type = memory["memory_type"]
        memory_id = memory["id"]

        self.collection.upsert(
            ids=[self.make_id(memory_type, memory_id)],
            documents=[memory["text"]],
            embeddings=[self.embed(memory["text"])],
            metadatas=[{
                "memory_id": memory_id,
                "memory_type": memory_type,
                "category": memory["category"],
            }],
        )

    def delete(self, memory_type, memory_id):
        self.collection.delete(
            ids=[self.make_id(memory_type, memory_id)]
        )

    def clear(self):
        ids = self.collection.get(include=[])["ids"]

        if ids:
            self.collection.delete(ids=ids)

    def synchronize(self, memories):
        existing = self.collection.get(
            include=["documents", "metadatas"]
        )

        indexed = {
            memory_id: (text, metadata)
            for memory_id, text, metadata in zip(
                existing["ids"],
                existing["documents"],
                existing["metadatas"],
            )
        }

        expected = set()

        for memory in memories:
            if memory["archived"] or memory["sensitive"]:
                continue

            memory_id = self.make_id(
                memory["memory_type"],
                memory["id"],
            )

            expected.add(memory_id)

            old = indexed.get(memory_id)

            if (
                old is None
                or old[0] != memory["text"]
                or old[1].get("category") != memory["category"]
            ):
                self.upsert(memory)

        obsolete = list(set(indexed) - expected)

        if obsolete:
            self.collection.delete(ids=obsolete)

    def search(self, query, limit=5, min_similarity=0.35):
        count = self.collection.count()

        if count == 0:
            return []

        results = self.collection.query(
            query_embeddings=[self.embed(query)],
            n_results=min(limit, count),
            include=["metadatas", "distances"],
        )

        memories = []

        for metadata, distance in zip(
            results["metadatas"][0],
            results["distances"][0],
        ):
            similarity = max(
                -1.0,
                min(1.0, 1.0 - float(distance)),
            )

            if similarity >= min_similarity:
                memories.append({
                    **metadata,
                    "similarity": round(similarity, 4),
                })

        return memories
