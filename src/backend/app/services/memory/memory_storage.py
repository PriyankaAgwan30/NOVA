import json
import os
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


class MemoryStorage:
    def __init__(self, db_path: Optional[str] = None):
        from app.core.config import settings

        self.db_path = str(
            db_path or settings.rag_data_dir / "memory.db"
        )
        self._lock = threading.RLock()
        Path(self.db_path).parent.mkdir(
            parents=True, exist_ok=True, mode=0o700
        )
        self._init_db()
        os.chmod(self.db_path, 0o600)

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL DEFAULT 'default',
                    created_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS profile_memory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL DEFAULT 1,
                    text TEXT NOT NULL,
                    category TEXT NOT NULL,
                    importance INTEGER NOT NULL DEFAULT 50,
                    confidence REAL NOT NULL DEFAULT 0.8,
                    created_at TEXT NOT NULL,
                    last_accessed TEXT,
                    access_count INTEGER NOT NULL DEFAULT 0,
                    source TEXT NOT NULL DEFAULT 'manual',
                    archived INTEGER NOT NULL DEFAULT 0,
                    pinned INTEGER NOT NULL DEFAULT 0,
                    sensitive INTEGER NOT NULL DEFAULT 0,
                    encrypted TEXT,
                    FOREIGN KEY(user_id) REFERENCES users(id)
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS conversation_memory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL DEFAULT 1,
                    text TEXT NOT NULL,
                    category TEXT NOT NULL,
                    importance INTEGER NOT NULL DEFAULT 50,
                    confidence REAL NOT NULL DEFAULT 0.8,
                    created_at TEXT NOT NULL,
                    last_accessed TEXT,
                    access_count INTEGER NOT NULL DEFAULT 0,
                    source TEXT NOT NULL DEFAULT 'conversation',
                    archived INTEGER NOT NULL DEFAULT 0,
                    pinned INTEGER NOT NULL DEFAULT 0,
                    sensitive INTEGER NOT NULL DEFAULT 0,
                    encrypted TEXT,
                    FOREIGN KEY(user_id) REFERENCES users(id)
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS memory_metadata (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    memory_id INTEGER NOT NULL,
                    memory_type TEXT NOT NULL,
                    metadata TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS settings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key TEXT UNIQUE NOT NULL,
                    value TEXT NOT NULL
                )
                """
            )
            connection.execute(
                "INSERT OR IGNORE INTO users (username, created_at) VALUES (?, ?)",
                ("default", datetime.now(timezone.utc).isoformat()),
            )
            connection.commit()

    def _now(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def save_setting(self, key: str, value: str) -> None:
        with self._lock:
            with sqlite3.connect(self.db_path) as connection:
                connection.execute(
                    "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                    (key, value),
                )
                connection.commit()

    def get_setting(self, key: str, default: Optional[str] = None) -> Optional[str]:
        with self._lock:
            with sqlite3.connect(self.db_path) as connection:
                row = connection.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
                return row[0] if row else default

    def add_memory(self, memory_type: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock:
            with sqlite3.connect(self.db_path) as connection:
                table = "profile_memory" if memory_type == "profile" else "conversation_memory"
                created_at = payload.get("created_at") or self._now()
                cursor = connection.execute(
                    f"""
                    INSERT INTO {table} (
                        user_id, text, category, importance, confidence, created_at, last_accessed,
                        access_count, source, archived, pinned, sensitive, encrypted
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        payload.get("user_id", 1),
                        payload["text"],
                        payload.get("category", "general"),
                        payload.get("importance", 50),
                        payload.get("confidence", 0.8),
                        created_at,
                        payload.get("last_accessed"),
                        payload.get("access_count", 0),
                        payload.get("source", "manual"),
                        int(payload.get("archived", 0)),
                        int(payload.get("pinned", 0)),
                        int(payload.get("sensitive", 0)),
                        payload.get("encrypted"),
                    ),
                )
                memory_id = cursor.lastrowid
                metadata = payload.get("metadata") or {}
                connection.execute(
                    "INSERT INTO memory_metadata (memory_id, memory_type, metadata, created_at) VALUES (?, ?, ?, ?)",
                    (memory_id, memory_type, json.dumps(metadata), created_at),
                )
                connection.commit()
                return self.get_memory(memory_type, memory_id)

    def get_memory(self, memory_type: str, memory_id: int) -> Optional[Dict[str, Any]]:
        with self._lock:
            with sqlite3.connect(self.db_path) as connection:
                table = "profile_memory" if memory_type == "profile" else "conversation_memory"
                row = connection.execute(
                    f"SELECT id, text, category, importance, confidence, created_at, last_accessed, access_count, source, archived, pinned, sensitive, encrypted FROM {table} WHERE id = ?",
                    (memory_id,),
                ).fetchone()
                if not row:
                    return None
                metadata_row = connection.execute(
                    "SELECT metadata FROM memory_metadata WHERE memory_id = ? AND memory_type = ?",
                    (memory_id, memory_type),
                ).fetchone()
                return {
                    "id": row[0],
                    "memory_type": memory_type,
                    "text": row[1],
                    "category": row[2],
                    "importance": row[3],
                    "confidence": row[4],
                    "created_at": row[5],
                    "last_accessed": row[6],
                    "access_count": row[7],
                    "source": row[8],
                    "archived": bool(row[9]),
                    "pinned": bool(row[10]),
                    "sensitive": bool(row[11]),
                    "encrypted": row[12],
                    "metadata": json.loads(metadata_row[0]) if metadata_row else {},
                }

    def list_memories(self, memory_type: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock:
            with sqlite3.connect(self.db_path) as connection:
                tables = ["profile_memory", "conversation_memory"] if memory_type is None else ["profile_memory" if memory_type == "profile" else "conversation_memory"]
                rows = []
                for table in tables:
                    memory_type_name = "profile" if table == "profile_memory" else "conversation"
                    query = f"SELECT id, text, category, importance, confidence, created_at, last_accessed, access_count, source, archived, pinned, sensitive, encrypted FROM {table} ORDER BY created_at DESC"
                    for row in connection.execute(query):
                        rows.append({
                            "id": row[0],
                            "memory_type": memory_type_name,
                            "text": row[1],
                            "category": row[2],
                            "importance": row[3],
                            "confidence": row[4],
                            "created_at": row[5],
                            "last_accessed": row[6],
                            "access_count": row[7],
                            "source": row[8],
                            "archived": bool(row[9]),
                            "pinned": bool(row[10]),
                            "sensitive": bool(row[11]),
                            "encrypted": row[12],
                        })
                return rows

    def update_memory(self, memory_type: str, memory_id: int, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        with self._lock:
            with sqlite3.connect(self.db_path) as connection:
                table = "profile_memory" if memory_type == "profile" else "conversation_memory"
                set_clauses = []
                values = []
                for key, value in updates.items():
                    if key in {"text", "category", "importance", "confidence", "last_accessed", "access_count", "source", "archived", "pinned", "sensitive", "encrypted"}:
                        set_clauses.append(f"{key} = ?")
                        values.append(value)
                    elif key == "metadata":
                        continue
                if not connection.execute(
                    f"SELECT id FROM {table} WHERE id = ?",
                    (memory_id,),
                ).fetchone():
                    return None

                if set_clauses:
                    values.append(memory_id)
                    connection.execute(
                        f"UPDATE {table} SET {', '.join(set_clauses)} WHERE id = ?",
                        values,
                    )
                if "metadata" in updates:
                    connection.execute(
                        "DELETE FROM memory_metadata WHERE memory_id = ? AND memory_type = ?",
                        (memory_id, memory_type),
                    )
                    connection.execute(
                        "INSERT OR REPLACE INTO memory_metadata (memory_id, memory_type, metadata, created_at) VALUES (?, ?, ?, ?)",
                        (memory_id, memory_type, json.dumps(updates["metadata"]), self._now()),
                    )
                connection.commit()
                return self.get_memory(memory_type, memory_id)

    def delete_memory(self, memory_type: str, memory_id: int) -> bool:
        with self._lock:
            with sqlite3.connect(self.db_path) as connection:
                table = "profile_memory" if memory_type == "profile" else "conversation_memory"
                cursor = connection.execute(f"DELETE FROM {table} WHERE id = ?", (memory_id,))
                connection.execute("DELETE FROM memory_metadata WHERE memory_id = ? AND memory_type = ?", (memory_id, memory_type))
                connection.commit()
                return cursor.rowcount > 0

    def clear_memories(self) -> None:
        with self._lock:
            with sqlite3.connect(self.db_path) as connection:
                connection.execute("DELETE FROM profile_memory")
                connection.execute("DELETE FROM conversation_memory")
                connection.execute("DELETE FROM memory_metadata")
                connection.commit()

    def statistics(self) -> Dict[str, Any]:
        with self._lock:
            with sqlite3.connect(self.db_path) as connection:
                profile_count = connection.execute("SELECT COUNT(*) FROM profile_memory").fetchone()[0]
                conversation_count = connection.execute("SELECT COUNT(*) FROM conversation_memory").fetchone()[0]
                category_rows = connection.execute(
                    "SELECT category, COUNT(*) FROM profile_memory GROUP BY category UNION ALL SELECT category, COUNT(*) FROM conversation_memory GROUP BY category"
                ).fetchall()
                categories = []
                for category, count in category_rows:
                    categories.append({"category": category, "count": count})
                return {
                    "total_memories": profile_count + conversation_count,
                    "profile_memories": profile_count,
                    "conversation_memories": conversation_count,
                    "categories": categories,
                    "storage_size": os.path.getsize(self.db_path) if os.path.exists(self.db_path) else 0,
                }
