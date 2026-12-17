# Audio acquisition and tagging

1. Send a resolved, authorized selection through `downtify/services/downloads.py` to `downtify/downloads/downloader.py:Downloader`. Keep matching in `downtify/sources/providers.py`. Check storage and destination names before writing. Use separate working paths for concurrent jobs.
2. Inspect `Downloader._ydl_options` for yt-dlp options and progress hooks. For MP3 use FFmpeg audio extraction with the selected quality. Make both ffmpeg and ffprobe available. Inspect duration and decoding with `audio_damage` when diagnosing truncation. A missing executable is an environment failure.
3. Apply `embed_metadata` in downloader.py to the converted file. Use mutagen for title, artist, album, track and cover. For MP3 inspect ID3 APIC and USLT, for FLAC inspect Picture and Vorbis comments, for M4A inspect covr and ©lyr. Read art back with `downtify/tagging/cover_art.py:extract_cover_art`.
4. Honor the configured lyrics order. `downtify/tagging/lyrics.py` implements lrclib, netease and kugou. Follow `write_to_file` for embedding and LRC handling. Preserve timed lines and use `downtify/tagging/lyrics_cache.py` for misses. Keep an otherwise good recording usable when lyrics are absent.
5. Only publish a verified file to the library. Associate the owner, update the queue and confirm the player can seek. Test conversion failure with a fake extractor and verify that an incomplete file never appears as successful.

## YouTube diagnostics

For “Sign in to confirm”, stop repeated retries. Check whether the source is permitted and available to the listener. Inspect the installed yt-dlp runtime and cookie status without logging credentials.

Read `downtify/sources/ytdlp/runtime.py:DEFAULT_PLAYER_CLIENTS` before changing `DOWNTIFY_YT_PLAYER_CLIENTS`. The list starts with tv_samsung and visionos. It also includes mweb and tv. The older tv/mweb pair alone misses current defaults. Some clients cannot use cookies, mweb may require a PO token and tv may offer DRM-protected formats.

Where permitted, use a dedicated secondary account's private cookie export via `DOWNTIFY_COOKIES_FILE`. Keep it outside source control and restrict file access. Follow `downtify/sources/ytdlp/cookies.py:private_cookiefile` for concurrent jobs. Revoke exposed sessions. If access remains restricted, leave the job failed with a clear reason and offer local import.

## Reproduce conversion without a provider

Create a synthetic tone in a new scratch directory. Leave off overwrite flags.
Use the same ffmpeg and ffprobe executables that the worker will see.

```sh
ffmpeg -f lavfi -i sine=frequency=440:duration=3 fixture.wav
ffmpeg -i fixture.wav -vn -c:a libmp3lame -b:a 192k fixture.mp3
ffprobe -v error -show_entries format=duration fixture.mp3
ffmpeg -v error -i fixture.mp3 -f null -
```

Expect about three seconds, allowing for encoder padding.
A successful probe alone can miss damage late in a file.
Decode the full stream before treating the fixture as a known good input.

## Wire one authorized request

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

POST /api/download/url?url=<encoded-selection> accepts optional JSON hints.
Send {"skip_if_in_library":true} when a matching owned file should be reused.
Handle both the filename result and this short circuit.

`downtify/web/routes/downloads.py:443`

```python
    song = await asyncio.to_thread(
        download_service.song_from_download_request, url, client_hints
    )
    if skip_owned:
        _wanted, owned = await asyncio.to_thread(_split_owned, request, [song])
        if owned:
            return {
                'status': download_service.ALREADY_IN_LIBRARY,
                'filename': owned[0]['filename'],
                'match': owned[0]['match'],
            }
        await quota.ensure_storage_quota(request)
```

Reject a missing downloader before work. Keep disk checks ahead of expensive calls.
Resolve the requested recording and allocate an isolated output template.
Limit a single-track job to one source item so a link cannot expand unexpectedly.

`downtify/downloads/downloader.py:2529`

```python
    def _ydl_options(
        self, out_template: str, hook: Callable[[dict[str, Any]], None]
    ) -> tuple[dict[str, Any], bool]:
        """``(yt-dlp options, whether cookies are used)`` for one audio
        download to *out_template*."""

        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': out_template,
            'quiet': True,
            'noprogress': True,
            'logger': _YtdlpLogger(),
```

Route progress into the registered job and track extraction separately from conversion.
Prefer verified TLS in a new implementation. Review inherited extractor options.
Use the selected audio format to choose the postprocessor and final extension.
Do not tag a temporary video or rename its suffix to simulate conversion.

Check the copy decision when the source codec already matches the requested output.
Re-encoding cannot recover detail lost by the original encoder.

`downtify/downloads/downloader.py:318`

```python
class _ExtractAudioPP(FFmpegExtractAudioPP):
    """yt-dlp's audio extraction, honoring the chosen bitrate.

    yt-dlp stream-copies instead of encoding whenever the downloaded
    stream already has the target codec (an AAC source for M4A, Opus for
    OPUS), silently ignoring ``preferredquality``. YouTube's AAC stream is
    ~128 kbps, so M4A came out at 128 kbps whatever bitrate was chosen.

    The copy is kept only when the source is already at the chosen bitrate
    (within :data:`_BITRATE_COPY_TOLERANCE`) or its bitrate is unknown.
    Otherwise the source codec is reported under a non-matching name, which
    sends yt-dlp's ``run()`` down its regular encode path — same encoder
    choice, bitrate arguments and temp-file handling as any other format.
    """
```

## Write metadata after conversion

`downtify/downloads/downloader.py:3211`

```python
def embed_metadata(
    path: Path,
    song: dict[str, Any],
    *,
    download_cover: bool = True,
    cover_bytes: Optional[bytes] = None,
) -> None:
    if not path.exists():
        return

    title = song.get('name', '')
```

Write a minimal title, artist and album before adding optional fields.
Round-trip numbers, year and art through the same reader used by the library.
For Opus inspect Vorbis comments and the encoded picture block.
Handle a missing or invalid picture without losing the audio.
Test a known explicit source and then retag it with an unknown advisory.
Preserve ITUNESADVISORY or MP4 rtng on the second pass.
Trust a video-specific advisory only for the selected video.

`downtify/tagging/cover_art.py:155`

```python
def extract_cover_art(path: Path) -> tuple[bytes | None, str | None]:
    """Embedded tags first, then ``cover.jpg`` / ``folder.jpg`` in the same folder."""

    data, mime = extract_embedded_cover(path)
    if data:
        return data, mime
    return extract_folder_cover(path)
```

`downtify/tagging/lyrics.py:884`

```python
def write_to_file(
    path: Path,
    lyrics: Lyrics,
    *,
    sidecar: Optional[Path] = None,
    embed_synced: bool = False,
) -> None:
    """Embed plain lyrics and write a ``.lrc`` sidecar when they are synced.

    With *embed_synced* (the ``lyrics_synced_only`` setting), the tag gets
    the time-synced LRC text instead, so players that only read the
    file's own tags show synced lyrics too.
```

A failed lyrics provider should fall through to the next implemented one.
Saved genius, musixmatch and azlyrics choices do not establish working fetchers.
Test a cached miss separately from an empty or unsynchronized result.
Keep the sidecar beside the final file and check the basename after renaming.

## Publish safely

Use a staging path outside catalog scans and commit only after validation.
On failure remove only job-owned temporary output and preserve prior media.
For library upgrades preserve the original mtime and use the staging marker.
Keep replacement audio behind the manual flow in downtify/upgrade/audio_replace.py.

## Reproduce and check from the repository root

```sh
ffmpeg -version
ffprobe -version
uv run pytest -q tests/test_downloader_providers.py tests/test_cover_art.py tests/test_lyrics_lrc.py tests/test_yt_player_clients.py
```

- `tests/test_downloader_providers.py` — `test_slskd_leave_in_place_tags_the_file_where_it_is`
- `tests/test_cover_art.py` — `test_extract_folder_cover_reads_cover_jpg`
- `tests/test_lyrics_lrc.py` — `test_sanitize_rejects_dir_inside_downloads`
- `tests/test_yt_player_clients.py` — `test_every_default_client_is_known_to_ytdlp`
