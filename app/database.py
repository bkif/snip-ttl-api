"""Thread-safe SQLite storage with automatic TTL expiration and purge."""

from __future__ import annotations

import secrets
import sqlite3
import threading
import time
from typing import Any, Dict, Optional


class SnippetDatabase:
    def __init__(self, db_path: str = "snippets.db") -> None:
        self._db_path = db_path
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(self._db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS snippets (
                    id TEXT PRIMARY KEY,
                    content TEXT NOT NULL,
                    language TEXT NOT NULL,
                    burn_after_read INTEGER NOT NULL,
                    created_at REAL NOT NULL,
                    expires_at REAL NOT NULL
                )
                """
            )
            self._conn.commit()

    def purge_expired(self, now: Optional[float] = None) -> int:
        ts = now if now is not None else time.time()
        with self._lock:
            cur = self._conn.execute(
                "DELETE FROM snippets WHERE expires_at <= ?",
                (ts,),
            )
            self._conn.commit()
            return cur.rowcount

    def create_snippet(
        self,
        content: str,
        language: str,
        ttl_seconds: int,
        burn_after_read: bool,
    ) -> Dict[str, Any]:
        snippet_id = secrets.token_urlsafe(8)
        now = time.time()
        expires_at = now + ttl_seconds
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO snippets (id, content, language, burn_after_read, created_at, expires_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (snippet_id, content, language, int(burn_after_read), now, expires_at),
            )
            self._conn.commit()
        return {
            "id": snippet_id,
            "language": language,
            "burn_after_read": burn_after_read,
            "created_at": now,
            "expires_at": expires_at,
        }

    def get_snippet(self, snippet_id: str) -> tuple[str, Optional[Dict[str, Any]]]:
        """Return ('ok', row), ('expired', None), or ('not_found', None)."""
        now = time.time()
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM snippets WHERE id = ?",
                (snippet_id,),
            ).fetchone()

            if row is None:
                return ("not_found", None)

            if row["expires_at"] <= now:
                self._conn.execute("DELETE FROM snippets WHERE id = ?", (snippet_id,))
                self._conn.commit()
                return ("expired", None)

            data = {
                "id": row["id"],
                "content": row["content"],
                "language": row["language"],
                "burn_after_read": bool(row["burn_after_read"]),
                "created_at": row["created_at"],
                "expires_at": row["expires_at"],
            }

            if data["burn_after_read"]:
                self._conn.execute("DELETE FROM snippets WHERE id = ?", (snippet_id,))
                self._conn.commit()

            return ("ok", data)

    def delete_snippet(self, snippet_id: str) -> bool:
        with self._lock:
            cur = self._conn.execute(
                "DELETE FROM snippets WHERE id = ?",
                (snippet_id,),
            )
            self._conn.commit()
            return cur.rowcount > 0

    def close(self) -> None:
        with self._lock:
            self._conn.close()
