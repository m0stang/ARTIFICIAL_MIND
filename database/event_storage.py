import sqlite3
from contextlib import contextmanager
import json
from pathlib import Path
from datetime import datetime, timezone, timedelta
from uuid import uuid4


class EventStorage:

    def __init__(self, db_path="database/events.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()
        self._initialize_mind_state()

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.db_path, timeout=10)
        try:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute("PRAGMA busy_timeout=10000")
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self):
        with self.connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    event_id TEXT PRIMARY KEY,
                    event_type TEXT NOT NULL,
                    conversation_id TEXT NOT NULL,
                    priority INTEGER NOT NULL,
                    timestamp TEXT NOT NULL,
                    status TEXT NOT NULL,
                    event_data TEXT NOT NULL
                )
            """)

            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_events_conversation
                ON events(conversation_id, timestamp)
            """)

            db.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    conversation_id TEXT PRIMARY KEY,
                    started_at TEXT NOT NULL,
                    last_activity TEXT NOT NULL,
                    event_count INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'active'
                )
            """)

    def save(self, event):
        with self.connect() as db:

            cursor = db.execute("""
                INSERT OR IGNORE INTO events
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                event["event_id"],
                event["event_type"],
                event["conversation_id"],
                event["priority"],
                event["timestamp"],
                event["status"],
                json.dumps(event, ensure_ascii=False)
            ))

            if cursor.rowcount == 1:
                conversation_id = event["conversation_id"]
                timestamp = event["timestamp"]

                db.execute("""
                    INSERT OR IGNORE INTO conversations
                    (conversation_id, started_at, last_activity,
                     event_count, status)
                    VALUES (?, ?, ?, 0, 'active')
                """, (conversation_id, timestamp, timestamp))

                db.execute("""
                    UPDATE conversations
                    SET last_activity = ?,
                        event_count = event_count + 1
                    WHERE conversation_id = ?
                      AND status = 'active'
                """, (timestamp, conversation_id))

                return True

            return False

    def _has_queue_claim(self, db, event_id, claim_token):
        if not claim_token:
            return False

        row = db.execute("""
            SELECT 1
            FROM event_queue
            WHERE event_id = ?
              AND status = 'processing'
              AND claim_token = ?
        """, (event_id, claim_token)).fetchone()

        return row is not None

    def _save_event_record(self, db, event):
        cursor = db.execute("""
            INSERT OR IGNORE INTO events
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            event["event_id"],
            event["event_type"],
            event["conversation_id"],
            event["priority"],
            event["timestamp"],
            event["status"],
            json.dumps(event, ensure_ascii=False)
        ))

        if cursor.rowcount == 1:
            conversation_id = event["conversation_id"]
            timestamp = event["timestamp"]

            db.execute("""
                INSERT OR IGNORE INTO conversations
                (conversation_id, started_at, last_activity,
                 event_count, status)
                VALUES (?, ?, ?, 0, 'active')
            """, (conversation_id, timestamp, timestamp))

            db.execute("""
                UPDATE conversations
                SET last_activity = ?,
                    event_count = event_count + 1
                WHERE conversation_id = ?
                  AND status = 'active'
            """, (timestamp, conversation_id))

            return True

        cursor = db.execute("""
            UPDATE events
            SET event_type = ?,
                conversation_id = ?,
                priority = ?,
                timestamp = ?,
                status = ?,
                event_data = ?
            WHERE event_id = ?
        """, (
            event["event_type"],
            event["conversation_id"],
            event["priority"],
            event["timestamp"],
            event["status"],
            json.dumps(event, ensure_ascii=False),
            event["event_id"]
        ))

        return cursor.rowcount == 1

    def save_or_update_event(self, event, claim_token=None):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")

            if claim_token is not None:
                if not self._has_queue_claim(
                    db, event["event_id"], claim_token
                ):
                    db.rollback()
                    return False

            saved = self._save_event_record(db, event)

            if not saved:
                db.rollback()

            return saved

    def finalize_direct_event(self, event):
        event_id = event.get("event_id")

        if not isinstance(event_id, str) or not event_id:
            return False

        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")

            if not self._save_event_record(db, event):
                db.rollback()
                return False

            if event.get("status") == "processed":
                cursor = db.execute("""
                    UPDATE event_recovery
                    SET status = 'completed',
                        next_retry = NULL
                    WHERE event_id = ?
                      AND status = 'pending'
                """, (event_id,))

                if cursor.rowcount != 1:
                    db.rollback()
                    return False

            return True

    def finalize_queued_event(self, event, claim_token):
        if not claim_token:
            return False

        event_id = event.get("event_id")
        if not isinstance(event_id, str) or not event_id:
            return False

        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")

            if not self._has_queue_claim(db, event_id, claim_token):
                db.rollback()
                return False

            if not self._save_event_record(db, event):
                db.rollback()
                return False

            if event.get("status") == "processed":
                cursor = db.execute("""
                    UPDATE event_recovery
                    SET status = 'completed',
                        next_retry = NULL
                    WHERE event_id = ?
                      AND status = 'pending'
                """, (event_id,))

                if cursor.rowcount != 1:
                    db.rollback()
                    return False

            cursor = db.execute("""
                DELETE FROM event_queue
                WHERE event_id = ?
                  AND status = 'processing'
                  AND claim_token = ?
            """, (event_id, claim_token))

            if cursor.rowcount != 1:
                db.rollback()
                return False

            return True

    def update_event(self, event):
        """Update an existing event without incrementing conversation count."""
        with self.connect() as db:
            cursor = db.execute("""
                UPDATE events
                SET event_type = ?,
                    conversation_id = ?,
                    priority = ?,
                    timestamp = ?,
                    status = ?,
                    event_data = ?
                WHERE event_id = ?
            """, (
                event["event_type"],
                event["conversation_id"],
                event["priority"],
                event["timestamp"],
                event["status"],
                json.dumps(event, ensure_ascii=False),
                event["event_id"]
            ))

        return cursor.rowcount == 1

    def get_history(self, conversation_id, limit=100):
        with self.connect() as db:
            rows = db.execute("""
                SELECT event_data FROM events
                WHERE conversation_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
            """, (conversation_id, limit)).fetchall()

        return [
            json.loads(row[0])
            for row in reversed(rows)
        ]

    def event_exists(self, event_id):
        with self.connect() as db:
            row = db.execute(
                "SELECT 1 FROM events WHERE event_id = ?",
                (event_id,)
            ).fetchone()

        return row is not None

    def create_conversation(self, conversation_id):
        now = datetime.now().isoformat()

        with self.connect() as db:
            db.execute("""
                INSERT OR IGNORE INTO conversations
                (conversation_id, started_at, last_activity,
                 event_count, status)
                VALUES (?, ?, ?, 0, 'active')
            """, (conversation_id, now, now))

        return True

    def update_conversation_activity(self, conversation_id):
        now = datetime.now().isoformat()

        with self.connect() as db:
            db.execute("""
                UPDATE conversations
                SET last_activity = ?,
                    event_count = event_count + 1
                WHERE conversation_id = ?
                  AND status = 'active'
            """, (now, conversation_id))

        return True

    def get_conversation(self, conversation_id):
        with self.connect() as db:
            db.row_factory = sqlite3.Row
            row = db.execute("""
                SELECT * FROM conversations
                WHERE conversation_id = ?
            """, (conversation_id,)).fetchone()

        return dict(row) if row else None


    def end_conversation(self, conversation_id):
        with self.connect() as db:
            cursor = db.execute("""
                UPDATE conversations
                SET status = 'ended'
                WHERE conversation_id = ?
                  AND status = 'active'
            """, (conversation_id,))

        return cursor.rowcount == 1


    def reopen_conversation(self, conversation_id):
        now = datetime.now().isoformat()

        with self.connect() as db:
            cursor = db.execute("""
                UPDATE conversations
                SET status = 'active',
                    last_activity = ?
                WHERE conversation_id = ?
                  AND status = 'ended'
            """, (now, conversation_id))

        return cursor.rowcount == 1


    def initialize_recovery(self):
        with self.connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS event_recovery (
                    event_id TEXT PRIMARY KEY,
                    attempts INTEGER DEFAULT 0,
                    last_error TEXT,
                    next_retry TEXT,
                    status TEXT DEFAULT 'pending',
                    event_type TEXT,
                    conversation_id TEXT,
                    priority INTEGER,
                    payload TEXT,
                    successful_handlers TEXT DEFAULT '[]'
                )
            """)

            existing = {
                row[1] for row in
                db.execute("PRAGMA table_info(event_recovery)")
            }

            columns = {
                "event_type": "TEXT",
                "conversation_id": "TEXT",
                "priority": "INTEGER",
                "payload": "TEXT",
                "successful_handlers": "TEXT DEFAULT '[]'"
            }

            for name, definition in columns.items():
                if name not in existing:
                    db.execute(
                        f"ALTER TABLE event_recovery ADD COLUMN "
                        f"{name} {definition}"
                    )

            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_event_recovery_due
                ON event_recovery(status, next_retry)
            """)

    def save_recovery_state(self, event_id, attempts, error,
                            next_retry=None, status="pending"):
        with self.connect() as db:
            db.execute("""
                INSERT INTO event_recovery
                (event_id, attempts, last_error, next_retry, status)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(event_id) DO UPDATE SET
                    attempts = excluded.attempts,
                    last_error = excluded.last_error,
                    next_retry = excluded.next_retry,
                    status = excluded.status
            """, (event_id, attempts, str(error), next_retry, status))

        return True

    def get_recovery_state(self, event_id):
        with self.connect() as db:
            db.row_factory = sqlite3.Row
            row = db.execute("""
                SELECT * FROM event_recovery
                WHERE event_id = ?
            """, (event_id,)).fetchone()

        return dict(row) if row else None


    def get_due_retries(self, now=None):
        now = now or datetime.now(timezone.utc).isoformat()

        with self.connect() as db:
            rows = db.execute("""
                SELECT event_id, attempts, last_error,
                       next_retry, status
                FROM event_recovery
                WHERE status = 'pending'
                  AND (next_retry IS NULL OR next_retry <= ?)
                ORDER BY next_retry
            """, (now,)).fetchall()

        return [
            {
                "event_id": row[0],
                "attempts": row[1],
                "last_error": row[2],
                "next_retry": row[3],
                "status": row[4]
            }
            for row in rows
        ]


    def save_recovery_event(
        self, event, attempts, error,
        successful_handlers, next_retry, status="pending",
        claim_token=None
    ):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")

            if claim_token is not None:
                if not self._has_queue_claim(
                    db, event["event_id"], claim_token
                ):
                    db.rollback()
                    return False

            db.execute("""
                INSERT INTO event_recovery (
                    event_id, attempts, last_error, next_retry,
                    status, event_type, conversation_id,
                    priority, payload, successful_handlers
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(event_id) DO UPDATE SET
                    attempts = excluded.attempts,
                    last_error = excluded.last_error,
                    next_retry = excluded.next_retry,
                    status = excluded.status,
                    event_type = excluded.event_type,
                    conversation_id = excluded.conversation_id,
                    priority = excluded.priority,
                    payload = excluded.payload,
                    successful_handlers = excluded.successful_handlers
            """, (
                event["event_id"],
                attempts,
                str(error),
                next_retry,
                status,
                event["event_type"],
                event["conversation_id"],
                event["priority"],
                json.dumps(event.get("payload", {}), ensure_ascii=False),
                json.dumps(successful_handlers)
            ))

        return True

    def discard_queued_recovery(
        self, event_id, claim_token, error=None
    ):
        if not claim_token:
            return False

        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")

            if not self._has_queue_claim(
                db, event_id, claim_token
            ):
                db.rollback()
                return False

            row = db.execute("""
                SELECT status
                FROM event_recovery
                WHERE event_id = ?
            """, (event_id,)).fetchone()

            if row is None:
                outcome = "recovery_state_missing"
            elif row[0] == "pending" and error is not None:
                cursor = db.execute("""
                    UPDATE event_recovery
                    SET status = 'failed',
                        last_error = ?,
                        next_retry = NULL
                    WHERE event_id = ?
                      AND status = 'pending'
                """, (str(error), event_id))

                if cursor.rowcount != 1:
                    db.rollback()
                    return False

                outcome = "recovery_invalid"
            else:
                outcome = "recovery_not_pending"

            cursor = db.execute("""
                DELETE FROM event_queue
                WHERE event_id = ?
                  AND status = 'processing'
                  AND claim_token = ?
            """, (event_id, claim_token))

            if cursor.rowcount != 1:
                db.rollback()
                return False

            return outcome

    def get_recovery_events(self, now=None):
        now = now or datetime.now(timezone.utc).isoformat()

        with self.connect() as db:
            rows = db.execute("""
                SELECT * FROM event_recovery
                WHERE status = 'pending'
                  AND (next_retry IS NULL OR next_retry <= ?)
                ORDER BY next_retry
            """, (now,)).fetchall()

            columns = [
                item[1] for item in
                db.execute("PRAGMA table_info(event_recovery)")
            ]

        return [
            dict(zip(columns, row))
            for row in rows
        ]


    def complete_recovery(self, event_id):
        with self.connect() as db:
            cursor = db.execute("""
                UPDATE event_recovery
                SET status = 'completed',
                    next_retry = NULL
                WHERE event_id = ?
                  AND status = 'pending'
            """, (event_id,))

        return cursor.rowcount == 1


    def quarantine_pending_recovery(self, event_id, error):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")

            queued = db.execute("""
                SELECT 1 FROM event_queue
                WHERE event_id = ?
                LIMIT 1
            """, (event_id,)).fetchone()

            if queued is not None:
                return "queue_present"

            cursor = db.execute("""
                UPDATE event_recovery
                SET status = 'failed',
                    last_error = ?,
                    next_retry = NULL
                WHERE event_id = ?
                  AND status = 'pending'
            """, (str(error), event_id))

            if cursor.rowcount == 1:
                return "quarantined"

            row = db.execute("""
                SELECT status FROM event_recovery
                WHERE event_id = ?
            """, (event_id,)).fetchone()

            return "missing" if row is None else "not_pending"

    def requeue_failed_recovery(self, event_id):
        with self.connect() as db:
            cursor = db.execute("""
                UPDATE event_recovery
                SET status = 'pending',
                    attempts = 0,
                    last_error = NULL,
                    next_retry = ?
                WHERE event_id = ? AND status = 'failed'
            """, (
                datetime.now(timezone.utc).isoformat(),
                event_id
            ))

        return cursor.rowcount == 1

    def get_failed_events(self, limit=100):
        with self.connect() as db:
            rows = db.execute("""
                SELECT * FROM event_recovery
                WHERE status = 'failed'
                ORDER BY event_id DESC
                LIMIT ?
            """, (limit,)).fetchall()

            columns = [
                item[1] for item in
                db.execute("PRAGMA table_info(event_recovery)")
            ]

        return [dict(zip(columns, row)) for row in rows]

    def get_pending_recovery_events(self):
        with self.connect() as db:
            rows = db.execute("""
                SELECT * FROM event_recovery
                WHERE status = 'pending'
                ORDER BY next_retry
            """).fetchall()

            columns = [
                item[1] for item in
                db.execute("PRAGMA table_info(event_recovery)")
            ]

        return [dict(zip(columns, row)) for row in rows]


    def initialize_queue(self):
        with self.connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS event_queue (
                    event_id TEXT PRIMARY KEY,
                    event_type TEXT NOT NULL,
                    conversation_id TEXT NOT NULL,
                    priority INTEGER NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    claimed_at TEXT,
                    claim_token TEXT
                )
            """)

            columns = {
                row[1]
                for row in db.execute(
                    "PRAGMA table_info(event_queue)"
                ).fetchall()
            }

            if "claim_token" not in columns:
                db.execute("""
                    ALTER TABLE event_queue
                    ADD COLUMN claim_token TEXT
                """)

            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_event_queue_order
                ON event_queue(status, priority DESC, created_at ASC)
            """)

    def enqueue_event(self, event, max_size=1000):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")

            existing = db.execute("""
                SELECT 1 FROM event_queue WHERE event_id = ?
            """, (event["event_id"],)).fetchone()

            if existing:
                return "duplicate"

            count = db.execute("""
                SELECT COUNT(*) FROM event_queue
            """).fetchone()[0]

            if count >= max_size:
                return "full"

            db.execute("""
                INSERT INTO event_queue
                (event_id, event_type, conversation_id, priority,
                 payload, created_at, status)
                VALUES (?, ?, ?, ?, ?, ?, 'pending')
            """, (
                event["event_id"],
                event["event_type"],
                event["conversation_id"],
                event["priority"],
                json.dumps(event.get("payload", {}), ensure_ascii=False),
                datetime.now(timezone.utc).isoformat()
            ))

        return "inserted"

    def claim_next_event(self, now=None):
        now = now or datetime.now(timezone.utc)
        lease_limit = (now - timedelta(minutes=5)).isoformat()
        claimed_at = now.isoformat()
        claim_token = str(uuid4())

        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")

            # Recover expired or legacy processing claims.
            db.execute("""
                UPDATE event_queue
                SET status = 'pending',
                    claimed_at = NULL,
                    claim_token = NULL
                WHERE status = 'processing'
                  AND (claimed_at IS NULL OR claimed_at <= ?)
            """, (lease_limit,))

            row = db.execute("""
                SELECT event_id, event_type, conversation_id,
                       priority, payload
                FROM event_queue
                WHERE status = 'pending'
                ORDER BY priority DESC, created_at ASC
                LIMIT 1
            """).fetchone()

            if row is None:
                return None

            cursor = db.execute("""
                UPDATE event_queue
                SET status = 'processing',
                    claimed_at = ?,
                    claim_token = ?
                WHERE event_id = ?
                  AND status = 'pending'
            """, (claimed_at, claim_token, row[0]))

            if cursor.rowcount != 1:
                return None

            return {
                "event_id": row[0],
                "event_type": row[1],
                "conversation_id": row[2],
                "priority": row[3],
                "payload": json.loads(row[4]),
                "claim_token": claim_token
            }

    def complete_queued_event(self, event_id, claim_token):
        if not claim_token:
            return False

        with self.connect() as db:
            cursor = db.execute("""
                DELETE FROM event_queue
                WHERE event_id = ?
                  AND status = 'processing'
                  AND claim_token = ?
            """, (event_id, claim_token))

        return cursor.rowcount == 1

    def release_queued_event(self, event_id, claim_token):
        if not claim_token:
            return False

        with self.connect() as db:
            cursor = db.execute("""
                UPDATE event_queue
                SET status = 'pending',
                    claimed_at = NULL,
                    claim_token = NULL
                WHERE event_id = ?
                  AND status = 'processing'
                  AND claim_token = ?
            """, (event_id, claim_token))

        return cursor.rowcount == 1

    def renew_queued_event(self, event_id, claim_token, now=None):
        if not claim_token:
            return False

        claimed_at = (
            now or datetime.now(timezone.utc)
        ).isoformat()

        with self.connect() as db:
            cursor = db.execute("""
                UPDATE event_queue
                SET claimed_at = ?
                WHERE event_id = ?
                  AND status = 'processing'
                  AND claim_token = ?
            """, (claimed_at, event_id, claim_token))

        return cursor.rowcount == 1

    def get_queue_size(self):
        with self.connect() as db:
            row = db.execute("""
                SELECT COUNT(*) FROM event_queue
            """).fetchone()

        return row[0]

    def get_event_statistics(self):
        with self.connect() as db:
            rows = db.execute("""
                SELECT status, COUNT(*)
                FROM event_recovery
                GROUP BY status
            """).fetchall()

            queue_count = db.execute("""
                SELECT COUNT(*)
                FROM event_queue
            """).fetchone()[0]

        stats = {
            "pending": 0,
            "failed": 0,
            "completed": 0,
            "queue": queue_count
        }

        for status, count in rows:
            if status in stats:
                stats[status] = count

        return stats

    def _initialize_mind_state(self):
        with self.connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS mind_state (
                    singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
                    snapshot_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)

            db.execute("""
                CREATE TABLE IF NOT EXISTS event_effects (
                    event_id TEXT NOT NULL,
                    effect_id TEXT NOT NULL,
                    committed_at TEXT NOT NULL,
                    PRIMARY KEY (event_id, effect_id)
                )
            """)

    def save_mind_state(
        self, snapshot, event_id=None, effect_id=None
    ):
        if not isinstance(snapshot, dict):
            raise TypeError("Mind snapshot must be a dictionary")

        if (event_id is None) != (effect_id is None):
            raise ValueError(
                "event_id and effect_id must be supplied together"
            )

        payload = json.dumps(
            snapshot,
            ensure_ascii=False,
            allow_nan=False
        )
        now = datetime.now(timezone.utc).isoformat()

        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")

            if event_id is not None:
                cursor = db.execute("""
                    INSERT OR IGNORE INTO event_effects
                    (event_id, effect_id, committed_at)
                    VALUES (?, ?, ?)
                """, (event_id, effect_id, now))

                if cursor.rowcount != 1:
                    db.rollback()
                    return False

            db.execute("""
                INSERT INTO mind_state
                    (singleton, snapshot_json, updated_at)
                VALUES (1, ?, ?)
                ON CONFLICT(singleton) DO UPDATE SET
                    snapshot_json = excluded.snapshot_json,
                    updated_at = excluded.updated_at
            """, (payload, now))

        return True

    def load_mind_state(self):
        with self.connect() as db:
            row = db.execute("""
                SELECT snapshot_json, updated_at
                FROM mind_state
                WHERE singleton = 1
            """).fetchone()

        if row is None:
            return None

        snapshot = json.loads(row["snapshot_json"]) if isinstance(
            row, sqlite3.Row
        ) else json.loads(row[0])

        return {
            "snapshot": snapshot,
            "updated_at": row["updated_at"] if isinstance(
                row, sqlite3.Row
            ) else row[1]
        }

    def mind_effect_exists(self, event_id, effect_id):
        with self.connect() as db:
            row = db.execute("""
                SELECT 1
                FROM event_effects
                WHERE event_id = ? AND effect_id = ?
            """, (event_id, effect_id)).fetchone()

        return row is not None

    def close(self):
        pass
