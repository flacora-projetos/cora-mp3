// Corá MP3 Revival: the taste quiz's own rules (pure, tested in
// __tests__/tasteQuiz.test.js). The server validates again
// (downtify/taste/catalog.py); these keep the page honest meanwhile.

import { RUN_RESULT } from './texts'

export const STEPS = [
  'generos',
  'artistas',
  'epocas',
  'clima',
  'evitar',
  'descoberta',
]
export const MAX_ARTISTS = 30
export const DEFAULT_LIMIT = 50
export const MIN_LIMIT = 1
export const MAX_LIMIT = 50

const key = (name) =>
  String(name || '')
    .trim()
    .toLocaleLowerCase('pt-BR')

/** *list* with *id* added, or taken out when it was there. */
export function toggle(list, id) {
  return list.includes(id) ? list.filter((x) => x !== id) : [...list, id]
}

/** *list* with *artist* (`{name, deezer_id}`) added once, up to the cap. */
export function addArtist(list, artist) {
  const name = String(artist?.name || '').trim()
  if (!name || list.length >= MAX_ARTISTS) return list
  if (list.some((a) => key(a.name) === key(name))) return list
  return [...list, { name, deezer_id: String(artist?.deezer_id || '') }]
}

export function removeArtist(list, name) {
  return list.filter((a) => key(a.name) !== key(name))
}

export function hasArtist(list, name) {
  return list.some((a) => key(a.name) === key(name))
}

export function clampLimit(value) {
  const n = Math.round(Number(value))
  if (!Number.isFinite(n)) return DEFAULT_LIMIT
  return Math.min(MAX_LIMIT, Math.max(MIN_LIMIT, n))
}

/** The page's form from what `GET /api/me/taste-quiz` answered. A first
 * quiz has the weekly download on, so the choice is in plain sight. */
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

/** A genre picked as liked stops being rejected, and the other way. */
export function pickGenre(form, id) {
  return {
    ...form,
    genres: toggle(form.genres, id),
    avoid_genres: form.avoid_genres.filter((g) => g !== id),
  }
}

export function rejectGenre(form, id) {
  return {
    ...form,
    avoid_genres: toggle(form.avoid_genres, id),
    genres: form.genres.filter((g) => g !== id),
  }
}

/** The body of `PUT /api/me/taste-quiz`. */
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

/** Whether the step lets the user go on: only genres are required. */
export function canAdvance(step, form) {
  if (step === 'generos') return form.genres.length > 0
  return true
}

/** Genres split into national and international, catalog order kept. */
export function genreSections(catalog) {
  const genres = catalog?.genres || []
  return [
    { id: 'national', genres: genres.filter((g) => g.national) },
    { id: 'international', genres: genres.filter((g) => !g.national) },
  ].filter((section) => section.genres.length)
}

/** Example artists of the picked genres not added yet (quick picks on
 * the artists step), at most *limit*. */
export function exampleArtists(catalog, form, limit = 12) {
  const found = []
  for (const genre of catalog?.genres || []) {
    if (!form.genres.includes(genre.id)) continue
    for (const name of genre.examples) {
      if (hasArtist(form.artists, name) || hasArtist(form.avoid_artists, name))
        continue
      if (found.includes(name)) continue
      found.push(name)
    }
  }
  return found.slice(0, limit)
}

/** Whether the quiz should open on its own (first access): the server
 * says it was never answered nor put off, and it isn't open already. */
export function shouldOpenQuiz(status, routeName) {
  return Boolean(status?.needs_quiz) && routeName !== 'TasteQuiz'
}

/** What a "download now" run says to the user. */
export function runMessage(result) {
  const say = RUN_RESULT[result?.reason || ''] || RUN_RESULT.nothing_new
  return say(Number(result?.queued || 0))
}

/** "16/12/2026" from an ISO date, '' when there is none. */
export function shortDate(iso) {
  if (!iso) return ''
  const date = new Date(iso)
  return Number.isNaN(date.getTime())
    ? ''
    : date.toLocaleDateString('pt-BR', { timeZone: 'UTC' })
}
