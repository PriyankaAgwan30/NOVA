import hashlib
import os
from typing import List, Optional


class SemanticMemory:
    def __init__(self, model_name: str = "all-MiniLM-L6-v2", persist_directory: str = "/tmp/chroma_nova"):
        self.model_name = model_name
        self.persist_directory = persist_directory
        self._model = None
        self._collection = None
        self._init()

    def _init(self) -> None:
        os.makedirs(self.persist_directory, exist_ok=True)
        try:
            from chromadb import PersistentClient
            from chromadb.config import Settings as ChromaSettings
        except Exception:
            self._client = None
            self._collection = None
            return

        try:
            self._client = PersistentClient(
                path=self.persist_directory,
                settings=ChromaSettings(
                    anonymized_telemetry=False,
                ),
            )

            self._collection = self._client.get_or_create_collection(
                name="nova_memories",
                embedding_function=None,
            )
        except Exception:
            self._client = None
            self._collection = None

    def embed(self, text: str) -> List[float]:
        if self._model is None:
            return self._hash_embedding(text)
        return self._model.encode(text).tolist()

    def _hash_embedding(self, text: str) -> List[float]:
        digest = hashlib.sha256(text.lower().encode("utf-8")).hexdigest()
        values: List[float] = []
        for index in range(384):
            chunk = digest[(index * 2) % len(digest):(index * 2 + 2) % len(digest)]
            if not chunk:
                chunk = "00"
            values.append(int(chunk or "00", 16) / 255.0)
        return values

    def upsert(self, memory_id: int, text: str, metadata: Optional[dict] = None) -> None:
        if self._collection is None:
            return
        self._collection.upsert(
            ids=[self._make_id(memory_id)],
            documents=[text],
            embeddings=[self.embed(text)],
            metadatas=[metadata or {}],
        )

    def search(self, query: str, limit: int = 5) -> List[dict]:
        if self._collection is None:
            return []
        results = self._collection.query(query_embeddings=[self.embed(query)], n_results=limit)
        return [
            {
                "id": item,
                "document": document,
                "metadata": metadata,
                "distance": distance,
            }
            for item, document, metadata, distance in zip(
                results.get("ids", [[]])[0],
                results.get("documents", [[]])[0],
                results.get("metadatas", [[]])[0],
                results.get("distances", [[]])[0],
            )
        ]

    def delete(self, memory_id: int) -> None:
        if self._collection is None:
            return
        self._collection.delete(ids=[self._make_id(memory_id)])

    def _make_id(self, memory_id: int) -> str:
        return hashlib.sha256(f"memory-{memory_id}".encode("utf-8")).hexdigest()
