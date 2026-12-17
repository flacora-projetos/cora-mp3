# Brazilian Portuguese without losing upstream updates

Work under `frontend/src/i18n/`.

1. In index.js keep pt-BR registered and use START_LOCALE (default pt-BR, configurable by VITE_START_LOCALE). Load language chunks asynchronously. Await localeReady on startup and setLocale in tests before reading rendered strings.
2. For new UI use a stable message key and matching placeholders in locales/en.js and locales/pt-BR.js. For an upstream key still identical to English, add its dotted key to `locales/mod/pt-BR.js` under gaps. Once the base translation changes it takes precedence.
3. Put keyless server messages in phrases in that same mod file. Copy the full English pattern, preserving punctuation and placeholder names. For example, a hypothetical `Failed: {reason}` could map to `Falha: {reason}`. Pass it through the existing translatePhrase machinery in `phrases.js`.
4. Patterns match the whole string. Only reason, reasons and state are candidates for nested translation. Leave artist names, filenames and titles intact. Keep quiz-specific wording in sync with `frontend/src/mod/quiz/texts.js`.

Use `frontend/src/__tests__/idiomaPadrao.test.js` and `frontend/src/__tests__/i18n.test.js`. Check fresh startup, a saved language choice, a newly translated upstream key, an unknown server message and a title that also happens to be an English word.

## Rebuild the locale loader

Bundle English at startup so a missing language chunk leaves a usable interface.
Register a code and native display label for each supported locale.
Keep the exact case and hyphen in pt-BR across registration, filenames and builds.

`frontend/src/i18n/index.js:13`

```js
export const AVAILABLE_LOCALES = [
  { code: 'en', name: 'English' },
  { code: 'es', name: 'Español' },
  { code: 'pt-BR', name: 'Português (BR)' },
  { code: 'el', name: 'Ελληνικά' },
```

`frontend/src/i18n/index.js:31`

```js
const FALLBACK_LOCALE = 'en'
// Corá MP3 Revival opens in Brazilian Portuguese whatever the browser
// speaks. The tests, written in English, set the variable (vite.config.mjs).
export const START_LOCALE = import.meta.env.VITE_START_LOCALE || 'pt-BR'
const STORAGE_KEY = 'downtify-locale'
// Says the saved language was picked by someone: the app used to start in
// English and save that to the account by itself.
const CHOSEN_KEY = 'cora-idioma-escolhido'

const loaders = import.meta.glob(['./locales/*.js', '!./locales/en.js'])
// What the mod adds to a language: `gaps` (keys its file still has in
// English) and `phrases` (English text without a key), by code.
const extraLoaders = import.meta.glob('./locales/mod/*.js')
const extras = shallowReactive({})
// The messages of every language loaded so far, by code.
const catalogs = shallowReactive({ [FALLBACK_LOCALE]: en })
```

For a fresh implementation load the selected catalog and optional overlay together.
Use a separate displayed locale so slow imports cannot mix two languages.
Resolve a saved choice before mounting the first view.
Exercise a previous install with a stored default and no explicit choice.

`frontend/src/i18n/index.js:73`

```js
export const localeChosen = ref(readStored(CHOSEN_KEY) === '1')

/**
 * Whether saved language `code` is to be followed. English only counts
 * when it was picked: else it's the old default, saved by itself.
 */
export function followsSaved(code, chosen) {
  return known(code) && (code !== 'en' || chosen === true)
}

const stored = readStored(STORAGE_KEY)
const initial = followsSaved(stored, localeChosen.value) ? stored : START_LOCALE
```

`frontend/src/main.js:6`

```js
import { localeReady } from './i18n'

import './index.css'
import './model/theme'

// Mounted once the saved language is in (a few kB, fetched on its own),
// so the first paint is already in it - English if it can't be fetched.
localeReady.finally(() => createApp(App).use(router).mount('#app'))
```

## Decide where a string belongs

| Input | Implementation |
| --- | --- |
| New button | Add the same nested key to both base catalogs |
| Existing untranslated string equal to English | Add a dotted gap |
| Key absent in the selected locale | Supply the missing base key |
| Backend text with variable details | Add a phrase pattern |
| User-entered title | Render as plain escaped data |

`frontend/src/i18n/locales/mod/pt-BR.js:7`

```js
export const gaps = {
  'downloadPolicy.block': 'Parar de baixar',
  'downloadPolicy.blocked': 'Downloads suspensos para esta música.',
  'downloadPolicy.confirm': 'Suspender os downloads desta música?',
  'downloadPolicy.confirmHelp':
    'Novas tentativas serão bloqueadas. Um download compartilhado que já começou pode terminar. Os arquivos existentes não são apagados.',
  'downloadPolicy.exclusions': 'Músicas suspensas',
  'downloadPolicy.empty': 'Nenhuma música suspensa.',
```

`frontend/src/i18n/index.js:148`

```js
export function t(key, params) {
  const code = shownLocale.value
  let msg = lookup(catalogs[code], key)
  let msgCode = code
  const gap = extras[code]?.gaps[key]
  if (gap && msg === lookup(en, key)) msg = gap
  if (msg === undefined && code !== FALLBACK_LOCALE) {
    msg = lookup(catalogs[FALLBACK_LOCALE], key)
    msgCode = FALLBACK_LOCALE
  }
  if (msg === undefined) return key
  if (isPlural(msg)) {
    const rules = cached(pluralRules, msgCode, (c) => new Intl.PluralRules(c))
    const count = Number(params?.count ?? 0)
    msg = msg[rules.select(count)] ?? msg.other
  }
  return format(brandText(msg, key), params, code)
}
```

A missing value falls back to English after the gap check.
An existing localized base value wins over an older gap.
Test both cases to avoid freezing a translation across upstream upgrades.
For a plural message supply other and preserve count as a number.
Let Intl.PluralRules choose the form for the catalog that provided it.
Keep interpolation names identical in all versions.

## Translate free text

`frontend/src/i18n/phrases.js:36`

```js
export function translatePhrase(text, phrases) {
  if (typeof text !== 'string' || !text) return text
  // The queue puts "Error: " before what went wrong; the red line and its
  // icon already say so.
  const bare = text.replace(/^Error: /, '')
  if (Object.hasOwn(phrases, bare)) return phrases[bare]
  for (const { regex, to } of patternsOf(phrases)) {
    const groups = regex.exec(bare)?.groups
    if (!groups) continue
    return to.replace(/\{(\w+)\}/g, (_, name) =>
      NESTED.has(name) ? translatePhrase(groups[name], phrases) : groups[name]
    )
  }
  return text
}
```

Use say for known server text at presentation time.
Keep raw diagnostics available to developers with secrets redacted.
A matching phrase can consume the queue's Error prefix.
An unknown message must survive intact including punctuation.
Test a literal match before a parameterized one to avoid overly broad captures.
Never translate an entire payload containing artist or playlist data.

## Reproduce with a clean browser profile

Build with the default start locale and inspect the first visible page.
Choose another language, reload and verify the deliberate choice survives.
Switch twice while the first language chunk is delayed.
Check the rendered selection once both imports finish.
Block the optional overlay and check fallback behavior independently.
Inspect an error toast, the quiz and the source link in Settings.
Compare narrow layouts for truncation and button overlap.

## Reproduce and check from the repository root

```sh
rg -n "localeReady|setLocale|translatePhrase" frontend/src/i18n frontend/src/main.js
npm --prefix frontend run build
npm --prefix frontend test -- src/__tests__/idiomaPadrao.test.js src/__tests__/i18n.test.js
```

- `frontend/src/__tests__/idiomaPadrao.test.js`
- `frontend/src/__tests__/i18n.test.js`
