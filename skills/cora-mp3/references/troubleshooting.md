# Isolate a failed request

Use a disposable library, a signed-in test listener and a known authorized fixture.
Record the failing stage, HTTP status and sanitized error class.
Remove tokens, cookies, filenames with personal data and private URLs from reports.
Reproduce once with a fake upstream before changing live configuration.

## YouTube asks to sign in

Separate metadata resolution from audio extraction.
If search works and the extractor fails, changing the search API will not help.
Check the runtime inside the worker image and confirm the selected client order.

`downtify/sources/ytdlp/runtime.py:33`

```python
DEFAULT_PLAYER_CLIENTS = (
    'tv_samsung',
    'visionos',
    'ios',
    'android',
    'web_embedded',
    'mweb',
    'web',
    'tv',
)
```

Older instructions mention only tv and mweb. The default list is broader.
Review DOWNTIFY_YT_PLAYER_CLIENTS and remove accidental overrides in a test instance.
Check the installed extractor version and JavaScript runtime before retrying.
Do not treat a successful metadata request as proof of playable formats.
Some clients reject cookies or require additional provider authorization.
Use only authorized sessions and a dedicated secondary account where permitted.
Mount the cookie export privately and verify DOWNTIFY_COOKIES_FILE is readable.
Never paste its contents into a ticket or expose them to the browser.
Stop on persistent access challenges and offer local import.
See [Audio](audio.md) for job isolation and cookie handling.

## ffmpeg is missing or conversion fails

Run these in the same image and user context as the downloader.

```sh
docker compose -f deploy/docker-compose.yml exec app ffmpeg -version
docker compose -f deploy/docker-compose.yml exec app ffprobe -version
docker compose -f deploy/docker-compose.yml exec app deno --version
```

`Dockerfile:77`

```text
COPY --from=ffmpeg-bin /ffmpeg /usr/local/bin/ffmpeg
COPY --from=ffmpeg-bin /ffprobe /usr/local/bin/ffprobe
```

A missing executable points to packaging or PATH.
An execution-format error suggests the wrong target architecture.
A successful version check with a failed encode calls for a local tone test.
Run the conversion and full decode from [Audio](audio.md).
Check free space and output permissions before retrying a remote request.

## Artwork is blank

Choose a file from GET /tracks and use its exact relative path.
GET /cover?file=<encoded-path> has no body and should return image bytes.
Compare it with the same request plus &size=150.

`downtify/web/routes/files.py:386`

```python
@router.get('/cover')
def get_cover(file: str, size: str = ''):
    """A library track's cover. ``size=150|300|600`` (longest side,
    px) serves a scaled copy cached under ``<data>/cover_thumbs``, for
    lists and grids that show it small; without it, the full image."""
    # Resolved and confined to the downloads or slskd folder, which
    # prevents path traversal.
    full = read_library_file(file)
    if full is None:
        raise HTTPException(status_code=404, detail='File not found')

    thumbs = app_state.state.cover_thumbs
```

`downtify/tagging/cover_art.py:155`

```python
def extract_cover_art(path: Path) -> tuple[bytes | None, str | None]:
    """Embedded tags first, then ``cover.jpg`` / ``folder.jpg`` in the same folder."""

    data, mime = extract_embedded_cover(path)
    if data:
        return data, mime
    return extract_folder_cover(path)
```

If both fail, compare the file path against the media request first.
Inspect embedded APIC, Picture, covr or the Vorbis picture block.
Check folder art separately so a fallback cannot mask a failed write.
If only the thumbnail fails, inspect cover_thumbs ownership and available space.
If both succeed, inspect the image URL, MIME type and frontend fallback.
After retagging refresh metadata and verify the full image before the grid.
When changing cached columns update META_VERSION and both schema paths
in the library cache implementation, including _ADDED_COLUMNS.

## Spotify stops near 100 tracks

Compare ordered fixture IDs before and after resolution.
An embed-only list can end around 50–100 rows.
Inspect the companion branch, token presence and pagination outcome.
Never log the token itself.

`downtify/metadata/spotify.py:1255`

```python
    embed_name = entity.get('name') or entity.get('title') or playlist_id
    _note_playlist_cover(playlist_id, entity)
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

Mock a tokenless embed, then a paginated success and a later-page failure.
If the resolver returns all rows, inspect filtering and rendering downstream.
If it falls back, report the result as limited and preserve existing playlist entries.
See [Search](search.md) for wrapped rows and subtitle parsing.

## Docker reports permission denied

Inspect both host bind mounts and the actual container process.

```sh
ls -ldn deploy/data deploy/music
docker compose -f deploy/docker-compose.yml exec app id
docker compose -f deploy/docker-compose.yml exec app sh -c 'ls -ldn /data /downloads'
docker compose -f deploy/docker-compose.yml exec app sh -c 'test -w /data && test -w /downloads'
```

`entrypoint.sh:1`

```sh
#!/bin/sh

LOG_LEVEL="${DOWNTIFY_LOG_LEVEL:-info}"
```

The image declares UID and GID defaults but the launcher executes Python directly.
Inspect the running Python process when using a custom entrypoint.
Match the service user and group to the intended writable directories.
For an explicit Compose user verify read access to the program too.
Grant only required access. Avoid recursive public write permissions.
Test a disposable create, rename and delete under each mount as that identity.
A writable database file alone cannot guarantee journal creation beside it.

## HTTPS works but queue progress freezes

Inspect the authenticated browser's network panel for the WebSocket handshake.

`deploy/Caddyfile:1`

```text
musica.exemplo.com {
	encode zstd gzip
	reverse_proxy app:8000
}
```

`downtify/web/routes/system.py:86`

```python
@router.websocket('/api/ws')
async def websocket_endpoint(
    ws: WebSocket, client_id: str = Query(...)
) -> None:
    principal = (ws.scope.get('state') or {}).get('principal')
    user_id = getattr(principal, 'user_id', 0) or 0
```

Connect to /api/ws?client_id=fixture using the secure WebSocket scheme on HTTPS.
Expect an upgrade and frames, not a JSON response or a Vue document.
A missing client_id fails validation. Check cookies and origin on access errors.
A gateway failure warrants checking the shared network and upstream listener.
Keep Caddy's reverse_proxy and avoid stripping /api from the path.
Check any outer proxy for upgrade support and idle timeouts.
Reconnect and reload the authoritative queue before declaring jobs lost.
Finally verify byte-range seeking independently of WebSocket traffic.

## Reproduce and check from the repository root

```sh
docker compose -f deploy/docker-compose.yml config --quiet
docker compose -f deploy/docker-compose.yml ps
uv run pytest -q tests/test_yt_player_clients.py tests/test_cover_art.py tests/test_spotify_embed.py tests/test_stream.py
npm --prefix frontend test -- src/__tests__/playerStream.test.js
```

- `tests/test_yt_player_clients.py` — `test_every_default_client_is_known_to_ytdlp`
- `tests/test_cover_art.py` — `test_extract_folder_cover_reads_cover_jpg`
- `tests/test_spotify_embed.py` — `test_embed_row_track_merges_wrapper_subtitle_onto_nested_track`
- `tests/test_stream.py` — `test_clean_video_id_accepts_an_11_char_id`
- `frontend/src/__tests__/playerStream.test.js`
