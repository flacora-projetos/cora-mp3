# Application boundaries

Follow `web → services → domain → core`. Keep HTTP parsing in routes, orchestration in services, provider and library rules in domain modules, and database and path handling in core.

## Assemble a vertical slice

1. Use `main.py` → `downtify/cli.py` → `downtify/web/app.py:build_app`. Initialize storage before launching workers. Use `downtify/core/db/` for database access and read `downtify.core.paths.DOWNLOAD_DIR` at runtime so tests can substitute a temporary directory.
2. Keep shared runtime objects in `downtify/services/state.py`. Register routers in `downtify/web/routers.py`. Resolve the principal through `downtify/web/deps.py` at the request boundary. Pass concrete IDs to workers that outlive the request.
3. Index a local fixture with `downtify/library/catalog.py`. Connect `list_tracks`, `get_cover` and `serve_media` in `downtify/web/routes/files.py` to a list and an audio element. Validate paths against the library root and enforce any required read permissions before opening a file.
4. Keep the selected track, queue, current time, duration and playing state together. Update from audio events, handle ended and error, and seek on user input. For remote playback inspect `downtify/web/routes/stream.py` and `GET /api/stream/file?video_id=…`. Check seeking separately for local and remote media.
5. Add `POST /api/download/url` in `downtify/web/routes/downloads.py` through `downtify/services/downloads.py`. Register jobs before processing. Use `ConnectionManager` in services/state.py for progress and reload queue state after reconnect. Refresh the catalog after completion.
6. In `frontend/src/router/index.js`, lazy-load views inside `frontend/src/components/shell/AppShell.vue`. Keep playback alive across navigation. Use `NowPlaying.vue` in the same directory for expanded playback. Distinguish loading, empty, failed and populated views.

## Run an existing checkout

With dependencies available, run `uv run python main.py web` and `npm --prefix frontend run dev` in separate terminals. For production run `npm --prefix frontend run build` and serve `frontend/dist` through `downtify/web/static.py:SPAStaticFiles`. Register API and invitation routes before the SPA fallback. Check that a deep link renders Vue and an API request returns its expected content type.

## Bootstrap from an empty directory

Use separate Python and Node projects under one root.
For a port, keep pyproject.toml, uv.lock and the frontend lockfile together.
For a fresh implementation, this is a minimal starting dependency set.
Run setup commands only in a development environment with package access.

```sh
uv init --bare
uv add fastapi uvicorn loguru requests httpx yt-dlp mutagen ytmusicapi
uv add --dev pytest
npm create vite@latest frontend -- --template vue
npm --prefix frontend install vue-router @vueuse/core tailwindcss @tailwindcss/vite
```

Add main.py, a downtify package and web, services, library and core subpackages.
Give the launcher a web command and supply the app factory to Uvicorn.
Start with one process so two schedulers cannot enqueue the same batch.
Create the data directory separately from the media root.
Keep an absolute, configurable path for each and refuse traversal after resolution.
Use SQLite for the first local database and a transaction per related group of writes.
Initialize SQLite tables in the stores. Apply pending PostgreSQL migrations before starting workers.
Exercise both new installs and upgrades from a populated snapshot.
Keep dialect-specific behavior behind core/db if adding PostgreSQL.

## Bring up the HTTP surface

`downtify/web/app.py:1077`

```python
    app.include_router(radio_router)
    for api_router in routers.ROUTERS:
        app.include_router(api_router)

    app.mount(
        '/downloads',
        LibraryAudioFiles(directory=str(paths.DOWNLOAD_DIR)),
        name='downloads',
    )
    app.mount(
        '/',
        SPAStaticFiles(directory=paths.WEB_GUI_LOCATION, html=True),
        name='static',
    )
    return app
```

The first matching mount wins. A root mount above the routers swallows API calls.
Keep invitation HTML outside Vue so a direct visit gets the server response.
For a fresh server, add a health probe before introducing any provider.
Use the status and response body to distinguish a database failure from a routing error.

`downtify/web/routes/system.py:48`

```python
@router.get('/api/health')
def get_health() -> Any:
    """Liveness probe: the process is up and FastAPI is serving requests.

    Deliberately doesn't check the downloader/monitor DB — those are
    only set up once ``downtify/web/app.py``'s startup hook finishes, so gating
    health on them would report unhealthy during the brief, normal
    window right after boot. Docker's ``HEALTHCHECK`` already has a
    ``--start-period`` for that.

    The one exception is a PostgreSQL server that cannot be reached:
    then the answer is ``503`` (``database_unavailable``). On SQLite
    ``healthcheck()`` is ``None`` and nothing changes. Runs as a plain
    ``def`` handler, so FastAPI keeps the ``select 1`` off the loop.
    """
    try:
        db_ok = db_runtime.healthcheck()
    except Exception:
        logger.opt(exception=True).debug('Database healthcheck failed')
        db_ok = False
    if db_ok is False:
        return JSONResponse(
            {'status': 'database_unavailable'}, status_code=503
        )
    return {'status': 'ok', 'version': state.version}
```

Build the catalog from one authorized fixture in the configured downloads folder.
Store its library-relative path, title, artist and duration alongside a stable key.
Keep absolute host paths out of all browser payloads.
Return an array for a successful empty listing so clients can render an empty state.

`downtify/web/routes/files.py:86`

```python
@router.get('/tracks')
def list_tracks(request: Request) -> list[dict]:
```

`downtify/web/routes/files.py:132`

```python
        tracks = access.visible_entries(
            list_entries_for_playlist(ctx, files), request
        )
    else:
        tracks = access.entries_for_request(request)
        tracks.sort(key=lambda t: t['file'])
    if artist or album or q or limit:
        tracks = filter_library_entries(
            tracks, artist=artist, album=album, q=q, limit=limit
        )
    return tracks
```

Each row includes file, title, artist, artists, album and has_cover.
Pass the returned file through the media route, preserving directory separators.
Check the response MIME type and a byte range before adding queue logic.
A JSON parser seeing an HTML document usually indicates a fallback or proxy error.

## Job lifecycle

Start with a fake resolver returning one known song.
Allocate a job ID before starting work so early progress has a destination.
Persist the requesting ID explicitly. A background task has no browser session.
Concurrent requests for the same song join the active job. Preserve the requester set so both listeners receive credit.

`downtify/services/downloads.py:504`

```python
def register_job(
    song: dict[str, Any], status: str = 'queued', user_id: int = 0
) -> str:
    """Register a queue job, joining the running one when there is one.

    Two accounts asking for the same track share one job row (keyed by
    the song id as before): the requester joins ``user_ids``, an active
    job is never reset by a newcomer, and a finished one restarts fresh
    - the retry/re-download behavior stays exactly as it was.
    """

    song_id = str(song.get('song_id') or song.get('url') or id(song))
    job = state.download_jobs.get(song_id)
    if job is None:
        job = {
            'song': song,
            'status': status,
            'progress': 0,
            'message': '',
            'provider': '',
            'filename': None,
            'user_ids': set(),
        }
        state.download_jobs[song_id] = job
```

Move synchronous resolution and tagging off the event loop.
Connect to /api/ws?client_id=fixture with the authenticated browser session.
The client identifier is required and does not establish identity.
Send progress through the shared connection manager and reload on reconnect.
Use an authoritative queue read after reconnect because notifications can be missed.

`downtify/web/routes/downloads.py:424`

```python
@router.post('/api/download/url')
async def download_endpoint(
    request: Request,
    url: str = Query(...),
    client_id: str = Query(''),
    client_hints: Optional[dict[str, Any]] = Body(None),
):
    if state.downloader is None:
        raise HTTPException(status_code=500, detail='Downloader not ready')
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

Return the stored filename on normal completion. The skip-owned branch returns an object.
Build a separate error state for missing storage and for an unavailable downloader.
After completion invalidate affected lists and compare the new row to the file on disk.

## Checkout build order

Run the build before testing the mounted SPA. Development Vite and the production
static mount exercise different code. Use a disposable data directory and no live credentials.
The application can start background services, so isolate outbound traffic for an offline lab.

## Reproduce and check from the repository root

```sh
uv sync --frozen
npm --prefix frontend ci
npm --prefix frontend run build
uv run python main.py web
# Run the checks below in a second terminal.
uv run pytest -q tests/test_health.py tests/db/test_migrations.py
npm --prefix frontend test -- src/__tests__/playerResume.test.js
```

- `tests/test_health.py` — `test_health_returns_ok_status`
- `tests/db/test_migrations.py` — `test_discover_sorts_by_version`
- `frontend/src/__tests__/playerResume.test.js`
