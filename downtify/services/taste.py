"""Corá MP3 Revival: suggestions and weekly downloads from the taste quiz.

Builds on :mod:`downtify.taste` (answers, ranking) with what needs the
network and the running app:

* :func:`suggestions_for` - the account's suggested artists and songs,
  from Discover's related artists (Deezer, cached) and each candidate
  artist's Deezer "top" songs; kept a day so opening the page again
  costs nothing.
* :func:`run_weekly` - queues up to the account's weekly limit of new
  songs *for that account* (its user id goes with every job, so the
  files are theirs: owned in ``track_owners`` and, with a folder per
  account, placed in theirs), as one batch named after the account.
* :func:`weekly_loop` - once an hour, runs :func:`run_weekly` for every
  account whose weekly download is on and whose last run is a week old.

Nothing runs with *Library only* on (no outside requests then), and a
song is never queued twice for the same account.
"""

from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from typing import Any, Callable, Optional

from loguru import logger

from downtify.discovery.discover import (
    DiscoverStore,
    artist_key,
    recommendations,
)
from downtify.library import library_only
from downtify.metadata import deezer
from downtify.services import batches as batch_jobs
from downtify.services import downloads as download_service
from downtify.services import state as app_state
from downtify.services.state import state
from downtify.sources import providers
from downtify.taste.catalog import catalog, deezer_id_from_url
from downtify.taste.picker import (
    ARTISTS_PER_PICK,
    candidate_artists,
    pick_songs,
    seed_library,
    spread,
)
from downtify.taste.store import TasteQuizStore

#: How long built suggestions are shown before being built again.
SUGGESTIONS_TTL = timedelta(days=1)
#: Songs kept in a built suggestion list.
SUGGESTION_SONGS = 60
#: Artists shown on the suggestions list.
SUGGESTION_ARTISTS = 24
#: Deezer requests in flight at once while fetching top songs.
_WORKERS = 4
#: Between two passes of :func:`weekly_loop`.
LOOP_INTERVAL_SECONDS = 3600
#: Before the first pass, so start-up isn't slowed down.
LOOP_START_DELAY_SECONDS = 180
#: Fields of a song that go to the download queue (the picker's own
#: ``key``/``artist``/``kind``/``because`` stay out).
_SONG_EXTRAS = ('key', 'artist', 'kind', 'because')

TopSongs = Callable[[str], tuple[str, str, list[dict[str, Any]]]]


class TasteNotReady(RuntimeError):
    """The quiz store isn't open (the app is still starting)."""


def _now() -> datetime:
    return datetime.now(timezone.utc)


def store() -> TasteQuizStore:
    found = getattr(state, 'taste_quiz', None)
    if found is None:
        raise TasteNotReady('Taste quiz store not ready')
    return found


def status(user_id: int, now: Optional[datetime] = None) -> dict[str, Any]:
    """The account's quiz, its discovery choices and the choices offered.

    ``needs_quiz`` is true until the quiz was answered or put off - the
    web page then opens it on its own (first access)."""

    quiz = store()
    saved = quiz.get(user_id)
    return {
        **saved,
        'needs_quiz': not saved['answered_at'] and not saved['dismissed_at'],
        'queued_this_week': quiz.queued_this_week(user_id, now),
        'recent': quiz.recent_queued(user_id, 20),
        'catalog': catalog(),
    }


# ── Suggestions ─────────────────────────────────────────────────────────


def _deezer_id(
    discover: Optional[DiscoverStore],
    artist: dict[str, Any],
    lookup_id: Callable[[str], Optional[str]],
) -> str:
    if artist.get('deezer_id'):
        return str(artist['deezer_id'])
    if discover is not None:
        cached = discover.cached_related(artist_key(artist['name']))
        if cached and cached.get('deezer_id'):
            return str(cached['deezer_id'])
    return str(lookup_id(artist['name']) or '')


@lru_cache(maxsize=512)
def _album_years(artist_id: str, day: str) -> dict[str, str]:
    """Share public metadata for a day. Failed requests are not cached."""
    _pace(1)
    return deezer.artist_album_years(artist_id)


def _pace(requests: int) -> None:
    """Keep under Deezer's request quota, shared with Discover and the
    Finder: a pick sends up to ~90 requests (top songs + album years)."""
    for _ in range(requests):
        deezer._throttle()


def _dated_songs(
    artist_id: str, songs: list[dict[str, Any]], now: datetime
) -> list[dict[str, Any]]:
    """At most one extra request per chosen artist, in the top songs pool."""
    if not any(s.get('album_name') and not s.get('year') for s in songs):
        return songs
    try:
        years = _album_years(artist_id, now.date().isoformat())
    except Exception:
        # The year is a bonus: a failed lookup keeps the undated songs.
        logger.opt(exception=True).debug(
            'Taste quiz: album years failed for Deezer artist {}', artist_id
        )
        return songs

    dated = []
    for song in songs:
        title = str(song.get('album_name') or '').strip().casefold()
        year = years.get(title)
        dated.append(
            {**song, 'year': year} if year and not song.get('year') else song
        )
    return dated


def build_suggestions(
    user_id: int,
    *,
    quiz: TasteQuizStore,
    discover: Optional[DiscoverStore],
    recommend: Callable[..., dict[str, Any]] = recommendations,
    top_songs: TopSongs = deezer.artist_top_songs_from_id,
    lookup_id: Callable[[str], Optional[str]] = deezer.lookup_artist_id,
    now: Optional[datetime] = None,
) -> dict[str, Any]:
    """Build the account's suggestions now (blocking: run in a thread)."""

    now = now or _now()
    answers = quiz.get(user_id)['answers']
    related: list[dict[str, Any]] = []
    partial = False
    seeds = seed_library(answers)
    if seeds and discover is not None:
        try:
            found = recommend(discover, seeds, user_id=user_id)
            related = list(found.get('artists') or [])
            partial = bool(found.get('partial'))
        except Exception:
            logger.opt(exception=True).warning(
                'Taste quiz: related artists failed for user {}', user_id
            )
            partial = True
    blocked = discover.blocked_keys(user_id) if discover is not None else set()
    artists = candidate_artists(answers, related, blocked)
    chosen = spread(artists, ARTISTS_PER_PICK)

    def fetch(artist: dict[str, Any]) -> tuple[dict[str, Any], list, bool]:
        try:
            deezer_id = _deezer_id(discover, artist, lookup_id)
            if not deezer_id:
                return artist, [], False
            _pace(2)
            _name, _cover, songs = top_songs(deezer_id)
            if answers.get('eras'):
                songs = _dated_songs(deezer_id, songs, now)
            return artist, songs, False
        except Exception:
            logger.opt(exception=True).debug(
                'Taste quiz: top songs failed for {!r}', artist['name']
            )
            return artist, [], True

    with ThreadPoolExecutor(max_workers=_WORKERS) as pool:
        fetched = list(pool.map(fetch, chosen))
    songs = pick_songs(
        [(artist, rows) for artist, rows, _failed in fetched],
        answers,
        limit=SUGGESTION_SONGS,
        exclude=quiz.queued_keys(user_id),
    )
    result = {
        'artists': artists[:SUGGESTION_ARTISTS],
        'songs': songs,
        'partial': partial or any(failed for *_r, failed in fetched),
        'built_at': now.isoformat(),
    }
    quiz.save_suggestions(user_id, result, now)
    return result


def suggestions_for(
    user_id: int, *, refresh: bool = False, now: Optional[datetime] = None
) -> dict[str, Any]:
    """The account's suggestions: the saved ones while fresh, else built."""

    quiz = store()
    now = now or _now()
    if not quiz.get(user_id)['answered_at']:
        return {'artists': [], 'songs': [], 'partial': False, 'built_at': ''}
    cached = quiz.cached_suggestions(user_id)
    if (
        not refresh
        and cached is not None
        and now - cached[1] < (SUGGESTIONS_TTL)
    ):
        data = dict(cached[0])
        queued = quiz.queued_keys(user_id)
        data['songs'] = [
            s for s in data.get('songs') or [] if s.get('key') not in queued
        ]
        return data
    return build_suggestions(
        user_id, quiz=quiz, discover=state.discover, now=now
    )


# ── Artist search for the quiz ──────────────────────────────────────────


def search_artists(query: str, limit: int = 8) -> list[dict[str, Any]]:
    """Real artists for the quiz's search box: Deezer first (its id is
    what discovery needs), YouTube Music when Deezer finds nobody.
    ``[{name, deezer_id, image_url}]``."""

    text = str(query or '').strip()
    if len(text) < 2:
        return []
    found: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in deezer.search_artist(text, limit=limit):
        key = artist_key(row.get('name'))
        if not key or key in seen:
            continue
        seen.add(key)
        found.append({
            'name': row['name'],
            'deezer_id': deezer_id_from_url(row.get('url')),
            'image_url': str(row.get('image_url') or ''),
        })
    if found:
        return found[:limit]
    for row in providers.search_artists(text, limit=limit):
        name = str(row.get('name') or row.get('artist') or '').strip()
        key = artist_key(name)
        if not key or key in seen:
            continue
        seen.add(key)
        image = row.get('thumbnail') or row.get('image_url') or ''
        found.append({
            'name': name,
            'deezer_id': '',
            'image_url': image if isinstance(image, str) else '',
        })
    return found[:limit]


# ── The weekly download ─────────────────────────────────────────────────


def playlist_name_for(user_id: int) -> str:
    """The batch (and M3U playlist) the account's weekly songs go to."""

    name = ''
    auth = getattr(state, 'auth', None)
    if auth is not None:
        try:
            user = auth.users.get(int(user_id))
        except Exception:
            user = None
        name = str((user or {}).get('username') or '')
    return f'Descobertas - {name}' if name else f'Descobertas - {user_id}'


def _queue_song(song: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in song.items() if k not in _SONG_EXTRAS}


async def run_weekly(
    user_id: int,
    *,
    now: Optional[datetime] = None,
    build: Optional[Callable[[int], dict[str, Any]]] = None,
) -> dict[str, Any]:
    """Queue this week's new songs for the account, up to its limit.

    ``{queued, songs, reason}`` - ``reason`` says why nothing was queued
    (``no_quiz``, ``limit_reached``, ``library_only``, ``no_downloader``,
    ``nothing_new``)."""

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

    if build is None:

        def build(uid: int) -> dict[str, Any]:
            return build_suggestions(
                uid, quiz=quiz, discover=state.discover, now=now
            )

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
    logger.info('Taste quiz: queued {} songs for user {}', len(songs), user_id)
    return {
        'queued': len(songs),
        'songs': [
            {'name': s.get('name'), 'artist': s.get('artist')} for s in picked
        ],
        'reason': '',
    }


def _existing_users() -> Optional[set[int]]:
    auth = getattr(state, 'auth', None)
    if auth is None:
        return None
    try:
        return {int(u['id']) for u in auth.users.list()}
    except Exception:
        return None


async def run_due_users(now: Optional[datetime] = None) -> list[int]:
    """Run the weekly download of every account that is due; the ids
    that ran."""

    quiz = getattr(state, 'taste_quiz', None)
    if quiz is None or library_only.enabled(state.settings):
        return []
    existing = _existing_users()
    ran: list[int] = []
    for user_id in quiz.auto_users():
        if existing is not None and user_id not in existing:
            continue
        if not quiz.run_due(user_id, now):
            continue
        try:
            await run_weekly(user_id, now=now)
        except Exception:
            logger.opt(exception=True).warning(
                'Taste quiz: weekly run failed for user {}', user_id
            )
            continue
        ran.append(user_id)
    return ran


async def weekly_loop() -> None:
    """Hourly: the weekly downloads that are due (see module docstring)."""

    await asyncio.sleep(LOOP_START_DELAY_SECONDS)
    while True:
        try:
            await run_due_users()
        except Exception:
            logger.exception('Taste quiz: weekly loop failed')
        await asyncio.sleep(LOOP_INTERVAL_SECONDS)
