"""Corá MP3 Revival: the taste quiz and the weekly discovery it feeds.

Offline: Deezer is replaced by fakes, the download queue by a recorder.
See ``downtify/taste`` and ``downtify/services/taste.py``.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from typing import Any

import pytest
from starlette.testclient import TestClient

from downtify.core import paths as core_paths
from downtify.discovery.discover import DiscoverStore
from downtify.services import batches as batch_jobs
from downtify.services import state as app_state
from downtify.services import taste as taste_service
from downtify.taste import catalog, picker
from downtify.taste.store import (
    DEFAULT_WEEKLY_LIMIT,
    MAX_WEEKLY_LIMIT,
    TasteQuizStore,
)
from downtify.web import app as web_app

NOW = datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc)
ANA = 2
BO = 3


def song(artist: str, title: str, **extra: Any) -> dict[str, Any]:
    return {
        'song_id': f'deezer-{abs(hash((artist, title))) % 10**8}',
        'name': title,
        'artists': [artist],
        'url': 'https://www.deezer.com/track/1',
        'source': 'deezer',
        **extra,
    }


# ── The catalog and its answers ─────────────────────────────────────────


def test_every_genre_has_two_or_three_examples_with_national_ones():
    assert all(2 <= len(g.examples) <= 3 for g in catalog.GENRES)
    ids = {g.id for g in catalog.GENRES}
    assert {'mpb', 'sertanejo', 'samba', 'pagode', 'rock_nacional'} <= ids
    assert {'funk', 'pop', 'rock'} <= ids
    assert any(g.national for g in catalog.GENRES)
    assert any(not g.national for g in catalog.GENRES)
    shown = catalog.catalog()
    assert [e['id'] for e in shown['eras']][0] == '60s'
    assert {'trabalhar', 'treinar', 'relaxar', 'festa'} <= {
        m['id'] for m in shown['moods']
    }
    # A mood only leans to genres that exist.
    for genres in catalog.MOOD_GENRES.values():
        assert set(genres) <= ids


def test_answers_are_cleaned():
    answers = catalog.clean_answers({
        'genres': ['mpb', 'nope', 'mpb', 'funk', 'rock'],
        'avoid_genres': ['funk', 'xyz'],
        'artists': [
            {'name': ' Djavan ', 'deezer_id': '123'},
            {'name': 'djavan', 'deezer_id': '9'},
            'Elis Regina',
            {'name': 'Nickelback', 'deezer_id': 'abc'},
            {'name': ''},
        ],
        'avoid_artists': ['Nickelback'],
        'eras': ['80s', '1850s'],
        'moods': ['festa', 'sleep'],
        'avoid_explicit': 'yes',
    })

    # Liked and rejected at once: rejected wins.
    assert answers['genres'] == ['mpb', 'rock']
    assert answers['avoid_genres'] == ['funk']
    assert answers['artists'] == [
        {'name': 'Djavan', 'deezer_id': '123'},
        {'name': 'Elis Regina', 'deezer_id': ''},
    ]
    assert answers['avoid_artists'] == [
        {'name': 'Nickelback', 'deezer_id': ''}
    ]
    assert answers['eras'] == ['80s']
    assert answers['moods'] == ['festa']
    assert answers['avoid_explicit'] is False
    assert catalog.clean_answers('junk') == catalog.empty_answers()


def test_artist_lists_are_capped():
    many = [f'Artist {n}' for n in range(80)]
    assert len(catalog.clean_answers({'artists': many})['artists']) == (
        catalog.MAX_ARTISTS
    )


def test_deezer_id_and_era_helpers():
    assert catalog.deezer_id_from_url('https://www.deezer.com/artist/27') == (
        '27'
    )
    assert catalog.deezer_id_from_url('https://www.deezer.com/en/artist/9')
    assert not catalog.deezer_id_from_url('https://example.com/artist/9')
    assert catalog.era_of_year('1985-03-01') == '80s'
    assert catalog.era_of_year(2024) == '2020s'
    assert not catalog.era_of_year('')
    assert not catalog.era_of_year(1950)


# ── Each account's answers ──────────────────────────────────────────────


@pytest.fixture
def quiz(tmp_path):
    return TasteQuizStore(tmp_path / 'library.db')


def test_answers_are_kept_per_account(quiz):
    assert not quiz.get(ANA)['answered_at']
    quiz.save_answers(ANA, {'genres': ['mpb']}, NOW)
    quiz.save_answers(BO, {'genres': ['metal']}, NOW)

    assert quiz.get(ANA)['answers']['genres'] == ['mpb']
    assert quiz.get(BO)['answers']['genres'] == ['metal']
    assert quiz.get(ANA)['answered_at'] == NOW.isoformat()
    assert quiz.get(99)['answers'] == catalog.empty_answers()


def test_answer_later_then_answering_clears_it(quiz):
    quiz.dismiss(ANA, NOW)
    assert quiz.get(ANA)['dismissed_at'] == NOW.isoformat()
    quiz.save_answers(ANA, {'genres': ['samba']}, NOW)
    assert not quiz.get(ANA)['dismissed_at']


def test_discovery_choices_and_limits(quiz):
    assert quiz.get(ANA)['weekly_limit'] == DEFAULT_WEEKLY_LIMIT == 50
    assert quiz.get(ANA)['auto_enabled'] is False
    assert quiz.set_discovery(ANA, auto_enabled=True, weekly_limit=5) == {
        'auto_enabled': True,
        'weekly_limit': 5,
    }
    # Out of range or not a number: kept as it was.
    for bad in (0, MAX_WEEKLY_LIMIT + 1, 'x', True):
        assert quiz.set_discovery(ANA, weekly_limit=bad)['weekly_limit'] == 5
    assert quiz.get(BO)['auto_enabled'] is False
    # Only an account with the quiz answered runs.
    assert quiz.auto_users() == []
    quiz.save_answers(ANA, {'genres': ['mpb']}, NOW)
    assert quiz.auto_users() == [ANA]


def test_queued_songs_count_for_a_week(quiz):
    old = NOW - timedelta(days=8)
    assert quiz.note_queued(ANA, [{'key': 'a|x', 'name': 'X'}], old) == 1
    assert quiz.note_queued(ANA, [{'key': 'b|y'}, {'key': 'a|x'}], NOW) == 1
    quiz.note_queued(BO, [{'key': 'c|z'}], NOW)

    assert quiz.queued_this_week(ANA, NOW) == 1
    assert quiz.queued_keys(ANA) == {'a|x', 'b|y'}
    assert quiz.queued_keys(BO) == {'c|z'}


def test_a_run_is_due_once_a_week(quiz):
    assert quiz.run_due(ANA, NOW)
    quiz.mark_run(ANA, NOW)
    assert not quiz.run_due(ANA, NOW + timedelta(days=6))
    assert quiz.run_due(ANA, NOW + timedelta(days=7))


def test_new_answers_drop_old_suggestions(quiz):
    quiz.save_answers(ANA, {'genres': ['mpb']}, NOW)
    quiz.save_suggestions(ANA, {'songs': [1]}, NOW)
    assert quiz.cached_suggestions(ANA) == ({'songs': [1]}, NOW)
    quiz.save_answers(ANA, {'genres': ['rock']}, NOW)
    assert quiz.cached_suggestions(ANA) is None


def test_forgetting_an_account(quiz):
    quiz.save_answers(ANA, {'genres': ['mpb']}, NOW)
    quiz.note_queued(ANA, [{'key': 'a|x'}], NOW)
    quiz.forget_user(ANA)
    assert not quiz.get(ANA)['answered_at']
    assert quiz.queued_keys(ANA) == set()


# ── From answers to artists and songs ───────────────────────────────────


def test_seeds_weigh_favourites_most_and_moods_boost_genres():
    answers = catalog.clean_answers({
        'genres': ['pagode', 'rock'],
        'artists': ['Djavan'],
        'moods': ['festa'],
    })
    rows = {r['name']: r for r in picker.seed_library(answers)}

    assert rows['Djavan']['tracks'] > rows['Thiaguinho']['tracks']
    # "Festa" leans to pagode, not to rock.
    assert rows['Thiaguinho']['tracks'] > rows['Queen']['tracks']


def test_rejected_artists_and_genres_are_never_candidates():
    answers = catalog.clean_answers({
        'genres': ['mpb', 'sertanejo'],
        'artists': ['Djavan'],
        'avoid_artists': ['Marisa Monte'],
        'avoid_genres': ['sertanejo'],
    })
    related = [
        {'name': 'Jorge & Mateus', 'score': 9, 'deezer_id': '1'},
        {'name': 'Gal Costa', 'score': 4, 'deezer_id': '2'},
        {'name': 'Blocked One', 'score': 8, 'deezer_id': '3'},
    ]
    found = picker.candidate_artists(answers, related, {'blocked one'})
    names = [a['name'] for a in found]

    assert 'Marisa Monte' not in names
    assert 'Jorge & Mateus' not in names  # example of a rejected genre
    assert 'Blocked One' not in names
    assert names[0] == 'Djavan'
    assert {'Gal Costa', 'Caetano Veloso'} <= set(names)
    gal = next(a for a in found if a['name'] == 'Gal Costa')
    assert gal['kind'] == 'related'
    assert gal['score'] == picker.RELATED_TOP_SCORE


def test_spread_mixes_kinds():
    artists = [
        {'name': f'{kind}{n}', 'kind': kind}
        for kind in ('favourite', 'related', 'genre')
        for n in range(5)
    ]
    chosen = picker.spread(artists, 4)
    assert [a['kind'] for a in chosen] == [
        'related',
        'favourite',
        'related',
        'genre',
    ]


def test_pick_takes_a_few_songs_per_artist_in_turn():
    answers = catalog.clean_answers({'avoid_explicit': True})
    first = {'name': 'A', 'score': 3}
    second = {'name': 'B', 'score': 2}
    pairs = [
        (second, [song('B', 'b1'), song('B', 'b2'), song('B', 'b3')]),
        (
            first,
            [
                song('A', 'a1'),
                song('A', 'bad', explicit=True),
                song('A', 'a2'),
                song('A', 'a3'),
            ],
        ),
    ]
    picked = picker.pick_songs(pairs, answers, limit=10, exclude={'a|a1'})

    assert [s['name'] for s in picked] == ['a2', 'b1', 'a3', 'b2']
    assert picked[0]['artist'] == 'A'
    assert picked[0]['key'] == 'a|a2'


def test_pick_prefers_the_picked_decades_and_skips_rejected_guests():
    answers = catalog.clean_answers({
        'eras': ['80s'],
        'avoid_artists': ['Guest'],
    })
    artist = {'name': 'A', 'score': 1}
    songs = [
        song('A', 'new', year='2021'),
        song('A', 'unknown'),
        {**song('A', 'feat'), 'artists': ['A', 'Guest']},
        song('A', 'old', year='1984'),
    ]
    picked = picker.pick_songs(
        [(artist, songs)], answers, limit=3, per_artist=3
    )
    assert [s['name'] for s in picked] == ['old', 'unknown', 'new']


def test_two_releases_of_a_song_share_a_key():
    assert picker.song_key(
        song('Queen', 'Bohemian Rhapsody (Remastered)')
    ) == (picker.song_key(song('QUEEN', 'Bohemian Rhapsody')))
    assert not picker.song_key({'name': 'x'})


def test_suggestions_are_built_from_discover_and_deezer(tmp_path, quiz):
    discover = DiscoverStore(tmp_path / 'library.db')
    discover.block('Blocked One', user_id=ANA)
    quiz.save_answers(
        ANA,
        {
            'genres': ['mpb'],
            'artists': [{'name': 'Djavan', 'deezer_id': '10'}],
            'avoid_explicit': True,
        },
        NOW,
    )
    seen: dict[str, Any] = {}

    def recommend(store, library, *, user_id):
        seen['library'] = library
        seen['user_id'] = user_id
        return {
            'artists': [
                {'name': 'Gal Costa', 'deezer_id': '20', 'score': 5},
                {'name': 'Blocked One', 'deezer_id': '30', 'score': 9},
            ],
            'partial': False,
        }

    tops = {
        '10': [song('Djavan', 'Oceano'), song('Djavan', 'Flor de Lis')],
        '20': [song('Gal Costa', 'Vapor Barato', explicit=True)],
    }

    def top_songs(deezer_id):
        if deezer_id == '99':
            raise ValueError('Deezer is down')
        return 'x', '', tops.get(deezer_id, [])

    built = taste_service.build_suggestions(
        ANA,
        quiz=quiz,
        discover=discover,
        recommend=recommend,
        top_songs=top_songs,
        lookup_id=lambda name: '99' if name == 'Caetano Veloso' else None,
        now=NOW,
    )

    assert seen['user_id'] == ANA
    assert {'name': 'Djavan', 'tracks': 30, 'liked': 10} in seen['library']
    names = [a['name'] for a in built['artists']]
    assert 'Blocked One' not in names
    assert [s['name'] for s in built['songs']] == ['Oceano', 'Flor de Lis']
    # Caetano's top songs failed: the list is still built, and says so.
    assert built['partial'] is True
    assert quiz.cached_suggestions(ANA)[0]['songs'] == built['songs']


# ── The weekly download ─────────────────────────────────────────────────


@pytest.fixture
def queue(quiz, monkeypatch):
    """The running app's pieces the weekly run touches, recorded."""

    jobs: dict[str, Any] = {}
    batches: list[dict[str, Any]] = []
    sent: list[Any] = []

    async def broadcast(message):
        sent.append(message)

    async def process_batch(songs, job_ids, url, m3u, **kwargs):
        return None

    def spawn_task(coro, *, name=None):
        batches.append({'name': name})
        coro.close()

    monkeypatch.setattr(app_state.state, 'taste_quiz', quiz)
    monkeypatch.setattr(app_state.state, 'downloader', object())
    monkeypatch.setattr(app_state.state, 'settings', {})
    monkeypatch.setattr(app_state.state, 'download_jobs', jobs)
    monkeypatch.setattr(app_state.state, 'auth', None)
    monkeypatch.setattr(
        app_state.state, 'connections', SimpleNamespace(broadcast=broadcast)
    )
    monkeypatch.setattr(app_state, 'spawn_task', spawn_task)
    monkeypatch.setattr(batch_jobs, 'process_batch', process_batch)
    return SimpleNamespace(jobs=jobs, batches=batches, sent=sent)


def _built(count: int, prefix: str = 's'):
    def build(user_id):
        return {
            'songs': [
                {**song(f'Artist {n}', f'{prefix}{n}'), 'key': f'k{n}'}
                for n in range(count)
            ]
        }

    return build


def test_a_weekly_run_queues_up_to_the_limit_for_that_account(quiz, queue):
    quiz.save_answers(ANA, {'genres': ['mpb']}, NOW)
    quiz.set_discovery(ANA, weekly_limit=3)

    result = asyncio.run(
        taste_service.run_weekly(ANA, now=NOW, build=_built(10))
    )

    assert result['queued'] == 3
    assert len(queue.jobs) == 3
    for job in queue.jobs.values():
        assert job['user_ids'] == {ANA}
        assert 'key' not in job['song']
        assert job['song']['queued_by']['name'] == 'Descobertas - 2'
    assert queue.batches == [{'name': f'playlist-batch-taste-{ANA}'}]
    assert queue.sent == [{'type': 'queue_reload'}]
    assert quiz.queued_this_week(ANA, NOW) == 3
    assert quiz.queued_keys(BO) == set()

    # The week is full: nothing more until it has passed.
    again = asyncio.run(
        taste_service.run_weekly(ANA, now=NOW, build=_built(10))
    )
    assert again['reason'] == 'limit_reached'

    # A week later, only songs never queued before.
    later = asyncio.run(
        taste_service.run_weekly(
            ANA, now=NOW + timedelta(days=8), build=_built(5)
        )
    )
    assert later['queued'] == 2
    assert quiz.queued_keys(ANA) == {f'k{n}' for n in range(5)}


def test_a_weekly_run_needs_an_answered_quiz_and_outside_access(quiz, queue):
    result = asyncio.run(taste_service.run_weekly(ANA, now=NOW))
    assert result['reason'] == 'no_quiz'

    quiz.save_answers(ANA, {'genres': ['mpb']}, NOW)
    app_state.state.settings['library_only'] = True
    result = asyncio.run(
        taste_service.run_weekly(ANA, now=NOW, build=_built(3))
    )
    assert result['reason'] == 'library_only'
    assert queue.jobs == {}


def test_only_due_accounts_with_the_option_on_run(quiz, queue, monkeypatch):
    ran: list[int] = []

    async def run_weekly(user_id, *, now=None):
        ran.append(user_id)
        quiz.mark_run(user_id, now)
        return {}

    monkeypatch.setattr(taste_service, 'run_weekly', run_weekly)
    for user_id in (ANA, BO, 4):
        quiz.save_answers(user_id, {'genres': ['mpb']}, NOW)
    quiz.set_discovery(ANA, auto_enabled=True)
    quiz.set_discovery(4, auto_enabled=True)
    quiz.mark_run(4, NOW - timedelta(days=2))

    assert asyncio.run(taste_service.run_due_users(NOW)) == [ANA]
    assert ran == [ANA]
    assert asyncio.run(taste_service.run_due_users(NOW)) == []


# ── Through the real app: two accounts, never mixed ─────────────────────


@pytest.fixture
def accounts(tmp_path, monkeypatch):
    web = tmp_path / 'web'
    web.mkdir()
    (web / 'index.html').write_text('<html></html>')
    downloads = tmp_path / 'downloads'
    downloads.mkdir()
    monkeypatch.setattr(core_paths, 'DOWNLOAD_DIR', downloads)
    monkeypatch.setattr(core_paths, 'DATABASE_DIR', tmp_path / 'data')
    monkeypatch.setattr(core_paths, 'WEB_GUI_LOCATION', str(web))
    for name in (
        'auth',
        'activity',
        'identity',
        'downloader',
        'settings',
        'track_index',
        'playlist_catalog',
        'playlist_shares',
        'library_visibility',
        'saved_links',
        'taste_quiz',
        'discover',
    ):
        monkeypatch.setattr(
            app_state.state, name, getattr(app_state.state, name, None)
        )
    (tmp_path / 'data').mkdir()
    app = web_app.build_app()
    web_app._open_library_stores(tmp_path / 'data' / 'downtify_monitor.db')
    admin = TestClient(app, base_url='http://testserver')
    assert _sign_in(admin, 'admin', 'downtify').status_code == 200
    created = admin.post(
        '/api/users', json={'username': 'ana', 'password': 'password-2'}
    )
    assert created.status_code == 200
    ana = TestClient(app, base_url='http://testserver')
    assert _sign_in(ana, 'ana', 'password-2').status_code == 200
    anonymous = TestClient(app, base_url='http://testserver')
    return SimpleNamespace(admin=admin, ana=ana, anonymous=anonymous)


def _sign_in(client: TestClient, username: str, password: str) -> Any:
    return client.post(
        '/api/auth/login', json={'username': username, 'password': password}
    )


def test_each_account_has_its_own_quiz(accounts):
    assert accounts.anonymous.get('/api/me/taste-quiz').status_code == 401

    first = accounts.ana.get('/api/me/taste-quiz').json()
    assert first['needs_quiz'] is True
    assert len(first['catalog']['genres']) == len(catalog.GENRES)

    saved = accounts.ana.put(
        '/api/me/taste-quiz',
        json={
            'genres': ['pagode', 'nope'],
            'artists': [{'name': 'Thiaguinho', 'deezer_id': '7'}],
            'auto_enabled': True,
            'weekly_limit': 10,
        },
    )
    assert saved.status_code == 200
    body = saved.json()
    assert body['needs_quiz'] is False
    assert body['answers']['genres'] == ['pagode']
    assert body['auto_enabled'] is True
    assert body['weekly_limit'] == 10

    # The admin's quiz is untouched by Ana's.
    mine = accounts.admin.get('/api/me/taste-quiz').json()
    assert mine['needs_quiz'] is True
    assert mine['answers']['genres'] == []
    assert mine['auto_enabled'] is False


def test_answer_later_and_discovery_options(accounts):
    assert accounts.admin.post('/api/me/taste-quiz/later').json() == {
        'ok': True
    }
    assert accounts.admin.get('/api/me/taste-quiz').json()['needs_quiz'] is (
        False
    )
    options = accounts.admin.patch(
        '/api/me/taste-quiz/discovery',
        json={'auto_enabled': True, 'weekly_limit': 99},
    ).json()
    assert options == {'auto_enabled': True, 'weekly_limit': 50}
    assert accounts.ana.get('/api/me/taste-quiz').json()['auto_enabled'] is (
        False
    )


def test_suggestions_before_the_quiz_are_empty(accounts):
    answer = accounts.ana.get('/api/me/taste-quiz/suggestions').json()
    assert answer['songs'] == []
    assert answer['artists'] == []


def test_artist_search_uses_deezer_ids(accounts, monkeypatch):
    monkeypatch.setattr(
        taste_service.deezer,
        'search_artist',
        lambda query, limit=10: [
            {
                'name': 'Djavan',
                'image_url': 'https://e-cdns-images.dzcdn.net/x.jpg',
                'url': 'https://www.deezer.com/artist/1158',
            }
        ],
    )
    found = accounts.ana.get(
        '/api/me/taste-quiz/artists', params={'query': 'djav'}
    ).json()
    assert found == [
        {
            'name': 'Djavan',
            'deezer_id': '1158',
            'image_url': 'https://e-cdns-images.dzcdn.net/x.jpg',
        }
    ]
    assert (
        accounts.ana.get(
            '/api/me/taste-quiz/artists', params={'query': 'd'}
        ).json()
        == []
    )


def test_one_pick_can_fill_the_largest_weekly_limit() -> None:
    """A week at the highest limit must not run short of songs."""

    room = picker.ARTISTS_PER_PICK * picker.PER_ARTIST
    assert room >= MAX_WEEKLY_LIMIT
    assert taste_service.SUGGESTION_SONGS >= MAX_WEEKLY_LIMIT


def test_album_years_drive_the_weekly_order_only_with_eras(quiz, monkeypatch):
    artists = [{'name': f'Band {i}', 'deezer_id': str(i)} for i in range(1, 4)]
    calls = []

    def albums(url: str, **params: Any) -> dict[str, Any]:
        calls.append(url)
        if url.endswith('/1/albums'):
            raise ValueError('Unavailable')
        return {
            'data': [
                {'title': 'Recent', 'release_date': '2023-01-01'},
                {'title': 'Classic', 'release_date': '1985-05-01'},
            ]
        }

    def top(artist_id: str) -> tuple[str, str, list[dict[str, Any]]]:
        name = f'Band {artist_id}'
        return (
            name,
            '',
            [
                song(name, 'Hit', album_name='Recent'),
                song(name, 'Other', album_name='Unknown'),
                song(name, 'Deep cut', album_name='Classic'),
            ],
        )

    def build() -> list[dict[str, Any]]:
        return taste_service.build_suggestions(
            ANA, quiz=quiz, discover=None, top_songs=top, now=NOW
        )['songs']

    monkeypatch.setattr(taste_service.deezer, '_get_json', albums)
    taste_service._album_years.cache_clear()
    try:
        quiz.save_answers(ANA, {'artists': artists}, NOW)
        assert [s['name'] for s in build()] == ['Hit'] * 3 + ['Other'] * 3
        assert not calls
        quiz.save_answers(ANA, {'artists': artists, 'eras': ['80s']}, NOW)
        picked = build()
        assert [s.get('year') for s in picked[:2]] == ['1985', '1985']
        assert len(picked) == 6
        assert len(calls) == 3
        assert build() == picked
        assert len(calls) == 4
    finally:
        taste_service._album_years.cache_clear()


def test_era_fallback_fills_weekly_limit() -> None:
    pairs = [
        (
            {'name': str(i)},
            [
                song(str(i), 'New', year='2021'),
                song(str(i), 'Old', year='1980'),
            ],
        )
        for i in range(picker.ARTISTS_PER_PICK)
    ]
    picked = picker.pick_songs(
        pairs, {'eras': ['80s']}, limit=MAX_WEEKLY_LIMIT
    )
    assert len(picked) == MAX_WEEKLY_LIMIT
    assert all(s['year'] == '1980' for s in picked[: picker.ARTISTS_PER_PICK])


def test_a_failed_year_lookup_keeps_the_artists_songs(monkeypatch) -> None:
    def broken(_artist_id: str) -> dict[str, str]:
        raise RuntimeError('boom')

    monkeypatch.setattr(taste_service.deezer, 'artist_album_years', broken)
    taste_service._album_years.cache_clear()
    songs = [{'name': 'Tempo Perdido', 'album_name': 'Dois'}]
    now = datetime(2026, 12, 16, tzinfo=timezone.utc)
    assert taste_service._dated_songs('1', songs, now) == songs
