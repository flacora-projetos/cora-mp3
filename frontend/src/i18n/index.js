import { ref, shallowReactive } from 'vue'
import en from './locales/en.js'
import { brandText } from '../brand'
import { translatePhrase } from './phrases'

// Registry of available locales. To add a new language:
//   1. Create ./locales/<code>.js exporting the same key shape as en.js
//   2. Add an entry below — `code` is the value stored in localStorage
//      and the file's name, `name` is the label shown in the language
//      picker.
// Only English (the fallback) ships with the app: every other language is
// its own file, fetched the first time it is shown (`loadLocale`).
export const AVAILABLE_LOCALES = [
  { code: 'en', name: 'English' },
  { code: 'es', name: 'Español' },
  { code: 'pt-BR', name: 'Português (BR)' },
  { code: 'el', name: 'Ελληνικά' },
  { code: 'fr', name: 'Français' },
  { code: 'tr', name: 'Türkçe' },
  { code: 'hu', name: 'Magyar' },
  { code: 'bg', name: 'Български' },
  { code: 'de', name: 'Deutsch' },
  { code: 'ko', name: '한국어' },
  { code: 'ru', name: 'Русский' },
  { code: 'zh-CN', name: '简体中文' },
  { code: 'zh-TW', name: '繁體中文' },
  { code: 'it', name: 'Italiano' },
]

// English is complete, so it stands in for whatever is missing elsewhere.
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

function readStored(key) {
  try {
    return localStorage.getItem(key)
  } catch {
    return null
  }
}

/** Whether a language was ever picked in this browser (or its account). */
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

// The language picked, and the one on screen: they differ only while a
// newly picked language is still being fetched, so the page keeps the
// previous one meanwhile instead of flashing English.
export const currentLocale = ref(initial)
const shownLocale = ref(FALLBACK_LOCALE)

function show(code) {
  return loadLocale(code)
    .then(() => {
      if (currentLocale.value === code && catalogs[code]) {
        shownLocale.value = code
      }
    })
    .catch(() => {
      // Offline or gone: English stays on screen, the next pick retries.
    })
}

/** Resolves once the starting language is on screen (main.js waits). */
export const localeReady = show(initial)

const PLURAL_FORMS = ['zero', 'one', 'two', 'few', 'many', 'other']

/** `{ one: '…', other: '…' }` — a message with plural forms. */
function isPlural(value) {
  return (
    value !== null &&
    typeof value === 'object' &&
    typeof value.other === 'string' &&
    Object.keys(value).every((form) => PLURAL_FORMS.includes(form))
  )
}

function lookup(messages, key) {
  if (!messages) return undefined
  const parts = key.split('.')
  let cur = messages
  for (const p of parts) {
    if (cur == null || typeof cur !== 'object') return undefined
    cur = cur[p]
  }
  return typeof cur === 'string' || isPlural(cur) ? cur : undefined
}

const numberFormats = new Map()
const pluralRules = new Map()

function cached(map, code, make) {
  if (!map.has(code)) map.set(code, make(code))
  return map.get(code)
}

function format(template, params, code) {
  if (!params) return template
  const numbers = cached(numberFormats, code, (c) => new Intl.NumberFormat(c))
  return template.replace(/\{(\w+)\}/g, (_, name) => {
    const value = params[name]
    if (value === undefined || value === null) return `{${name}}`
    return typeof value === 'number' ? numbers.format(value) : String(value)
  })
}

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

/**
 * English text that has no key (a server message, a label written in a
 * component) in the language on screen, or as it is when unknown.
 */
export function say(text) {
  const phrases = extras[shownLocale.value]?.phrases
  return phrases ? translatePhrase(text, phrases) : text
}

/**
 * Pick a language. The choice is made (and saved) at once; the returned
 * promise resolves when its messages are on screen.
 */
export function setLocale(code) {
  if (!known(code)) return Promise.resolve()
  currentLocale.value = code
  localeChosen.value = true
  try {
    localStorage.setItem(STORAGE_KEY, code)
    localStorage.setItem(CHOSEN_KEY, '1')
  } catch {
    // ignore storage errors (private mode, etc.)
  }
  if (typeof document !== 'undefined') {
    document.documentElement.setAttribute('lang', code)
  }
  if (catalogs[code]) {
    shownLocale.value = code
    return Promise.resolve()
  }
  return show(code)
}

export function useI18n() {
  return {
    t,
    say,
    locale: currentLocale,
    setLocale,
    locales: AVAILABLE_LOCALES,
  }
}

// Apply on initial load
if (typeof document !== 'undefined') {
  document.documentElement.setAttribute('lang', currentLocale.value)
}
