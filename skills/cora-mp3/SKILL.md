---
name: cora-mp3
description: Guides the creation or adaptation of a FastAPI and Vue music server for requests such as “build a self-hosted music player”, “YouTube to MP3 with yt-dlp”, “music app with per-user libraries”, “montar um player de música próprio”, “baixar do YouTube em MP3” or “app de música self-hosted”.
---

# Build Corá MP3

Build a working path from search to a tagged local file, then let each listener discover, organize and play music. The reference implementation modifies Downtify 3.16.0. Paths below start at the project root. Read only the reference for the current step.

## Application map

| Boundary | Responsibility |
| --- | --- |
| main.py → downtify/cli.py → downtify/web/app.py | Boot, stores, workers and mounts |
| downtify/web/routes → services → domain → core | Parse requests, coordinate work, apply rules and persist state |
| metadata and sources → downloads → tagging → library | Resolve identity, acquire permitted audio and publish verified files |
| auth, services/access.py and playlists | Resolve the listener and scope listings |
| taste and integrations | Schedule per-account jobs and optional delivery |
| frontend/src/router, model and components | Load views and share playback state |
| deploy | Keep data durable and expose HTTPS through Caddy |

Read [License and use](references/license.md) before copying source or enabling providers.
Paths and test commands refer to the reference checkout. Code blocks with file and line
labels are excerpts. Adapt them with their surrounding imports and dependencies.
For a new project run the equivalent checks against your own fixtures.
Install dependencies before running tests. Keep credentials out of test environments.

## Choose a starting point

- **Existing Downtify installation** — Back up the database, settings and audio together. Compare the target version with `cora/MODIFICACOES.md` and `CLAUDE.md`. Keep working provider adapters, queue, player and account services. Port the additions in small groups, including registrations, migrations and tests. Prefer executable defaults over architecture notes when they disagree.
- **Empty project** — Use the paths as a proposed layout. Start with a FastAPI service, a persistent SQLite database, a Vue 3 client and one licensed local fixture. Implement the contracts below in order. A local file that plays, seeks and survives restart gives you a baseline before any external provider is involved.

## Build in stages

1. Open [Architecture](references/architecture.md) to connect startup, storage, routes, queue progress and playback. Verify the built SPA on a direct route reload.
2. Open [Accounts and libraries](references/accounts.md) before writing any jobs. Carry the signed-in account through background work. Enable per-user listings explicitly.
3. Open [Search and metadata](references/search.md) for text, track, album and playlist inputs. Inspect resolved rows before selecting audio.
4. Open [Audio and tags](references/audio.md) for authorized acquisition, conversion and metadata. Read the result back through the library and play it.
5. Build the [Vue shell](references/frontend.md) and [player](references/player.md). Verify seek, queue edits and playback across route changes. Test local media before remote streams.
6. Open [Taste and discovery](references/taste.md) to add the migration, API, Vue screens and weekly jobs. Exercise manual runs against a fake queue first.
7. Open [Vitrola](references/vitrola.md) for the turntable, record artwork and reduced motion. Keep playback state in the player.
8. Open [Brazilian Portuguese](references/portuguese.md) for locale loading, missing keys and server messages.
9. Open [Invitations and notifications](references/notifications.md) to connect welcome pages and an optional delivery worker. Preview with fake recipients.
10. Open [Deployment](references/deployment.md) for private storage, Docker, Caddy and release checks.

Use [Recipes](references/recipes.md) for a different visual direction, locale, quiz question, Telegram receiver or Raspberry Pi.

## Find the relevant reference

| Symptom | Start here |
| --- | --- |
| Deep link returns the wrong page | [Route order](references/architecture.md) |
| Empty page while loading or missing chunks | [Frontend](references/frontend.md) |
| Playback resets on navigation or lyrics drift | [Player](references/player.md) |
| Needle moves while paused | [Vitrola](references/vitrola.md) |
| English remains after switching language | [Portuguese](references/portuguese.md) |
| Unexpected tracks in a personal view | [Accounts](references/accounts.md) |
| Playlist stops near 100 songs | [Search](references/search.md) |
| Track lacks tags or synchronized lyrics | [Audio](references/audio.md) |
| Weekly run queues nothing | [Taste](references/taste.md) |
| Welcome link fails or digest repeats | [Notifications](references/notifications.md) |
| Sign-in challenge, missing ffmpeg or cover, frozen progress | [Troubleshooting](references/troubleshooting.md) |
| Unwritable volume or unreachable upstream | [Deployment](references/deployment.md) |
| Source link points to an older build | [License](references/license.md) |

## Final checklist

- [ ] Start from empty storage and upgrade a populated snapshot.
- [ ] Sign in with two ordinary accounts and verify ownership, sharing and revocation.
- [ ] Compare paginated search results with a known fixture and read tags back from disk.
- [ ] Seek, reorder, pause and resume across navigation. Test reduced motion and language switching.
- [ ] Check quiz persistence, rolling limits and duplicate webhook delivery.
- [ ] Verify HTTPS, WebSocket updates, restart persistence and a backup restore.
- [ ] Open the matching source offer as an ordinary user and confirm media permissions.


Use fixture responses, a temporary library, a controlled clock and a fake HTTP transport. Keep live downloads, public deployment and message delivery separate from offline verification.

Have Ana open an invitation, sign in, answer the quiz and queue a suggestion. Confirm a single owned job, a playable tagged file, a visible cover and a notification preview. Repeat the run within the quota window. Check Bruno's listings before and after sharing a playlist. Restart and verify that answers, ownership and delivery state persist.

Report the starting version, settings changed, checks actually run and remaining live-service dependencies. Never include real tokens, invitations, contact details or cookies in examples or diagnostics.
