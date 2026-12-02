import os
import threading
from functools import lru_cache

from app.core.config import settings
from app.services.memory.memory_extractor import MemoryExtractor
from app.services.memory.memory_storage import MemoryStorage
from app.services.memory.semantic_memory import SemanticMemory


class MemoryService:

    def __init__(self, storage=None, semantic_memory=None):
        self.storage = storage or MemoryStorage(
            db_path=os.getenv(
                "NOVA_MEMORY_DB",
                str(settings.rag_data_dir / "memory.db"),
            )
        )

        self._semantic_memory = semantic_memory
        self.extractor = MemoryExtractor()
        self.lock = threading.RLock()

    @property
    def semantic_memory(self):
        if self._semantic_memory is None:
            self._semantic_memory = SemanticMemory()

        return self._semantic_memory

    def is_enabled(self):
        return self.storage.get_setting(
            "memory_enabled", "false"
        ) == "true"

    def set_enabled(self, enabled):
        with self.lock:
            self.storage.save_setting(
                "memory_enabled",
                "true" if enabled else "false",
            )

        return {
            "success": True,
            "data": {"enabled": enabled},
        }

    def create_memory(self, payload):
        with self.lock:
            memory_type = (
                "profile" if payload.get("profile")
                else "conversation"
            )

            text = payload["text"].strip()

            if not text or len(text) > 800:
                raise ValueError("Invalid memory text.")

            for memory in self.storage.list_memories(memory_type):
                if (
                    memory["text"].casefold() == text.casefold()
                    and not memory["archived"]
                ):
                    return {
                        "success": True,
                        "data": {
                            "memory": memory,
                            "duplicate": True,
                        },
                    }

            payload = {**payload, "text": text}

            memory = self.storage.add_memory(
                memory_type, payload
            )

            return {
                "success": True,
                "data": {"memory": memory},
            }

    def list_memories(self):
        with self.lock:
            return {
                "success": True,
                "data": {
                    "memories": self.storage.list_memories()
                },
            }

    def update_memory(self, memory_type, memory_id, updates):
        with self.lock:
            memory = self.storage.update_memory(
                memory_type, memory_id, updates
            )

            if memory and (
                memory["archived"] or memory["sensitive"]
            ):
                self.semantic_memory.delete(
                    memory_type, memory_id
                )
            elif memory:
                self.semantic_memory.upsert(memory)

            return {
                "success": True,
                "data": {"memory": memory},
            }

    def delete_memory(self, memory_type, memory_id):
        with self.lock:
            self.semantic_memory.delete(
                memory_type, memory_id
            )

            deleted = self.storage.delete_memory(
                memory_type, memory_id
            )

            return {
                "success": True,
                "data": {"deleted": deleted},
            }

    def search_memories(self, query, limit=5):
        with self.lock:
            memories = self.storage.list_memories()

            self.semantic_memory.synchronize(memories)

            results = self.semantic_memory.search(
                query, limit=limit
            )

            matches = []

            for result in results:
                memory = self.storage.get_memory(
                    result["memory_type"],
                    result["memory_id"],
                )

                if (
                    memory
                    and not memory["archived"]
                    and not memory["sensitive"]
                ):
                    matches.append({
                        **memory,
                        "similarity": result["similarity"],
                    })

            return {
                "success": True,
                "data": {"memories": matches},
            }

    def extract_from_message(self, message):
        if not self.is_enabled():
            return []

        return self.extractor.extract(message)

    def statistics(self):
        return {
            "success": True,
            "data": self.storage.statistics(),
        }

    def clear_memories(self):
        with self.lock:
            self.semantic_memory.clear()
            self.storage.clear_memories()

            return {
                "success": True,
                "data": {"cleared": True},
            }

    def build_context(self, message, limit=3):
        with self.lock:
            if not self.is_enabled():
                return []

            result = self.search_memories(
                message, limit=limit
            )

            return [
                {
                    "id": memory["id"],
                    "memory_type": memory["memory_type"],
                    "text": memory["text"],
                    "similarity": memory["similarity"],
                }
                for memory in result["data"]["memories"]
                if memory["memory_type"] == "profile"
            ]


@lru_cache(maxsize=1)
def get_memory_service():
    return MemoryService()
