"""What the taste quiz asks, and how an answer is read back.

The choices are fixed lists with stable ids (the answers keep the ids,
the labels live here and in the web page): genres with two or three
example artists each, decades, moods, and what the user does *not* want
to hear. Labels are Brazilian Portuguese - the mod's only language.

:func:`clean_answers` is the one place a submitted quiz is validated:
unknown ids are dropped, lists are capped, a genre both liked and
rejected counts as rejected.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

#: Most favourite (or rejected) artists one quiz keeps.
MAX_ARTISTS = 30
#: Longest artist name kept.
MAX_NAME_LENGTH = 120


@dataclass(frozen=True)
class Genre:
    id: str
    label: str
    #: Two or three well-known artists, shown as examples and used as
    #: discovery seeds when the genre is picked.
    examples: tuple[str, ...]
    #: Brazilian (``True``) or international.
    national: bool


GENRES: tuple[Genre, ...] = (
    # Nacionais
    Genre(
        'mpb', 'MPB', ('Caetano Veloso', 'Gilberto Gil', 'Marisa Monte'), True
    ),
    Genre(
        'bossa_nova',
        'Bossa nova',
        ('João Gilberto', 'Tom Jobim', 'Nara Leão'),
        True,
    ),
    Genre(
        'samba',
        'Samba',
        ('Cartola', 'Beth Carvalho', 'Martinho da Vila'),
        True,
    ),
    Genre(
        'pagode', 'Pagode', ('Thiaguinho', 'Sorriso Maroto', 'Péricles'), True
    ),
    Genre(
        'sertanejo',
        'Sertanejo',
        ('Jorge & Mateus', 'Marília Mendonça', 'Henrique & Juliano'),
        True,
    ),
    Genre(
        'forro',
        'Forró e piseiro',
        ('Luiz Gonzaga', 'Falamansa', 'Wesley Safadão'),
        True,
    ),
    Genre(
        'rock_nacional',
        'Rock nacional',
        ('Legião Urbana', 'Titãs', 'Os Paralamas do Sucesso'),
        True,
    ),
    Genre('funk', 'Funk', ('Anitta', 'Ludmilla', 'MC Kevin o Chris'), True),
    Genre(
        'rap_nacional',
        'Rap nacional',
        ("Racionais MC's", 'Emicida', 'Criolo'),
        True,
    ),
    Genre(
        'axe',
        'Axé',
        ('Ivete Sangalo', 'Daniela Mercury', 'Chiclete com Banana'),
        True,
    ),
    Genre(
        'gospel',
        'Gospel',
        ('Aline Barros', 'Fernandinho', 'Anderson Freire'),
        True,
    ),
    Genre(
        'romanticas',
        'Românticas e flashback',
        ('Roberto Carlos', 'Lionel Richie', 'Phil Collins'),
        True,
    ),
    # Internacionais
    Genre(
        'pop', 'Pop', ('Michael Jackson', 'Dua Lipa', 'Taylor Swift'), False
    ),
    Genre('rock', 'Rock', ('Queen', 'The Beatles', 'Foo Fighters'), False),
    Genre(
        'metal', 'Metal', ('Metallica', 'Iron Maiden', 'Black Sabbath'), False
    ),
    Genre(
        'hip_hop',
        'Hip-hop e rap',
        ('Eminem', 'Kendrick Lamar', 'Drake'),
        False,
    ),
    Genre(
        'rnb_soul',
        'R&B e soul',
        ('Marvin Gaye', 'Stevie Wonder', 'Beyoncé'),
        False,
    ),
    Genre(
        'eletronica',
        'Eletrônica',
        ('Daft Punk', 'Calvin Harris', 'Avicii'),
        False,
    ),
    Genre(
        'jazz_blues',
        'Jazz e blues',
        ('Miles Davis', 'Nina Simone', 'B.B. King'),
        False,
    ),
    Genre('reggae', 'Reggae', ('Bob Marley', 'Natiruts', 'UB40'), False),
    Genre('latina', 'Latina', ('Shakira', 'Bad Bunny', 'Juanes'), False),
    Genre(
        'indie',
        'Indie e alternativo',
        ('Arctic Monkeys', 'Radiohead', 'Tame Impala'),
        False,
    ),
    Genre(
        'country',
        'Country',
        ('Johnny Cash', 'Dolly Parton', 'Shania Twain'),
        False,
    ),
    Genre(
        'classica',
        'Clássica e instrumental',
        ('Ludovico Einaudi', 'Hans Zimmer', 'André Rieu'),
        False,
    ),
)
GENRE_BY_ID: dict[str, Genre] = {genre.id: genre for genre in GENRES}

#: ``(id, label, first year, last year)``.
ERAS: tuple[tuple[str, str, int, int], ...] = (
    ('60s', 'Anos 60', 1960, 1969),
    ('70s', 'Anos 70', 1970, 1979),
    ('80s', 'Anos 80', 1980, 1989),
    ('90s', 'Anos 90', 1990, 1999),
    ('2000s', 'Anos 2000', 2000, 2009),
    ('2010s', 'Anos 2010', 2010, 2019),
    ('2020s', 'De 2020 para cá', 2020, 2099),
)
ERA_IDS = tuple(era[0] for era in ERAS)

#: ``(id, label, genres the mood leans to)``: a picked mood makes those
#: genres' example artists count more as seeds.
MOODS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    (
        'trabalhar',
        'Trabalhar ou estudar',
        ('mpb', 'bossa_nova', 'jazz_blues', 'indie', 'classica'),
    ),
    (
        'treinar',
        'Treinar',
        (
            'rock',
            'metal',
            'funk',
            'hip_hop',
            'rap_nacional',
            'eletronica',
            'pop',
        ),
    ),
    (
        'relaxar',
        'Relaxar',
        (
            'mpb',
            'bossa_nova',
            'jazz_blues',
            'reggae',
            'classica',
            'rnb_soul',
            'indie',
        ),
    ),
    (
        'festa',
        'Festa',
        (
            'pagode',
            'samba',
            'funk',
            'sertanejo',
            'axe',
            'forro',
            'pop',
            'eletronica',
            'latina',
        ),
    ),
    (
        'viajar',
        'Viajar ou dirigir',
        (
            'rock_nacional',
            'rock',
            'sertanejo',
            'pop',
            'romanticas',
            'country',
            'mpb',
        ),
    ),
)
MOOD_IDS = tuple(mood[0] for mood in MOODS)
MOOD_GENRES: dict[str, tuple[str, ...]] = {
    mood_id: genres for mood_id, _label, genres in MOODS
}

_DEEZER_ARTIST = re.compile(r'deezer\.com/(?:[a-z]{2}/)?artist/(\d+)')


def catalog() -> dict[str, Any]:
    """The quiz's choices, as the web page shows them."""

    return {
        'genres': [
            {
                'id': genre.id,
                'label': genre.label,
                'examples': list(genre.examples),
                'national': genre.national,
            }
            for genre in GENRES
        ],
        'eras': [{'id': era_id, 'label': label} for era_id, label, *_ in ERAS],
        'moods': [
            {'id': mood_id, 'label': label} for mood_id, label, _g in MOODS
        ],
    }


def deezer_id_from_url(url: Any) -> str:
    """The Deezer artist id in a ``deezer.com/artist/<id>`` link, or ''."""

    match = _DEEZER_ARTIST.search(str(url or ''))
    return match.group(1) if match else ''


def _ids(value: Any, allowed: tuple[str, ...]) -> list[str]:
    if not isinstance(value, list):
        return []
    seen: list[str] = []
    for item in value:
        text = str(item or '').strip()
        if text in allowed and text not in seen:
            seen.append(text)
    return seen


def _artists(value: Any) -> list[dict[str, str]]:
    """``[{name, deezer_id}]`` from names or ``{name, deezer_id}`` rows."""

    if not isinstance(value, list):
        return []
    found: list[dict[str, str]] = []
    keys: set[str] = set()
    for item in value:
        if isinstance(item, dict):
            name = str(item.get('name') or '').strip()
            deezer_id = str(item.get('deezer_id') or '').strip()
        else:
            name, deezer_id = str(item or '').strip(), ''
        name = name[:MAX_NAME_LENGTH]
        key = name.casefold()
        if not name or key in keys:
            continue
        keys.add(key)
        found.append({
            'name': name,
            'deezer_id': deezer_id if deezer_id.isdigit() else '',
        })
        if len(found) >= MAX_ARTISTS:
            break
    return found


GENRE_IDS = tuple(GENRE_BY_ID)


def clean_answers(payload: Any) -> dict[str, Any]:
    """A submitted quiz, validated: ``{genres, artists, eras, moods,
    avoid_genres, avoid_artists, avoid_explicit}``."""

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


def empty_answers() -> dict[str, Any]:
    return clean_answers({})


def era_of_year(year: Any) -> str:
    """The era id a year falls in, or '' (unknown or before 1960)."""

    try:
        value = int(str(year or '')[:4])
    except ValueError:
        return ''
    for era_id, _label, first, last in ERAS:
        if first <= value <= last:
            return era_id
    return ''
