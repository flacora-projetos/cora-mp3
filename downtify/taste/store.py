"""Each account's quiz answers and weekly-discovery choices.

Two tables in the library database, every row keyed by the account's
user id - one account never reads or changes another's:

* ``taste_quiz`` - the answers (JSON, see
  :func:`downtify.taste.catalog.clean_answers`), when they were given or
  put off ("answer later"), whether the weekly download is on and its
  limit, when it last ran, and the last suggestions built (a cache, so
  opening the page doesn't cost a round of Deezer requests);
* ``taste_queued`` - every song the weekly discovery queued for the
  account, so a song is never queued twice and the weekly limit counts
  what was queued in the last seven days.

SQLite gets its schema here; PostgreSQL from migration ``0900``.
"""

from __future__ import annotations

import json
from contextlib import AbstractContextManager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable, Optional

from downtify.core.db.config import Dialect
from downtify.core.db.core import Connection, Database, as_database
from downtify.taste.catalog import clean_answers, empty_answers

#: Songs queued per week when the account hasn't chosen.
DEFAULT_WEEKLY_LIMIT = 50
MIN_WEEKLY_LIMIT = 1
MAX_WEEKLY_LIMIT = 50
#: The weekly limit's window.
WEEK = timedelta(days=7)

SQLITE_DDL = """
    CREATE TABLE IF NOT EXISTS taste_quiz (
        user_id INTEGER PRIMARY KEY,
        answers_json TEXT NOT NULL DEFAULT '{}',
        answered_at TEXT NOT NULL DEFAULT '',
        dismissed_at TEXT NOT NULL DEFAULT '',
        auto_enabled INTEGER NOT NULL DEFAULT 0,
        weekly_limit INTEGER NOT NULL DEFAULT 50,
        last_run_at TEXT NOT NULL DEFAULT '',
        suggestions_json TEXT NOT NULL DEFAULT '',
        suggestions_at TEXT NOT NULL DEFAULT '',
        updated_at TEXT NOT NULL DEFAULT ''
    );
    CREATE TABLE IF NOT EXISTS taste_queued (
        user_id INTEGER NOT NULL,
        song_key TEXT NOT NULL,
        song_id TEXT NOT NULL DEFAULT '',
        title TEXT NOT NULL DEFAULT '',
        artist TEXT NOT NULL DEFAULT '',
        queued_at TEXT NOT NULL,
        PRIMARY KEY (user_id, song_key)
    );
    CREATE INDEX IF NOT EXISTS taste_queued_when
        ON taste_queued (user_id, queued_at);
"""


def _now() -> datetime:
    return datetime.now(timezone.utc)


def clean_limit(value: Any) -> Optional[int]:
    if isinstance(value, bool):
        return None
    try:
        limit = int(value)
    except (TypeError, ValueError):
        return None
    return limit if MIN_WEEKLY_LIMIT <= limit <= MAX_WEEKLY_LIMIT else None


def _parse(value: Any) -> Optional[datetime]:
    try:
        parsed = datetime.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _load_json(text: Any, default: Any) -> Any:
    try:
        return json.loads(text) if text else default
    except (TypeError, ValueError):
        return default


class TasteQuizStore:
    """``taste_quiz`` and ``taste_queued``, per account."""

    def __init__(self, path_or_db: str | Path | Database) -> None:
        self.db = as_database(path_or_db, 'library')
        if self.db.dialect is Dialect.SQLITE:
            with self._connect() as conn:
                conn.executescript(SQLITE_DDL)

    def _connect(self) -> AbstractContextManager[Connection]:
        return self.db.connect()

    @staticmethod
    def _ensure(conn: Connection, user_id: int) -> None:
        conn.execute(
            'INSERT INTO taste_quiz (user_id, updated_at) VALUES (?, ?) '
            'ON CONFLICT (user_id) DO NOTHING',
            (int(user_id), _now().isoformat()),
        )

    # Reading

    def get(self, user_id: int) -> dict[str, Any]:
        """The account's quiz: answers, state and discovery choices."""

        with self._connect() as conn:
            row = conn.execute(
                'SELECT * FROM taste_quiz WHERE user_id = ?', (int(user_id),)
            ).fetchone()
        if row is None:
            return {
                'answers': empty_answers(),
                'answered_at': '',
                'dismissed_at': '',
                'auto_enabled': False,
                'weekly_limit': DEFAULT_WEEKLY_LIMIT,
                'last_run_at': '',
            }
        return {
            'answers': clean_answers(_load_json(row['answers_json'], {})),
            'answered_at': row['answered_at'] or '',
            'dismissed_at': row['dismissed_at'] or '',
            'auto_enabled': bool(row['auto_enabled']),
            'weekly_limit': clean_limit(row['weekly_limit'])
            or DEFAULT_WEEKLY_LIMIT,
            'last_run_at': row['last_run_at'] or '',
        }

    def auto_users(self) -> list[int]:
        """Accounts with the weekly download on and a quiz answered."""

        with self._connect() as conn:
            rows = conn.execute(
                'SELECT user_id FROM taste_quiz WHERE auto_enabled = 1 '
                "AND answered_at <> '' ORDER BY user_id"
            ).fetchall()
        return [int(row['user_id']) for row in rows]

    # Writing

    def save_answers(
        self, user_id: int, payload: Any, now: Optional[datetime] = None
    ) -> dict[str, Any]:
        """Keep a finished quiz (validated). Old suggestions are dropped:
        they came from the old answers."""

        answers = clean_answers(payload)
        stamp = (now or _now()).isoformat()
        with self._connect() as conn:
            self._ensure(conn, user_id)
            conn.execute(
                'UPDATE taste_quiz SET answers_json = ?, answered_at = ?, '
                "dismissed_at = '', suggestions_json = '', "
                "suggestions_at = '', updated_at = ? WHERE user_id = ?",
                (json.dumps(answers), stamp, stamp, int(user_id)),
            )
        return answers

    def dismiss(self, user_id: int, now: Optional[datetime] = None) -> None:
        """ "Answer later": the quiz isn't offered on its own again."""

        stamp = (now or _now()).isoformat()
        with self._connect() as conn:
            self._ensure(conn, user_id)
            conn.execute(
                'UPDATE taste_quiz SET dismissed_at = ?, updated_at = ? '
                'WHERE user_id = ?',
                (stamp, stamp, int(user_id)),
            )

    def set_discovery(
        self,
        user_id: int,
        *,
        auto_enabled: Optional[bool] = None,
        weekly_limit: Optional[int] = None,
    ) -> dict[str, Any]:
        current = self.get(user_id)
        enabled = (
            current['auto_enabled']
            if not isinstance(auto_enabled, bool)
            else auto_enabled
        )
        limit = clean_limit(weekly_limit) or current['weekly_limit']
        with self._connect() as conn:
            self._ensure(conn, user_id)
            conn.execute(
                'UPDATE taste_quiz SET auto_enabled = ?, weekly_limit = ?, '
                'updated_at = ? WHERE user_id = ?',
                (int(enabled), limit, _now().isoformat(), int(user_id)),
            )
        return {'auto_enabled': enabled, 'weekly_limit': limit}

    def mark_run(self, user_id: int, now: Optional[datetime] = None) -> None:
        with self._connect() as conn:
            self._ensure(conn, user_id)
            conn.execute(
                'UPDATE taste_quiz SET last_run_at = ? WHERE user_id = ?',
                ((now or _now()).isoformat(), int(user_id)),
            )

    def run_due(self, user_id: int, now: Optional[datetime] = None) -> bool:
        """Whether a week has passed since the last weekly run."""

        last = _parse(self.get(user_id)['last_run_at'])
        return last is None or (now or _now()) - last >= WEEK

    # Suggestions cache

    def cached_suggestions(
        self, user_id: int
    ) -> Optional[tuple[dict[str, Any], datetime]]:
        with self._connect() as conn:
            row = conn.execute(
                'SELECT suggestions_json, suggestions_at FROM taste_quiz '
                'WHERE user_id = ?',
                (int(user_id),),
            ).fetchone()
        if row is None or not row['suggestions_json']:
            return None
        when = _parse(row['suggestions_at'])
        data = _load_json(row['suggestions_json'], None)
        if when is None or not isinstance(data, dict):
            return None
        return data, when

    def save_suggestions(
        self,
        user_id: int,
        suggestions: dict[str, Any],
        now: Optional[datetime] = None,
    ) -> None:
        with self._connect() as conn:
            self._ensure(conn, user_id)
            conn.execute(
                'UPDATE taste_quiz SET suggestions_json = ?, '
                'suggestions_at = ? WHERE user_id = ?',
                (
                    json.dumps(suggestions),
                    (now or _now()).isoformat(),
                    int(user_id),
                ),
            )

    # Songs already queued

    def queued_keys(self, user_id: int) -> set[str]:
        with self._connect() as conn:
            rows = conn.execute(
                'SELECT song_key FROM taste_queued WHERE user_id = ?',
                (int(user_id),),
            ).fetchall()
        return {row['song_key'] for row in rows}

    def queued_this_week(
        self, user_id: int, now: Optional[datetime] = None
    ) -> int:
        since = ((now or _now()) - WEEK).isoformat()
        with self._connect() as conn:
            row = conn.execute(
                'SELECT COUNT(*) AS n FROM taste_queued '
                'WHERE user_id = ? AND queued_at > ?',
                (int(user_id), since),
            ).fetchone()
        return int(row['n'] or 0) if row is not None else 0

    def note_queued(
        self,
        user_id: int,
        songs: Iterable[dict[str, Any]],
        now: Optional[datetime] = None,
    ) -> int:
        """Remember songs queued for the account; how many were new."""

        stamp = (now or _now()).isoformat()
        added = 0
        with self._connect() as conn:
            for song in songs:
                key = str(song.get('key') or '')
                if not key:
                    continue
                cur = conn.execute(
                    'INSERT INTO taste_queued '
                    '(user_id, song_key, song_id, title, artist, queued_at) '
                    'VALUES (?, ?, ?, ?, ?, ?) '
                    'ON CONFLICT (user_id, song_key) DO NOTHING',
                    (
                        int(user_id),
                        key,
                        str(song.get('song_id') or ''),
                        str(song.get('name') or '')[:300],
                        str(song.get('artist') or '')[:300],
                        stamp,
                    ),
                )
                added += max(0, cur.rowcount or 0)
        return added

    def recent_queued(
        self, user_id: int, limit: int = 50
    ) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                'SELECT song_id, title, artist, queued_at FROM taste_queued '
                'WHERE user_id = ? ORDER BY queued_at DESC, song_key LIMIT ?',
                (int(user_id), int(limit)),
            ).fetchall()
        return [dict(row) for row in rows]

    def forget_user(self, user_id: int) -> None:
        with self._connect() as conn:
            conn.execute(
                'DELETE FROM taste_queued WHERE user_id = ?', (int(user_id),)
            )
            conn.execute(
                'DELETE FROM taste_quiz WHERE user_id = ?', (int(user_id),)
            )
