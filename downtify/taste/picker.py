"""From quiz answers to artists and songs (pure: no I/O).

How a quiz becomes suggestions
------------------------------

1. :func:`seed_library` turns the answers into the "library" Discover
   weighs (:func:`downtify.discovery.discover.recommendations`): every
   favourite artist counts a lot, every example artist of a picked genre
   a little, more when a picked mood leans to that genre. Discover then
   asks Deezer who "fans also like" (cached a week, per artist) and ranks
   the related artists - so the quiz reuses Discover's ranking, cache
   and block list instead of a second one.
2. :func:`candidate_artists` puts the favourites, the related artists and
   the genre examples in one ranked list, leaving out everything the
   user said no to: rejected artists, the example artists of rejected
   genres and Discover's block list.
3. :func:`pick_songs` takes those artists' most played songs (Deezer's
   "top" of each) and picks a few from each artist in turn, best artist
   first, so a week isn't ten songs by one band. A song whose year falls
   in a picked decade comes first; songs already queued, explicit songs
   (when the user said so) and songs with a rejected artist are skipped.

What the quiz can't filter: Deezer doesn't say an artist's genre, so a
rejected genre only removes that genre's example artists, not every
artist of the genre; and a song's year is its album's, which for a
compilation or remaster can be far from when it was first released.
"""

from __future__ import annotations

from typing import Any, Iterable

from downtify.discovery.discover import artist_key
from downtify.downloads.naming import title_key
from downtify.taste.catalog import GENRE_BY_ID, MOOD_GENRES, era_of_year

#: Weight of a favourite artist in :func:`candidate_artists`.
FAVOURITE_SCORE = 3.0
#: A related artist's best possible weight (the best one gets it).
RELATED_TOP_SCORE = 2.5
#: Weight of a picked genre's example artist, before mood boosts.
GENRE_SCORE = 1.0
#: Extra weight per picked mood that leans to the genre.
MOOD_BOOST = 0.5
#: Songs from one artist in one pick, at most.
PER_ARTIST = 2
#: How many artists' songs are fetched for one pick.
ARTISTS_PER_PICK = 30


def _mood_boosts(answers: dict[str, Any]) -> dict[str, int]:
    boosts: dict[str, int] = {}
    for mood in answers.get('moods') or []:
        for genre in MOOD_GENRES.get(mood, ()):
            boosts[genre] = boosts.get(genre, 0) + 1
    return boosts


def avoided_keys(answers: dict[str, Any]) -> set[str]:
    """Artist keys the user doesn't want: named, or examples of a
    rejected genre."""

    keys = {artist_key(a['name']) for a in answers.get('avoid_artists') or []}
    for genre_id in answers.get('avoid_genres') or []:
        genre = GENRE_BY_ID.get(genre_id)
        if genre is not None:
            keys |= {artist_key(name) for name in genre.examples}
    keys.discard('')
    return keys


def genre_examples(answers: dict[str, Any]) -> list[tuple[str, float]]:
    """``(artist, weight)`` for the example artists of the picked genres."""

    boosts = _mood_boosts(answers)
    avoided = avoided_keys(answers)
    found: list[tuple[str, float]] = []
    seen: set[str] = set()
    for genre_id in answers.get('genres') or []:
        genre = GENRE_BY_ID.get(genre_id)
        if genre is None:
            continue
        weight = GENRE_SCORE + MOOD_BOOST * boosts.get(genre_id, 0)
        for name in genre.examples:
            key = artist_key(name)
            if key in avoided or key in seen:
                continue
            seen.add(key)
            found.append((name, weight))
    return found


def seed_library(answers: dict[str, Any]) -> list[dict[str, Any]]:
    """The answers as Discover's ``{name, tracks, liked}`` library rows.

    Discover weighs a seed by ``log1p(tracks) + 1.5 log1p(liked)``: a
    favourite gets as much as a well-loved library artist, a genre
    example as much as an artist with a few songs (more with moods).
    """

    rows: list[dict[str, Any]] = []
    avoided = avoided_keys(answers)
    for artist in answers.get('artists') or []:
        if artist_key(artist['name']) in avoided:
            continue
        rows.append({'name': artist['name'], 'tracks': 30, 'liked': 10})
    for name, weight in genre_examples(answers):
        rows.append({'name': name, 'tracks': round(3 * weight), 'liked': 0})
    return rows


def candidate_artists(
    answers: dict[str, Any],
    related: Iterable[dict[str, Any]],
    blocked: Iterable[str] = (),
) -> list[dict[str, Any]]:
    """Favourites, Discover's related artists and genre examples, ranked.

    Each is ``{name, deezer_id, score, kind, because}`` - ``kind`` is
    ``favourite``, ``related`` or ``genre``; ``because`` the artists a
    related one was suggested for.
    """

    excluded = avoided_keys(answers) | {k for k in blocked if k}
    found: dict[str, dict[str, Any]] = {}

    def add(entry: dict[str, Any]) -> None:
        key = artist_key(entry['name'])
        if not key or key in excluded:
            return
        current = found.get(key)
        if current is None or current['score'] < entry['score']:
            found[key] = entry

    for artist in answers.get('artists') or []:
        add({
            'name': artist['name'],
            'deezer_id': artist.get('deezer_id') or '',
            'score': FAVOURITE_SCORE,
            'kind': 'favourite',
            'because': [],
        })
    related = [
        r
        for r in related
        if isinstance(r, dict)
        and r.get('name')
        and artist_key(str(r['name'])) not in excluded
    ]
    top = max((float(r.get('score') or 0) for r in related), default=0.0)
    for row in related:
        share = float(row.get('score') or 0) / top if top > 0 else 0.0
        add({
            'name': str(row['name']),
            'deezer_id': str(row.get('deezer_id') or ''),
            'score': round(RELATED_TOP_SCORE * share, 3),
            'kind': 'related',
            'because': list(row.get('because') or [])[:3],
        })
    for name, weight in genre_examples(answers):
        add({
            'name': name,
            'deezer_id': '',
            'score': weight,
            'kind': 'genre',
            'because': [],
        })
    return sorted(
        found.values(), key=lambda a: (-a['score'], a['name'].casefold())
    )


def spread(artists: list[dict[str, Any]], count: int) -> list[dict[str, Any]]:
    """The *count* artists to fetch songs for: favourites, related and
    genre artists taken in turn (each list best first), so a pick always
    mixes the user's own artists with new ones."""

    queues = {
        kind: [a for a in artists if a['kind'] == kind]
        for kind in ('favourite', 'related', 'genre')
    }
    chosen: list[dict[str, Any]] = []
    while len(chosen) < count and any(queues.values()):
        for kind in ('related', 'favourite', 'related', 'genre'):
            if queues[kind] and len(chosen) < count:
                chosen.append(queues[kind].pop(0))
    return chosen


def song_key(song: dict[str, Any]) -> str:
    """Two releases of the same song share this key (lead artist and the
    title without "(Remastered)"-like extras)."""

    artists = song.get('artists') or []
    lead = artists[0] if isinstance(artists, list) and artists else ''
    title = title_key(str(song.get('name') or ''))
    lead_key = artist_key(str(lead))
    return f'{lead_key}|{title}' if lead_key and title else ''


def pick_songs(
    artist_songs: Iterable[tuple[dict[str, Any], list[dict[str, Any]]]],
    answers: dict[str, Any],
    *,
    limit: int,
    exclude: Iterable[str] = (),
    per_artist: int = PER_ARTIST,
) -> list[dict[str, Any]]:
    """Up to *limit* songs, a few per artist in turn (best artist first).

    *artist_songs* is ``(artist, songs)`` per candidate artist, the songs
    in the artist's own popularity order. Each picked song is the song
    dict plus ``key``, ``artist`` (whose list it came from), ``kind`` and
    ``because``.
    """

    if limit <= 0:
        return []
    skip = set(exclude)
    avoided = avoided_keys(answers)
    no_explicit = bool(answers.get('avoid_explicit'))
    eras = list(answers.get('eras') or [])

    # Round-robin across artists within each tier, sharing artist caps.
    tiers: list[list[tuple[dict[str, Any], list[dict[str, Any]]]]] = [
        [],
        [],
        [],
    ]
    for artist, songs in sorted(
        artist_songs, key=lambda pair: -float(pair[0].get('score') or 0)
    ):
        groups: list[list[dict[str, Any]]] = [[], [], []]
        for song in songs or []:
            if not isinstance(song, dict) or not song.get('name'):
                continue
            if no_explicit and song.get('explicit'):
                continue
            names = song.get('artists') or []
            if any(artist_key(str(n)) in avoided for n in names):
                continue
            era = era_of_year(song.get('year')) if eras else ''
            tier = 0 if not eras or era in eras else (1 if not era else 2)
            groups[tier].append(song)
        for lanes, group in zip(tiers, groups):
            lanes.append((artist, group))

    picked: list[dict[str, Any]] = []
    taken: dict[int, int] = {}
    for lanes in tiers:
        progress = True
        while len(picked) < limit and progress:
            progress = False
            for index, (artist, songs) in enumerate(lanes):
                if len(picked) >= limit:
                    break
                if taken.get(index, 0) >= per_artist:
                    continue
                while songs:
                    song = songs.pop(0)
                    key = song_key(song)
                    if not key or key in skip:
                        continue
                    skip.add(key)
                    picked.append({
                        **song,
                        'key': key,
                        'artist': artist['name'],
                        'kind': artist.get('kind', ''),
                        'because': list(artist.get('because') or []),
                    })
                    taken[index] = taken.get(index, 0) + 1
                    progress = True
                    break
    return picked
