# Resolve descriptions before matching audio

## Normalize inputs

For a Spotify link start at `downtify/metadata/spotify.py:resolve`. Use `fetch_embed_entity` for public embed metadata without a developer key. Keep source IDs, title, ordered artists, album, duration with explicit units, artwork and explicit status when available. Preserve missing values so enrichment can distinguish unknown fields.

For playlists use `playlist_info_and_tracks`. Preserve the personal/companion path if porting. For embed data, retain the playlist name and cover, extract the anonymous token with `_token_from_embed_payload` and attempt `_graphql_all_tracks`. Preserve previews. A missing token or failed pagination can leave only a limited embed list. Surface partial results when detectable.

Use `_embed_row_track` to unwrap rows and preserve a sibling `subtitle`. Artist names may be joined there. Reuse `_artists_from_subtitle` because a plain comma can be part of a name. Use playlist artwork as a display fallback when individual art is missing. Keep looking for release-specific art before tagging.

## Search and enrich

- For text queries use `downtify/sources/providers.py:search_songs`, `search_albums` or `search_artists`. For a resolved song use `find_match` and inspect title, artist, version and duration before accepting a candidate. Keep provider identity separate from the catalog ID.
- In `downtify/metadata/deezer.py` use `finder_search` for discovery, `search_artist` and `resolve_artist_id` for artist identity, and `search_albums_by` to disambiguate releases.
- In `downtify/metadata/itunes.py` use `fetch_genre` and `fetch_artwork_url` for gaps. Use `store_match` for a store link and optional price. Leave a missing match empty.

Test a wrapped playlist row, an artist containing a comma, a missing cover, pagination failure and a live version competing with a studio recording. Stub all provider calls. Verify that no audio job starts while browsing.

## Implement one resolver at a time

Start with a deterministic text adapter. Accept query text and return an array.
Separate the catalog search from the later decision to fetch audio.
A blank result is valid and must leave the job queue unchanged.

`downtify/web/routes/search.py:82`

```python
@router.get('/api/songs/search')
def search_endpoint(
    query: str = Query(''), request: Request = None
) -> list[dict[str, Any]]:
    if library_only.enabled(state.settings):
        return library_only.search(access.entries_for_request(request), query)
    results = providers.search_songs(query, limit=20)
    if results:
        return [{**song, 'download_by_metadata': True} for song in results]
    q = query.strip()
    if not q or 'slskd' not in app_settings.effective_audio_providers(
        state.settings
    ):
        return []
```

GET /api/songs/search?query=Fixture needs no body.
The normal provider branch marks results for metadata-based download.
The library-only branch must search the authorized subset locally.
With slskd enabled a fallback stub can describe an unresolved query.
Keep that distinct from a verified match when rendering results.

For a pasted link use GET /api/url?url=<encoded-link> without a body.
The HTTP adapter dispatches directly by kind. A track returns one object and albums or playlists return rows.
Use playlist_info_and_tracks when the caller also needs the collection name.

`downtify/web/routes/search.py:210`

```python
@router.get('/api/song/url')
def song_url_endpoint(url: str = Query(...)):
    return _resolve_url(url)


@router.get('/api/url')
def url_endpoint(url: str = Query(...)):
    return _resolve_url(url)


def _resolve_url(url: str):
    spotify_parsed = spotify.parse_spotify_url(url)
    if spotify_parsed is not None:
        kind, sid = spotify_parsed
        try:
            if kind == 'track':
                return spotify.track_from_id(sid, with_album=True)
            if kind == 'album':
                return spotify.album_tracks_from_id(sid)
            if kind == 'playlist':
                return spotify.playlist_tracks_from_id(sid)
        except Exception as exc:
            logger.exception('Failed to resolve Spotify URL {}', url)
            raise HTTPException(status_code=502, detail=str(exc)) from exc
```

## Parse playlist rows

Build fixtures for a direct track, an album, and a playlist containing a wrapped row.
Give one artist a comma in its name. Preserve a nonbreaking space after a separator.
A generic split on commas creates fictitious collaborators.

`downtify/metadata/spotify.py:926`

```python
    if not isinstance(subtitle, str) or not subtitle:
        return []
    return [
        {'name': ' '.join(name.replace('\xa0', ' ').split())}
        for name in re.split(r'\s*(?:,\xa0|，)\s*', subtitle)
        if name.strip()
    ]
```

`downtify/metadata/spotify.py:272`

```python
def _embed_row_track(item: dict[str, Any]) -> Optional[dict[str, Any]]:
    """Track dict for a playlist/album embed row.

    Rows often nest the payload under ``track`` while the artist line lives in
    a sibling ``subtitle`` field on the wrapper — copy it onto the track so
    :func:`_artist_names` can see it.
    """

    inner = item.get('track')
    if isinstance(inner, dict):
        sub = item.get('subtitle')
        if isinstance(sub, str) and sub.strip() and not inner.get('subtitle'):
            return {**inner, 'subtitle': sub}
        return inner
    return item if isinstance(item, dict) else None
```

Preserve the order of artists and keep their names as data.
Retain the source ID even if two entries display identical titles.
Do not deduplicate a playlist by title. A repeat may be intentional.
For rows without art show the collection cover while looking for track art.
Mark inferred fields in your own adapter so a later authoritative value wins.

## Fetch beyond the first page

`downtify/metadata/spotify.py:1244`

```python
def playlist_info_and_tracks(
    playlist_id: str,
) -> tuple[str, list[dict[str, Any]]]:
    """Return ``(playlist_name, tracks)`` fetching all tracks via partner GraphQL."""
    personal = spotify_companion.personal_playlist(playlist_id)
    if personal is not None:
        return personal[0] or playlist_id, personal[1]
    payload = _playlist_embed_or_companion(playlist_id)
    if isinstance(payload, tuple):
        return payload[0] or playlist_id, payload[1]
    entity = _entity_from(payload)
    embed_name = entity.get('name') or entity.get('title') or playlist_id
    _note_playlist_cover(playlist_id, entity)
```

`downtify/metadata/spotify.py:1257`

```python
    token = _token_from_embed_payload(payload)
    if token:
        try:
            graphql_name, tracks = _graphql_all_tracks(playlist_id, token)
            return graphql_name or embed_name, _with_embed_previews(
                tracks, entity
            )
        except Exception:
            logger.opt(exception=True).warning(
                'GraphQL pagination failed for {}; using embed data (limited)',
                playlist_id,
            )
    return embed_name, _parse_playlist_tracks(entity)
```

Keep the token request-scoped and out of diagnostics.
Mock a short first page, a full second page and a final partial page.
Compare the ordered IDs from the returned tuple against the fixture.
Simulate failure after a page and inspect the limited fallback.
Record whether pagination succeeded separately in a new implementation.
The existing tuple alone cannot certify completeness.
Never use a partial snapshot to infer that missing songs were deleted.

## Enrich and match

`downtify/metadata/deezer.py:1864`

```python
def search_albums_by(artist: str, title: str) -> list[dict[str, Any]]:
    """Deezer albums that may be *artist*'s *title*, as
    :func:`_finder_album_row` rows, best match first - for matching an
    album found elsewhere (Spotify) back to Deezer.
```

`downtify/metadata/itunes.py:291`

```python
def fetch_artwork_url(song: dict[str, Any], size: int = 1200) -> str:
    """Return an iTunes cover URL for *song* at *size* px, or ``""``.

    Same matching as :func:`fetch_genre`: artist and title must line up,
    with a title-only fallback for differing "feat." credits.
    """
```

Query by artist and title, then compare album and duration before accepting art.
Preserve the original title for display when normalizing punctuation for search.
Use a single internal duration unit and convert at adapter boundaries.
Distinguish unknown duration from a measured zero-length file.
Keep album editions separate when a deluxe release changes track numbers.
Preserve known explicit flags and do not infer clean audio from missing data.

`downtify/sources/providers.py:1570`

```python
def find_match(
    song: dict[str, Any],
) -> tuple[Optional[str], Optional[dict[str, Any]]]:
    """Return ``(videoId, full_result)`` that best matches ``song``.

    YouTube Music is searched first (see :func:`_find_youtube_music_match`)
    since its catalog uploads carry the cleanest audio. Some songs are
    missing there, or only present as a different recording, so when it
    finds nothing — or only a hit whose length is off by more than
    :data:`_STRONG_MATCH_MAX_DURATION_DIFF` — standard YouTube is searched
    too (:func:`_find_match_via_youtube`). A YouTube hit replaces a weak
    YouTube Music one only when its length is strictly closer.

    The full result is the raw ytmusicapi search hit and is useful for
    enrichment (album name, fallback cover, etc.); it is ``None`` for a
    standard-YouTube match, which carries no catalog metadata. Both
    elements are ``None`` if no acceptable match is found.
```

Return the selected source identity to the acquisition service.
When testing the scorer, include covers, live recordings and instrumental versions.
Vary one feature at a time to isolate a mistaken match.
Run a second case with no defensible candidate and require a visible miss.
Cache fixture responses locally and inject failures at each adapter boundary.

## Reproduce and check from the repository root

```sh
rg -n "_embed_row_track|_graphql_all_tracks|_with_embed_previews" downtify/metadata/spotify.py
uv run pytest -q tests/test_spotify_embed.py tests/test_spotify_url.py tests/test_providers.py
```

- `tests/test_spotify_embed.py` — `test_embed_row_track_merges_wrapper_subtitle_onto_nested_track`
- `tests/test_spotify_url.py` — `test_parse_track_url`
- `tests/test_providers.py` — `test_enrich_from_match_backfills_artists_when_empty`
