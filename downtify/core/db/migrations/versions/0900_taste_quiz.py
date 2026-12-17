"""Corá MP3 Revival: each account's taste quiz and weekly discovery.

Mirrors :class:`downtify.taste.store.TasteQuizStore`. Numbered 0900, far
from upstream Downtify's own migrations, so pulling upstream never
collides with it (the runner applies every pending version, in order).
"""

from __future__ import annotations

from downtify.core.db.core import Connection

DDL: list[str] = [
    """
    CREATE TABLE IF NOT EXISTS taste_quiz (
        user_id BIGINT PRIMARY KEY,
        answers_json TEXT NOT NULL DEFAULT '{}',
        answered_at TEXT NOT NULL DEFAULT '',
        dismissed_at TEXT NOT NULL DEFAULT '',
        auto_enabled BIGINT NOT NULL DEFAULT 0,
        weekly_limit BIGINT NOT NULL DEFAULT 50,
        last_run_at TEXT NOT NULL DEFAULT '',
        suggestions_json TEXT NOT NULL DEFAULT '',
        suggestions_at TEXT NOT NULL DEFAULT '',
        updated_at TEXT NOT NULL DEFAULT ''
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS taste_queued (
        user_id BIGINT NOT NULL,
        song_key TEXT NOT NULL,
        song_id TEXT NOT NULL DEFAULT '',
        title TEXT NOT NULL DEFAULT '',
        artist TEXT NOT NULL DEFAULT '',
        queued_at TEXT NOT NULL,
        PRIMARY KEY (user_id, song_key)
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS taste_queued_when
        ON taste_queued (user_id, queued_at)
    """,
]


def up(conn: Connection) -> None:
    for stmt in DDL:
        conn.execute(stmt)
