# Five changes to try in a development copy

Each recipe starts from a working checkout. Save the current configuration first.
Use synthetic input and a fake transport for integration tests.
The proposed quiz field and Telegram receiver are extensions.

## 1. Replace the turntable with another direction

Preview ?marca=visor in one tab. Compare it to the default in a clean session.
The preview persists in session storage and can hide the deployed default.

`frontend/src/brand/index.js:18`

```js
function previewed() {
  try {
    const asked = new URLSearchParams(window.location.search).get('marca')
    if (asked) sessionStorage.setItem(PREVIEW_KEY, asked)
    return sessionStorage.getItem(PREVIEW_KEY)
  } catch {
    return null
  }
}
```

Use an existing direction first to validate the asset pipeline.
The branding tool rewrites entry points and icons. Run it in your development copy.

```sh
cd frontend
npm install --no-save @resvg/resvg-js
node tools/marca.mjs visor
npm run build
cd ..
```

`frontend/tools/marca.mjs:16`

```text
const id = process.argv[2]
if (!Object.hasOwn(DIRECTIONS, id ?? '')) {
  console.error(`Use: ${Object.keys(DIRECTIONS).join(' | ')}`)
  process.exit(1)
}
```

For a new visual add an entry in frontend/src/brand/directions.js.
Define its colors, mark and canvas typography alongside the existing entries.
Add a scoped selector to styles/brands.css and a sleeve branch to BrandSleeve.vue.
Reuse the slot and elapsed time props to avoid a second playback clock.
Test the installed icon and both HTML entry points with reduced motion.
To return to the reference theme rerun the generator with vitrola and rebuild.

## 2. Register a language

Choose a supported locale code absent from AVAILABLE_LOCALES.
Use the filename and registry code with identical spelling.
Start from frontend/src/i18n/locales/en.js and translate values only.

`frontend/src/i18n/index.js:13`

```js
export const AVAILABLE_LOCALES = [
  { code: 'en', name: 'English' },
  { code: 'es', name: 'Español' },
  { code: 'pt-BR', name: 'Português (BR)' },
  { code: 'el', name: 'Ελληνικά' },
```

`frontend/src/i18n/index.js:40`

```js
const loaders = import.meta.glob(['./locales/*.js', '!./locales/en.js'])
// What the mod adds to a language: `gaps` (keys its file still has in
// English) and `phrases` (English text without a key), by code.
const extraLoaders = import.meta.glob('./locales/mod/*.js')
const extras = shallowReactive({})
// The messages of every language loaded so far, by code.
const catalogs = shallowReactive({ [FALLBACK_LOCALE]: en })

const known = (code) => AVAILABLE_LOCALES.some((l) => l.code === code)

/** Fetch a language's messages (once); resolves to them, or null. */
export async function loadLocale(code) {
  if (catalogs[code]) return catalogs[code]
  const load = loaders[`./locales/${code}.js`]
  if (!load) return null
  const [messages, extra] = await Promise.all([
    load().then((module) => module.default),
    extraLoaders[`./locales/mod/${code}.js`]?.(),
  ])
  if (extra) extras[code] = extra
  catalogs[code] = messages
  return messages
}
```

Add a native display label, keep plural objects and preserve named placeholders.
Add locales/mod/<code>.js only when you need gaps or server phrases.
Export gaps and phrases, using empty objects for unused sections.
Check the quiz's own texts.js for copy outside the main catalog.
Test the picker and a reload in a clean browser.
Keep the existing startup locale unless changing the product default.
Remove the registry entry before removing the catalog during rollback.

## 3. Ask whether to prefer short recordings

Add a boolean prefer_short to the existing preferences step.
Define short as a known duration under three minutes for this example.
Default it to false so older answers preserve existing ranking.
Use avoid_explicit as the example for moving a boolean across the UI boundary.

`frontend/src/mod/quiz/quiz.js:54`

```js
export function formFrom(status) {
  const answers = status?.answers || {}
  const first = !status?.answered_at
  return {
    genres: [...(answers.genres || [])],
    artists: [...(answers.artists || [])],
    eras: [...(answers.eras || [])],
    moods: [...(answers.moods || [])],
    avoid_genres: [...(answers.avoid_genres || [])],
    avoid_artists: [...(answers.avoid_artists || [])],
    avoid_explicit: Boolean(answers.avoid_explicit),
    auto_enabled: first ? true : Boolean(status?.auto_enabled),
    weekly_limit: clampLimit(status?.weekly_limit ?? DEFAULT_LIMIT),
  }
}
```

`frontend/src/mod/quiz/quiz.js:88`

```js
export function payloadFrom(form) {
  return {
    genres: form.genres,
    artists: form.artists,
    eras: form.eras,
    moods: form.moods,
    avoid_genres: form.avoid_genres,
    avoid_artists: form.avoid_artists,
    avoid_explicit: form.avoid_explicit,
    auto_enabled: form.auto_enabled,
    weekly_limit: clampLimit(form.weekly_limit),
  }
}
```

Add the checkbox label in frontend/src/mod/quiz/texts.js.
Bind it in TasteQuizView.vue and extend formFrom and payloadFrom together.
In downtify/taste/catalog.py extend clean_answers with a strict boolean check.

`downtify/taste/catalog.py:321`

```python
    return {
        'genres': genres,
        'artists': artists,
        'eras': _ids(data.get('eras'), ERA_IDS),
        'moods': _ids(data.get('moods'), MOOD_IDS),
        'avoid_genres': avoid_genres,
        'avoid_artists': avoid_artists,
        'avoid_explicit': data.get('avoid_explicit') is True,
    }
```

Store the value in answers_json. A new relational column is unnecessary.
PUT the full answer object to /api/me/taste-quiz and verify the returned answers.
Reload with GET and confirm the checkbox persists.
In downtify/taste/picker.py rank short candidates within equivalent eligible groups.
Normalize units before comparison and keep unknown durations eligible.
Apply explicit and artist exclusions first so a preference never restores a rejected song.
Refresh suggestions and compare two otherwise equal candidates.
Test old JSON, false, true and a string pretending to be a boolean.
On rollback allow the old cleaner to ignore the extra JSON key.

## 4. Deliver the digest through a Telegram bot

Deploy an external receiver using the [notification contract](notifications.md).
Keep the existing sender unchanged. It still needs an enabled destination profile.
Map a verified account to a consenting chat in a private receiver database.
Never interpret a phone number as a Telegram chat identifier.
Keep the bot credential separate from CORA_WEBHOOK_TOKEN.

`downtify/integrations/whatsapp_webhook.py:360`

```python
    headers = {
        'Authorization': f'Bearer {config.token}',
        'Content-Type': 'application/json',
        'Idempotency-Key': payload['id'],
        'X-Cora-Event': payload['evento'],
        'X-Cora-Version': str(PAYLOAD_VERSION),
    }
```

Implement the following receiver logic behind bearer and schema validation.
The queue and bot adapter below are pseudocode.

```text
accept(event):
    chat = verified_binding(event)
    if missing(chat): return 403
    if !outbox.insert_once(event.id, chat, event.mensagem): check_existing_or_fail()
    return 202

deliver(job):
    if job.has_receipt: return
    receipt = bot.sendMessage(chat_id=job.chat, text=job.text)
    outbox.record_receipt(job.id, receipt)
```

Send plain text and leave markup parsing disabled.
Recheck consent before delivery and retain failures for review.
A crash after sending but before recording a receipt can duplicate delivery.
Use a fake bot to test a replay, revoked access and an ambiguous timeout.
Disable the webhook before removing the receiver.

## 5. Run on a Raspberry Pi

Use a 64-bit OS and check the host architecture and storage first.
Prefer durable storage for the database, media and write-heavy caches.

```sh
uname -m
df -h
docker compose version
```

Check ARM support for every build stage, including ffmpeg and Deno.
Do not assume that a running base image proves all copied binaries work.

`Dockerfile:1`

```text
FROM mwader/static-ffmpeg:latest AS ffmpeg-bin
FROM denoland/deno:alpine AS deno-bin

FROM python:3.15-alpine AS builder
```

Review the example limits against available memory and other workloads.

`deploy/docker-compose.yml:14`

```yaml
    build:
      context: ..
      dockerfile: Dockerfile
    restart: unless-stopped
    mem_limit: 2g
    cpus: 1.5
    env_file: .env
```

Follow [Deployment](deployment.md) to create the environment and prepare mounts.
Build for the actual target and test the tools inside the image before startup.

```sh
docker compose -f deploy/docker-compose.yml build app
docker compose -f deploy/docker-compose.yml run --rm --entrypoint ffmpeg app -version
docker compose -f deploy/docker-compose.yml run --rm --entrypoint deno app --version
```

If a stage lacks native support, substitute a verified native build of that dependency.
Test one local stream, then one transcode while watching memory and temperature.
Reduce simultaneous work if playback stalls. Keep a restorable snapshot off-device.

## Reproduce and check from the repository root

```sh
npm --prefix frontend run build
uv run pytest -q tests/test_taste_quiz.py tests/test_cora_whatsapp_webhook.py
npm --prefix frontend test -- src/__tests__/brand.test.js src/__tests__/i18n.test.js src/__tests__/tasteQuiz.test.js
```

- `tests/test_taste_quiz.py` — `test_every_genre_has_two_or_three_examples_with_national_ones`
- `tests/test_cora_whatsapp_webhook.py` — `test_config_comes_from_the_environment_and_is_off_without_both`
- `frontend/src/__tests__/brand.test.js`
- `frontend/src/__tests__/i18n.test.js`
- `frontend/src/__tests__/tasteQuiz.test.js`
