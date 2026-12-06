import sqlite3
import json
from pathlib import Path
from datetime import datetime


class MemoryStorage:
    def __init__(self, db_path="data/memory.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        self.connection = sqlite3.connect(
            str(self.db_path),
            check_same_thread=False
        )

        self.connection.row_factory = sqlite3.Row
        self._initialize()

    def _initialize(self):
        with self.connection:
            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    memory_type TEXT NOT NULL,
                    content TEXT NOT NULL,
                    context TEXT NOT NULL,
                    importance REAL NOT NULL DEFAULT 50,
                    created_at TEXT NOT NULL
                )
            """)

            self.connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_memory_type
                ON memories(memory_type)
            """)

    def save(
        self,
        memory_type,
        content,
        context=None,
        importance=50
    ):
        if not isinstance(memory_type, str) or not memory_type.strip():
            raise ValueError("Memory type is required")

        if not isinstance(content, dict):
            raise TypeError("Memory content must be a dictionary")

        if context is None:
            context = {}

        if not isinstance(context, dict):
            raise TypeError("Memory context must be a dictionary")

        if (
            not isinstance(importance, (int, float))
            or isinstance(importance, bool)
            or not 0 <= importance <= 100
        ):
            raise ValueError("Importance must be between 0 and 100")

        created_at = datetime.now().isoformat()

        with self.connection:
            cursor = self.connection.execute("""
                INSERT INTO memories (
                    memory_type,
                    content,
                    context,
                    importance,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                memory_type,
                json.dumps(content),
                json.dumps(context),
                importance,
                created_at
            ))

        return cursor.lastrowid

    def get(self, memory_id):
        row = self.connection.execute(
            "SELECT * FROM memories WHERE id = ?",
            (memory_id,)
        ).fetchone()

        return self._deserialize(row)

    def get_all(self, limit=100):
        rows = self.connection.execute("""
            SELECT * FROM memories
            ORDER BY id DESC
            LIMIT ?
        """, (limit,)).fetchall()

        return [self._deserialize(row) for row in rows]

    def get_by_type(self, memory_type, limit=100):
        rows = self.connection.execute("""
            SELECT * FROM memories
            WHERE memory_type = ?
            ORDER BY id DESC
            LIMIT ?
        """, (memory_type, limit)).fetchall()

        return [self._deserialize(row) for row in rows]

    def _deserialize(self, row):
        if row is None:
            return None

        return {
            "id": row["id"],
            "memory_type": row["memory_type"],
            "content": json.loads(row["content"]),
            "context": json.loads(row["context"]),
            "importance": row["importance"],
            "created_at": row["created_at"]
        }

    def delete(self, memory_id):
        with self.connection:
            cursor = self.connection.execute(
                "DELETE FROM memories WHERE id = ?",
                (memory_id,)
            )

        return cursor.rowcount > 0

    def close(self):
        self.connection.close()
