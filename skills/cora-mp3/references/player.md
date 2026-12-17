# Playback from queue to speakers

## Start with one local track

Build frontend/src/model/player.js as the single owner of the transport.
Use one audio element per active player, created when needed.
Store playlist, current index, elapsed seconds, duration, volume and playing state.
Bind elapsed time to the media clock so buffering and seeking stay accurate.

`frontend/src/model/player.js:120`

```js
function ensureAudio() {
  if (audio) return audio
  audio = new Audio()
  // Buffer aggressively: a stream starts while it is still arriving, and
  // the next one is already resolved one track ahead (see prefetchNext).
  audio.preload = 'auto'
  audio.volume = volume.value
  audio.muted = isMuted.value
  audio.playbackRate = effectiveRate()
  audio.addEventListener('timeupdate', () => {
    if (unlocking) return
    currentTime.value = audio.currentTime
  })
```

GET /tracks returns rows with library paths. Encode each path segment exactly once.
GET /media/{file_path} has no body and returns audio bytes or a missing-file error.
Use it for external roots as well as ordinary library entries.
Check seek with a Range request and inspect Content-Range.

`downtify/web/routes/files.py:145`

```python
@router.get('/media/{file_path:path}')
def serve_media(file_path: str) -> FileResponse:
    """Serve a library file by its library path.

    Covers what the ``/downloads`` static mount can't: slskd downloads
    left in place under the slskd folder (``slskd/...``) and extra
    library folders (``ext/<id>/...``).
    """
    full = read_library_file(file_path)
    if full is None:
        raise HTTPException(status_code=404, detail='File not found')
    return FileResponse(
        full,
        media_type=mimetypes.guess_type(str(full))[0]
        or 'application/octet-stream',
    )
```

## Add queue operations

Use playList to begin a selection and resumeQueue to restore index and position.
Keep track identity stable across reorder, removal and refreshed metadata.
Do not restart the active song when appending another item.

`frontend/src/model/player.js:333`

```js
function enqueue(files) {
  insertTracks(files, playlist.value.length)
}

/** Add right after the current track. */
function playNext(files) {
  insertTracks(files, currentIndex.value + 1)
}
```

Build shuffle order separately from visible order. Test next and previous at the ends.
When a browser rejects play, leave a visible control for an explicit user gesture.
Do not advance on an autoplay rejection as though the track had ended.

`frontend/src/model/player.js:723`

```js
function onEnded() {
  if (following) return
  if (sleepAt.value === 'track') {
    setSleepTimer(null)
    pause()
    return
  }
  if (repeatMode.value === 'one') {
    seek(0)
    if (audio) startPlayback(audio)
    return
  }
  next()
}
```

A follower must not advance independently of its leader.
The end-of-track sleep timer takes priority over repeat-one.
Drive the sticky MiniPlayer.vue and expanded NowPlaying.vue from the same refs.
Both live under frontend/src/components/shell outside the changing route.
Place BrandSleeve inside NowPlaying and pass playing, time and duration.
See [Vitrola](vitrola.md) for the geometry and accessibility checks.

## Keep three media paths distinct

GET /api/stream?video_id=… returns a short-lived URL in a JSON url field.
Avoid storing that network-bound URL in a saved queue.
For a remote web track resolve the file when needed in playUnresolved.
Discard a stale completion if the listener has already selected another track.

`downtify/web/routes/stream.py:77`

```python
@router.get('/api/stream/file')
async def stream_file_endpoint(
    request: Request,
    video_id: str = Query(..., min_length=1, max_length=64),
    duration: float = Query(0, ge=0),
) -> FileResponse:
    """A track's full audio, downloaded once and served from this server.

    ``GET /api/stream/file?video_id=`` is what the web player behind a
    song that isn't downloaded yet plays: the first request downloads
    the audio into ``/data/stream_cache`` (concurrent requests for the
    same video share one download), later ones are served from disk.
    Served with seeking support, pruned least-recently-used past
    ``DOWNTIFY_STREAM_CACHE_MB`` (see ``downtify.player.stream``). ``duration``
    (seconds, when the caller knows it) refuses long tracks before any
    download; the served file is probed either way. ``400`` for a
    malformed id or a track past the duration limit (Settings →
    Downloads), ``503`` when YouTube can't provide the audio.
```

POST /api/stream/prefetch with {"video_id":"<valid ID>"} returns {"queued":true}.
This acknowledges scheduling. The next request can still fail.
Use prefetchNext after the active buffer has priority.
Share concurrent fetches in downtify/player/stream.py via StreamCache.
`downtify/player/stream.py:314`

```python
    async def get(
        self,
        video_id: str,
        *,
        cookies_file: str = '',
        max_seconds: Optional[int] = None,
    ) -> Path:
        """The cached audio file for *video_id*, downloading it first.

        Concurrent callers share one download. A queued download is
        cancelled once nobody waits for it; a running download finishes
        into the cache, keeping its concurrency slot and remaining
        available to new callers. Raises :class:`ValueError` when there
        is nothing to serve.
        """

        vid = clean_video_id(video_id)
        cached = self.streamable_path(vid, max_seconds)
        if cached is not None:
            return cached
```

Test two consumers and cancel one while the other is waiting.
Separate cache eviction from permanent library deletion.

For mobile use GET or HEAD /api/v1/tracks/{track_id}/stream?format=mp3&bitrate=128.
The response is media or headers. The ordinary web file route has no such parameters.

`downtify/web/routes/mobile.py:741`

```python
@router.api_route('/tracks/{track_id}/stream', methods=['GET', 'HEAD'])
async def stream(
    track_id: str,
    request: Request,
    fmt: str = Query('original', alias='format'),
    bitrate: int = Query(0),
    download: bool = Query(False),
) -> Response:
    """The track's audio, with HTTP Range support.

    ``format=original`` (default) is the file as it is. ``opus``, ``aac``
    or ``mp3`` with a ``bitrate`` (kbps) is a transcoded copy - unless the
    original is already lossy and no bigger than that, in which case the
    original comes back (``X-Downtify-Transcoded: no``). ``download=true``
    adds a ``Content-Disposition`` for saving the file.
    """
```

`downtify/player/transcode.py:109`

```python
def serve_original(codec: str, bitrate_bps: int, bitrate_kbps: int) -> bool:
    """Whether a file already fits a request for *bitrate_kbps*: it's
    lossy and no bigger than asked for (a small margin allows for VBR).
    Lossless and unknown files are always transcoded."""

    if codec not in _LOSSY or bitrate_bps <= 0:
        return False
    return bitrate_bps <= bitrate_kbps * 1000 * 1.1
```

Use Transcoder.get to create a bounded cached derivative under transcode_cache.
`downtify/player/transcode.py:148`

```python
def cache_key(source: Path, fmt: str, bitrate_kbps: int) -> str:
    st = source.stat()
    raw = f'{source.resolve()}\n{st.st_size}\n{st.st_mtime_ns}\n{fmt}\n'
    raw += str(bitrate_kbps)
    return hashlib.sha256(raw.encode()).hexdigest()
```

Preserve the original and include source changes, format and bitrate in cache identity.
Check the 10 percent VBR margin with a lossy fixture at either side of the boundary.

## Render lyrics and karaoke

GET /lyrics?file=<encoded-path> returns synced LRC text and plain text.
Treat either as optional and clear the previous track's lines immediately.

`frontend/src/model/lyrics.js:8`

```js
export function loadLyrics(file) {
  if (!file) return Promise.resolve({ lines: [], plain: '' })
  if (!cache.has(file)) {
    cache.set(
      file,
      API.getLyrics(file)
        .then((res) => ({
          lines: parseLrc(res.data?.synced),
          plain: String(res.data?.plain || ''),
        }))
        .catch(() => {
          cache.delete(file)
          return { lines: [], plain: '' }
        })
    )
  }
  return cache.get(file)
}
```

Use the last timestamp at or before playback time for the active line.
Recompute after backward seeks and keep plain lyrics readable without timestamps.
Use model/karaokeStage.js and model/karaokeStageMirror.js for the second view.
Render components/player/KaraokeStage.vue and keep controls in the main window.
Closing the mirror should leave the original transport playing.

## Wire sound and external controls

Connect the element once after a gesture and reuse the graph on track changes.
Start at zero gain per band and compare against bypass before saving presets.
Expose the controls in components/player/EqualizerPanel.vue.

`frontend/src/model/equalizer.js:108`

```js
    const source = context.createMediaElementSource(element)
    filters = BANDS.map((band) => {
      const filter = context.createBiquadFilter()
      filter.type = band.type
      filter.frequency.value = band.frequency
      filter.Q.value = BAND_Q
      filter.gain.value = 0
      return filter
    })
    output = context.createGain()
    let node = source
    for (const filter of filters) {
      node.connect(filter)
      node = filter
    }
```

Keep typing targets and modal focus out of global shortcut handling.

`frontend/src/components/shell/shortcuts.js:90`

```js
      case ' ':
        if (event.target?.tagName === 'BUTTON') return
        event.preventDefault()
        player.toggle()
        break
      case 'ArrowRight':
        event.preventDefault()
        if (event.shiftKey) player.next()
        else player.seekBy(5)
        break
      case 'ArrowLeft':
        event.preventDefault()
        if (event.shiftKey) player.prev()
        else player.seekBy(-5)
        break
```

Feature-detect navigator.mediaSession and tolerate unsupported actions.
Update metadata on track changes and playbackState on play or pause.
System seek buttons use a different interval from the keyboard.

`frontend/src/model/player.js:953`

```js
    session.metadata = new MediaMetadata({
      title: track.title,
      artist: track.artist,
      album: track.album || '',
      artwork,
    })
  }
  const handlers = {
    play: userPlay,
    pause: userPause,
    previoustrack: userPrev,
    nexttrack: userNext,
    seekbackward: () => userSeekBy(-10),
    seekforward: () => userSeekBy(10),
    seekto: (details) => userSeek(details.seekTime || 0),
    stop: userPause,
  }
```

## Reproduce and check from the repository root

```sh
npm --prefix frontend run build
uv run pytest -q tests/test_stream.py tests/test_stream_cancellation.py tests/test_lyrics_synced.py
npm --prefix frontend test -- src/__tests__/player.test.js src/__tests__/playerStream.test.js src/__tests__/playerResume.test.js src/__tests__/playerBlocked.test.js src/__tests__/equalizer.test.js src/__tests__/shortcuts.test.js src/__tests__/lyricsScroll.test.js
```

- `tests/test_stream.py` — `test_clean_video_id_accepts_an_11_char_id`
- `tests/test_stream_cancellation.py` — `test_cancelled_downloads_keep_their_slots_until_the_threads_finish`
- `tests/test_lyrics_synced.py` — `test_synced_only_asks_on_past_plain_lyrics`
- `frontend/src/__tests__/player.test.js`
- `frontend/src/__tests__/playerStream.test.js`
- `frontend/src/__tests__/playerResume.test.js`
- `frontend/src/__tests__/playerBlocked.test.js`
- `frontend/src/__tests__/equalizer.test.js`
- `frontend/src/__tests__/shortcuts.test.js`
- `frontend/src/__tests__/lyricsScroll.test.js`
