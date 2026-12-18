import os
import sqlite3
import uuid

from contextlib import contextmanager
from datetime import datetime, timezone

from app.core.config import settings


def now():
    return datetime.now(timezone.utc).isoformat()


class ConversationStorage:

    def __init__(self):
        self.path = settings.rag_data_dir / "conversations.db"

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True,
            mode=0o700,
        )

        fd = os.open(
            self.path,
            os.O_CREAT | os.O_RDWR,
            0o600,
        )
        os.close(fd)
        os.chmod(self.path, 0o600)

        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    model TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL
                        CHECK(role IN ('user', 'assistant')),
                    content TEXT NOT NULL,
                    model TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(conversation_id)
                        REFERENCES conversations(id)
                        ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS
                    idx_conversation_messages
                ON messages(conversation_id, id);

                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );

                INSERT OR IGNORE INTO settings
                    (key, value)
                VALUES ('history_enabled', 'false');
            """)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row

        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA secure_delete = ON")

        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def is_enabled(self):
        return False

    def set_enabled(self, enabled):
        if enabled:
            raise ValueError("Automatic saving is disabled.")
        return False

    def list_conversations(self, query="", limit=100):
        pattern = (
            "%"
            + query.replace("\\", "\\\\")
                   .replace("%", "\\%")
                   .replace("_", "\\_")
            + "%"
        )

        with self.connect() as db:
            rows = db.execute("""
                SELECT c.*,
                    (
                        SELECT COUNT(*)
                        FROM messages m
                        WHERE m.conversation_id = c.id
                    ) AS message_count
                FROM conversations c
                WHERE c.title LIKE ? ESCAPE '\\'
                    OR EXISTS (
                        SELECT 1 FROM messages m
                        WHERE m.conversation_id = c.id
                        AND m.content LIKE ? ESCAPE '\\'
                    )
                ORDER BY c.updated_at DESC
                LIMIT ?
            """, (pattern, pattern, limit)).fetchall()

            return [dict(row) for row in rows]

    def get_conversation(self, conversation_id):
        with self.connect() as db:
            row = db.execute("""
                SELECT * FROM conversations
                WHERE id = ?
            """, (conversation_id,)).fetchone()

            if row is None:
                return None

            messages = db.execute("""
                SELECT id, role, content, model, created_at
                FROM messages
                WHERE conversation_id = ?
                ORDER BY id ASC
            """, (conversation_id,)).fetchall()

            return {
                **dict(row),
                "messages": [dict(item) for item in messages],
            }

    def save_turn(self, *args, **kwargs):
        raise ValueError(
            "Automatic conversation saving is disabled."
        )

    def save_conversation(
        self,
        conversation_id,
        messages,
        model,
        *,
        confirm=False,
    ):
        if confirm is not True:
            raise ValueError("Explicit saving consent is required.")

        conversation_id = str(uuid.UUID(str(conversation_id)))

        if not messages or len(messages) % 2 != 0:
            raise ValueError("Only completed conversations can be saved.")

        timestamp = now()

        title = " ".join(messages[0]["content"].split())

        if len(title) > 60:
            title = title[:57] + "..."

        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")

            existing = db.execute("""
                SELECT id FROM conversations WHERE id = ?
            """, (conversation_id,)).fetchone()

            if existing is None:
                db.execute("""
                    INSERT INTO conversations
                    (id, title, model, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    conversation_id,
                    title or "New conversation",
                    model,
                    timestamp,
                    timestamp,
                ))
            else:
                previous = db.execute("""
                    SELECT role, content FROM messages
                    WHERE conversation_id = ?
                    ORDER BY id ASC
                """, (conversation_id,)).fetchall()

                if len(messages) < len(previous):
                    raise ValueError("Saved conversation cannot be truncated.")

                for index, item in enumerate(previous):
                    if (
                        item["role"] != messages[index]["role"]
                        or item["content"] != messages[index]["content"]
                    ):
                        raise ValueError(
                            "Saved conversation content has changed."
                        )

            offset = 0 if existing is None else len(previous)

            for message in messages[offset:]:
                db.execute("""
                    INSERT INTO messages
                    (conversation_id, role, content, model, created_at)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    conversation_id,
                    message["role"],
                    message["content"],
                    (
                        message.get("model") or model
                        if message["role"] == "assistant"
                        else None
                    ),
                    timestamp,
                ))

            if offset < len(messages):
                db.execute("""
                    UPDATE conversations
                    SET model = ?, updated_at = ?
                    WHERE id = ?
                """, (
                    model,
                    timestamp,
                    conversation_id,
                ))

        return self.get_conversation(conversation_id)

    def rename(self, conversation_id, title):
        with self.connect() as db:
            result = db.execute("""
                UPDATE conversations
                SET title = ?, updated_at = ?
                WHERE id = ?
            """, (title, now(), conversation_id))

            return result.rowcount > 0

    def delete(self, conversation_id):
        with self.connect() as db:
            result = db.execute("""
                DELETE FROM conversations
                WHERE id = ?
            """, (conversation_id,))

            return result.rowcount > 0

    def clear(self):
        with self.connect() as db:
            db.execute("DELETE FROM conversations")
