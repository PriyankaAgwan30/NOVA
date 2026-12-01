import os
from typing import Any, Dict, List, Optional

from app.core.logging import logger
from app.services.memory.memory_extractor import MemoryExtractor
from app.services.memory.memory_storage import MemoryStorage
from app.services.memory.semantic_memory import SemanticMemory


class MemoryService:
    def __init__(self, storage: Optional[MemoryStorage] = None, semantic_memory: Optional[SemanticMemory] = None):
        self.storage = storage or MemoryStorage(db_path=os.getenv("NOVA_MEMORY_DB", "/tmp/nova_memory.db"))
        self.semantic_memory = semantic_memory or SemanticMemory()
        self.extractor = MemoryExtractor()
        self._cache: Dict[str, List[dict]] = {}

    def create_memory(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        memory_type = payload.get("memory_type", "profile" if payload.get("profile") else "conversation")
        memory = self.storage.add_memory(memory_type, payload)
        self._cache.pop("search", None)
        if memory:
            self.semantic_memory.upsert(memory["id"], memory["text"], metadata={"category": memory.get("category"), "memory_type": memory_type})
            logger.info("Created memory %s", memory["id"])
        return {"success": True, "data": {"memory": memory}}

    def list_memories(self) -> Dict[str, Any]:
        memories = self.storage.list_memories()
        return {"success": True, "data": {"memories": memories}}

    def update_memory(self, memory_type: str, memory_id: int, updates: Dict[str, Any]) -> Dict[str, Any]:
        memory = self.storage.update_memory(memory_type, memory_id, updates)
        if memory:
            self.semantic_memory.upsert(memory_id, memory["text"], metadata={"category": memory.get("category"), "memory_type": memory_type})
            logger.info("Updated memory %s", memory_id)
        return {"success": True, "data": {"memory": memory}}

    def delete_memory(self, memory_type: str, memory_id: int) -> Dict[str, Any]:
        deleted = self.storage.delete_memory(memory_type, memory_id)
        if deleted:
            self.semantic_memory.delete(memory_id)
            logger.info("Deleted memory %s", memory_id)
        return {"success": True, "data": {"deleted": deleted}}

    def search_memories(self, query: str, limit: int = 5) -> Dict[str, Any]:
        cached = self._cache.get(f"search:{query}:{limit}")
        if cached is not None:
            return {"success": True, "data": {"memories": cached}}
        results = self.semantic_memory.search(query, limit=limit)
        memories = []
        for result in results:
            memory_id = int(result["id"], 16) if False else None
            memories.append({
                "text": result["document"],
                "metadata": result.get("metadata", {}),
                "distance": result.get("distance"),
            })
        self._cache[f"search:{query}:{limit}"] = memories
        return {"success": True, "data": {"memories": memories}}

    def extract_from_message(self, message: str, memory_type: str = "conversation") -> List[Dict[str, Any]]:
        memories = self.extractor.extract(message, memory_type=memory_type)
        return memories

    def statistics(self) -> Dict[str, Any]:
        stats = self.storage.statistics()
        return {"success": True, "data": stats}

    def clear_memories(self) -> Dict[str, Any]:
        self.storage.clear_memories()
        return {"success": True, "data": {"cleared": True}}

    def build_context(self, message: str, limit: int = 3) -> str:
        search_results = self.semantic_memory.search(message, limit=limit)
        context_parts = []
        for result in search_results:
            context_parts.append(f"- {result['document']}")
        return "\n".join(context_parts)
