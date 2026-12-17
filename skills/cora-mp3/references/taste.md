# Personal taste and weekly discovery

## Persist before scheduling

Port `downtify/core/db/migrations/versions/0900_taste_quiz.py` alongside `downtify/taste/store.py:TasteQuizStore`. Keep the two schemas aligned. The taste_quiz row holds answers, answer and dismissal times, discovery settings, last run and cached suggestions. The taste_queued history supports deduplication and a rolling count with the taste_queued_when index. Initialize the store on the library database in `downtify/web/app.py`.

Use `downtify/taste/catalog.py:catalog` to populate choices and examples. Pass answers through `clean_answers`. Keep genres, artists, eras, moods, avoid_genres, avoid_artists and avoid_explicit. Exclusions win over conflicting favorites.

## Connect the screens

Register `downtify/web/routes/taste.py` in `downtify/web/routers.py`. Resolve the signed-in account for every operation. Mirror the routes in `frontend/src/mod/quiz/api.js`. All paths below are relative to `/api/me/taste-quiz`.

| Method and suffix | Purpose |
| --- | --- |
| GET base | Load status |
| PUT base | Save answers and optional discovery settings |
| POST /later | Dismiss the prompt |
| GET /artists | Search for artists |
| GET /suggestions | Read recommendations |
| PATCH /discovery | Change auto_enabled or weekly_limit |
| POST /run | Request a run, with HTTP 409 in library-only mode |

Mount QuizGate.vue in AppShell.vue. Gate the first prompt by account and tab, respecting dismissal. Route `/quiz` to TasteQuizView.vue with ArtistPicker.vue and `/quiz/sugestoes` to TasteSuggestionsView.vue. Include QuizSettingsCard.vue in SettingsView.vue for later adjustments.

## Pick and queue

Use `downtify/taste/picker.py` for genre examples, candidate_artists, spread and pick_songs. Prioritize matching eras before unknown years and other eras. Preserve the explanation field `because` for the UI. In `downtify/services/taste.py`, follow build_suggestions and suggestions_for. The cache lifetime is one day.

Start weekly_loop once during app startup. It waits 180 seconds and checks hourly. Automatic discovery defaults off. An enabled account is due without a prior run or after seven days. In run_weekly subtract jobs queued over the previous seven days from weekly_limit (1–50, default 50). Exclude previously queued keys, register each remaining job with user_id, record it, broadcast queue_reload and pass the same user and playlist to process_batch.

The quota measures queued jobs, including jobs that later fail. Empty selections and exhausted limits can still advance last_run_at. With a fake clock and queue, cover no_quiz, no_downloader, nothing_new, library_only and limit_reached. Start from `tests/test_taste_quiz.py`.

## Install the schema

SQLite initializes its own schema when the store opens the library database.

`downtify/taste/store.py:95`

```python
class TasteQuizStore:
    """``taste_quiz`` and ``taste_queued``, per account."""

    def __init__(self, path_or_db: str | Path | Database) -> None:
        self.db = as_database(path_or_db, 'library')
        if self.db.dialect is Dialect.SQLITE:
            with self._connect() as conn:
                conn.executescript(SQLITE_DDL)

    def _connect(self) -> AbstractContextManager[Connection]:
        return self.db.connect()
```

PostgreSQL uses the numbered migration through downtify/core/db/migrations/runner.py.
Keep the tables and index aligned with SQLITE_DDL when adding fields.
Read the two excerpts as consecutive parts of the migration.
The primary keys encode different lifetimes. Answers are replaced per listener.
History retains one row per listener and song across multiple runs.

`downtify/core/db/migrations/versions/0900_taste_quiz.py:12`

```python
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
```

`downtify/core/db/migrations/versions/0900_taste_quiz.py:27`

```python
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
```

The time index supports counting recent jobs without loading the full history.
Test an upgrade with existing users before enabling the scheduler.
Verify the store can read a user with no quiz row and then save the first answer.

Saving new answers also invalidates suggestions. Otherwise a changed exclusion could still display yesterday’s picks.

`downtify/taste/store.py:155`

```python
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
```

## Build a complete form submission

Fetch the catalog from the status response. Send stable IDs instead of labels.
Use a real JSON boolean for exclusions. Do not send a string from a checkbox.
For a minimal fixture PUT the following to the base route.

```json
{
  "genres": [],
  "artists": [{"name": "Ana"}],
  "eras": [],
  "moods": [],
  "avoid_genres": [],
  "avoid_artists": [],
  "avoid_explicit": true,
  "auto_enabled": false,
  "weekly_limit": 2
}
```

`downtify/taste/catalog.py:308`

```python

    data = payload if isinstance(payload, dict) else {}
    avoid_genres = _ids(data.get('avoid_genres'), GENRE_IDS)
    genres = [
        g for g in _ids(data.get('genres'), GENRE_IDS) if g not in avoid_genres
    ]
    avoid_artists = _artists(data.get('avoid_artists'))
    avoided = {a['name'].casefold() for a in avoid_artists}
    artists = [
        a
        for a in _artists(data.get('artists'))
        if a['name'].casefold() not in avoided
    ]
    return {
        'genres': genres,
        'artists': artists,
        'eras': _ids(data.get('eras'), ERA_IDS),
        'moods': _ids(data.get('moods'), MOOD_IDS),
        'avoid_genres': avoid_genres,
        'avoid_artists': avoid_artists,
        'avoid_explicit': data.get('avoid_explicit') is True,
    }
```

Use PATCH for a quota-only edit so missing answer fields cannot clear favorites.
POST /later has no body and returns {"ok":true}.
GET /artists?query=Ana returns name, deezer_id and image_url rows.
GET /suggestions?refresh=true requests rebuilding artists and songs.
Display partial and built_at alongside the results so failures stay visible.
POST /run needs no body and returns queued, songs and reason.
Handle an unavailable store separately from an unanswered quiz.

`downtify/web/routes/taste.py:56`

```python
@router.get('/api/me/taste-quiz')
def taste_quiz_status(request: Request) -> dict[str, Any]:
    return taste_service.status(_user(request))


@router.put('/api/me/taste-quiz')
async def answer_taste_quiz(request: Request) -> dict[str, Any]:
    user_id = _user(request)
    payload = await deps.json_object(request)
    quiz = taste_service.store()
    await asyncio.to_thread(quiz.save_answers, user_id, payload)
    if 'auto_enabled' in payload or 'weekly_limit' in payload:
        await asyncio.to_thread(
            quiz.set_discovery,
            user_id,
            auto_enabled=payload.get('auto_enabled'),
            weekly_limit=payload.get('weekly_limit'),
        )
    return await asyncio.to_thread(taste_service.status, user_id)
```

## Verify a rolling week

Freeze time, supply three distinct candidates and use a weekly limit of two.
Expect two registrations with the same requesting ID and one batch.
Run again immediately and expect zero new registrations.
Advance beyond seven days and keep all three candidates in the input.
Expect only the previously unqueued song because history outlives the quota.
Test failures after registration separately from empty recommendations.

`downtify/services/taste.py:324`

```python
    quiz = store()
    now = now or _now()
    saved = quiz.get(user_id)
    if not saved['answered_at']:
        return {'queued': 0, 'songs': [], 'reason': 'no_quiz'}
    if library_only.enabled(state.settings):
        return {'queued': 0, 'songs': [], 'reason': 'library_only'}
    if state.downloader is None:
        return {'queued': 0, 'songs': [], 'reason': 'no_downloader'}
    remaining = saved['weekly_limit'] - quiz.queued_this_week(user_id, now)
    if remaining <= 0:
        quiz.mark_run(user_id, now)
        return {'queued': 0, 'songs': [], 'reason': 'limit_reached'}
```

`downtify/services/taste.py:345`

```python
    built = await asyncio.to_thread(build, user_id)
    queued_keys = quiz.queued_keys(user_id)
    picked = [
        s for s in built.get('songs') or [] if s.get('key') not in queued_keys
    ][:remaining]
    quiz.mark_run(user_id, now)
    if not picked:
        return {'queued': 0, 'songs': [], 'reason': 'nothing_new'}

    playlist_name = playlist_name_for(user_id)
    songs = [_queue_song(s) for s in picked]
    job_ids: list[str] = []
    for song in songs:
        download_service.mark_queued_by(song, 'playlist', playlist_name)
        job_ids.append(
            download_service.register_job(
                song, status='queued', user_id=user_id
            )
        )
    quiz.note_queued(user_id, picked, now)
    await state.connections.broadcast({'type': 'queue_reload'})
    app_state.spawn_task(
        batch_jobs.process_batch(
            songs,
            job_ids,
            '',
            True,
            playlist_name=playlist_name,
            user_id=user_id,
        ),
        name=f'playlist-batch-taste-{user_id}',
    )
```

Avoid simultaneous schedulers on multiple replicas.
Reading a remaining count and registering work are separate operations.
For a distributed fork add a per-user lease or transactional reservation.

## Reproduce and check from the repository root

```sh
rg -n "taste|Taste" downtify/web/routers.py downtify/web/app.py frontend/src/router/index.js
uv run pytest -q tests/test_taste_quiz.py
npm --prefix frontend test -- src/__tests__/tasteQuiz.test.js
```

- `tests/test_taste_quiz.py` — `test_every_genre_has_two_or_three_examples_with_national_ones`
- `frontend/src/__tests__/tasteQuiz.test.js`
