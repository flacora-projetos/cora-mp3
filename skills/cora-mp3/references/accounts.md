# Accounts and library scope

1. Reuse `downtify/auth/users.py:UserStore`, password validation, `hash_password` and `verify_password`. In a new implementation store password hashes, issue revocable sessions and derive the user ID and role on the server. Reject anonymous personal requests. Reserve account administration for admins.
2. Carry the ID into queue registration and batch execution. Record the stored path and content identity with `downtify/library/track_owners.py:TrackOwners`. Keep ownership even when a second account acquires the same recording. Use `downtify/services/ownership.py:rekey_file_owners` after rewrites and `drop_file_owners` on removal.
3. Enable `per_user_library` as a **boolean true** through settings. The default in `downtify/services/settings.py` is false. The switch in `downtify/services/access.py` checks identity with True. A string value will fail that check.
4. Route listings through `entries_for_request` or `allowed_entry_keys`. Preserve the distinction between None (unrestricted) and an empty set (no visible keys). Combine `downtify/library/visibility.py` hide rules with `own_entry_test`. Ordinary users can see owned files and files in accessible playlists, including shared and followed playlists. Respect account-specific folders. Admins bypass this narrowing.
5. Apply the same filters to derived artist lists, counts, search and archives. Check delete permissions independently. Listing filters alone leave path-based streaming accessible. For confidential libraries add authorization at each media, cover and file endpoint and test direct requests using another account's path.

## Regression cases

Use `tests/test_per_user_library.py` as a starting point. Give Ana one file and Bruno none. Verify shared mode, enable personal mode, share and revoke a playlist, then hide a track. Compare ordinary and admin views after each step. Repeat after retagging a file to catch stale ownership keys.

## Create identities before assigning files

Begin with two ordinary users and a separate administrator in an empty database.
Create users through the application so password hashing and role checks run.
A username can change. Foreign references must use the numeric ID.
Keep case-insensitive uniqueness or two spellings could identify different accounts.

`downtify/auth/users.py:228`

```python
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'user',
                    default_password INTEGER NOT NULL DEFAULT 0,
                    prefs_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    last_login_at TEXT,
                    last_login_ip TEXT NOT NULL DEFAULT ''
                )
```

Build a session after verification. Keep the token out of response logs.
POST /api/auth/login accepts a JSON object with username and password.
A successful response supplies signed_in and user alongside the session cookie.
Keep rate limiting ahead of password verification.

`downtify/web/routes/auth.py:443`

```python
@router.post('/api/auth/login')
async def login(request: Request, response: Response) -> dict[str, Any]:
    """Sign a browser in: ``{username, password}`` -> ``{signed_in,
    user}``. Rate-limited per address."""

    store = _store()
    if store.auth_disabled:
        raise HTTPException(
            status_code=409,
            detail='Sign-in is turned off (DOWNTIFY_DISABLE_AUTH)',
        )
```

Use the existing cookie helper for expiry and transport flags.
Test HTTPS detection through the actual proxy before allowing remote users.

`downtify/web/routes/auth.py:114`

```python
def _set_session(response: Response, request: Request, token: str) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=int(SESSION_TTL.total_seconds()),
        httponly=True,
        samesite='lax',
        secure=_is_https(request),
        path='/',
    )
```

On logout revoke the session and clear cached user-specific views.
Switch accounts in one browser to catch stale client state.
A missing principal must never become the owner of a personal job.

## Model multiple owners

`downtify/library/track_owners.py:109`

```python
                CREATE TABLE IF NOT EXISTS track_owners (
                    content_key TEXT NOT NULL,
                    user_id INTEGER NOT NULL,
                    added_at TEXT NOT NULL,
                    stored_path TEXT NOT NULL DEFAULT '',
                    PRIMARY KEY (content_key, user_id)
                )
```

The composite key permits Ana and Bruno to own one recording.
A repeated acquisition by Ana must leave a single association for her.
Keep stored_path for path operations and added_at for notification ordering.
Avoid replacing every association when one listener redownloads a file.
Use the same owner ID for registration, processing and final attribution.
Simulate a rewrite and assert both associations follow the new key.
On removal invalidate the owner and visibility records together.

## Derive the visible set

`downtify/services/access.py:98`

```python
def per_user_library() -> bool:
    """Whether each user has a library of their own (Settings)."""

    return state.settings.get('per_user_library') is True
```

`downtify/services/access.py:122`

```python
    if not per_user_library() or deps.request_is_admin(request):
        return None
    user_id = deps.request_user_id(request)
    owned: set[str] = set()
    if user_id and state.track_owners is not None:
        try:
            owned = set(state.track_owners.owned_keys(user_id))
        except Exception:
            logger.opt(exception=True).debug('Could not read track owners')
    files = {
        str(file or '').replace('\\', '/')
        for playlist in playlists_for_request(request)
        for file in playlist.get('files') or []
    }
    folder_owners = {
        folder.casefold(): owner
        for owner, folder in user_folder_service.folders().items()
    }
```

Start with the request's accessible playlists. Normalize slashes before matching.
Apply folder ownership before falling back to a content key where applicable.
Combine the result with administrator hide rules before computing facets.
Match artist rules with album_artist_of and album rules with artist plus album.
Casefold names so capitalization cannot create a second visible group.
Track rules need path and content identity across metadata rewrites.
After changing visibility call library.sync.touch for affected rows.
Without feed updates a mobile client retains previously visible tracks.

## Exercise read paths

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

GET /tracks?q=Fixture takes no body and returns matching track rows.
GET /list takes no body and returns filtered paths.
Repeat the same checks for a playlist and for the album and artist projections.
Ensure an empty authorized set yields zero results even with a matching query.
Do not use a truthiness fallback such as allowed or all_keys.

| Operation | Expected ordinary view |
| --- | --- |
| Personal mode off, no rules | Shared catalog |
| Personal mode on, Bruno owns nothing and has no shares | Empty |
| Ana shares a playlist with Bruno | Included tracks appear |
| Ana revokes the share | Only independent grants remain |
| Admin hides an otherwise visible item | Item disappears for ordinary users |

Test deletion separately with a non-owner who can play a shared song.
For private deployments also test direct paths after revocation.
Record which protections are additional requirements for your fork.

## Reproduce and check from the repository root

```sh
rg -n "allowed_entry_keys|entries_for_request" downtify/services downtify/web
uv run pytest -q tests/test_users.py tests/test_per_user_library.py tests/test_library_visibility.py tests/test_mobile_visibility.py
```

- `tests/test_users.py` — `test_a_new_install_gets_the_default_admin_and_no_notice`
- `tests/test_per_user_library.py` — `test_a_user_sees_only_the_songs_they_downloaded`
- `tests/test_library_visibility.py` — `test_nothing_hidden_matches_nothing`
- `tests/test_mobile_visibility.py` — `test_track_path_rejects_hidden_track_for_owner_and_editor`
