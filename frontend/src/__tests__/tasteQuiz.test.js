// Corá MP3 Revival: the taste quiz's page rules (src/mod/quiz/quiz.js).
import { describe, expect, it, vi } from 'vitest'
import {
  DEFAULT_LIMIT,
  MAX_ARTISTS,
  STEPS,
  addArtist,
  canAdvance,
  clampLimit,
  exampleArtists,
  formFrom,
  genreSections,
  hasArtist,
  payloadFrom,
  pickGenre,
  rejectGenre,
  removeArtist,
  runMessage,
  shortDate,
  shouldOpenQuiz,
  toggle,
} from '../mod/quiz/quiz.js'
import { RUN_RESULT, STEP_TEXT } from '../mod/quiz/texts.js'
import { routes } from '../router/index.js'

// The app's router, without a browser: a memory history, no home page.
vi.mock('vue-router', async () => {
  const actual = await vi.importActual('vue-router')
  return { ...actual, createWebHistory: actual.createMemoryHistory }
})
vi.mock('/src/config', () => ({ default: { BASEURL: '' } }))
vi.mock('/src/views/HomeView.vue', () => ({ default: {} }))

const CATALOG = {
  genres: [
    {
      id: 'mpb',
      label: 'MPB',
      examples: ['Caetano Veloso', 'Gilberto Gil'],
      national: true,
    },
    {
      id: 'samba',
      label: 'Samba',
      examples: ['Cartola', 'Gilberto Gil'],
      national: true,
    },
    { id: 'rock', label: 'Rock', examples: ['Queen'], national: false },
  ],
  eras: [{ id: '80s', label: 'Anos 80' }],
  moods: [{ id: 'festa', label: 'Festa' }],
}

describe('taste quiz', () => {
  it('has a title and a hint for every step', () => {
    expect(STEPS).toHaveLength(6)
    for (const step of STEPS) {
      expect(STEP_TEXT[step].title).toBeTruthy()
      expect(STEP_TEXT[step].hint).toBeTruthy()
    }
  })

  it('toggles choices', () => {
    expect(toggle(['a'], 'b')).toEqual(['a', 'b'])
    expect(toggle(['a', 'b'], 'a')).toEqual(['b'])
  })

  it('adds an artist once, ignoring case, up to the cap', () => {
    let list = addArtist([], { name: ' Djavan ', deezer_id: 12 })
    list = addArtist(list, { name: 'djavan' })
    list = addArtist(list, { name: '' })
    expect(list).toEqual([{ name: 'Djavan', deezer_id: '12' }])
    expect(hasArtist(list, 'DJAVAN')).toBe(true)
    expect(removeArtist(list, 'DJAVAN')).toEqual([])

    const full = Array.from({ length: MAX_ARTISTS }, (_, n) => ({
      name: `A${n}`,
    }))
    expect(addArtist(full, { name: 'One more' })).toBe(full)
  })

  it('keeps a genre either liked or rejected, never both', () => {
    let form = formFrom(null)
    form = pickGenre(form, 'mpb')
    expect(form.genres).toEqual(['mpb'])
    form = rejectGenre(form, 'mpb')
    expect(form.genres).toEqual([])
    expect(form.avoid_genres).toEqual(['mpb'])
    form = pickGenre(form, 'mpb')
    expect(form.avoid_genres).toEqual([])
  })

  it('needs a genre before going on, and nothing else', () => {
    const form = formFrom(null)
    expect(canAdvance('generos', form)).toBe(false)
    expect(canAdvance('generos', pickGenre(form, 'rock'))).toBe(true)
    for (const step of STEPS.slice(1)) {
      expect(canAdvance(step, form)).toBe(true)
    }
  })

  it('starts a first quiz with the weekly download on, a redo as saved', () => {
    const first = formFrom({ answers: {}, answered_at: '' })
    expect(first.auto_enabled).toBe(true)
    expect(first.weekly_limit).toBe(DEFAULT_LIMIT)

    const redo = formFrom({
      answers: { genres: ['rock'], avoid_explicit: true },
      answered_at: '2026-12-16T12:00:00+00:00',
      auto_enabled: false,
      weekly_limit: 7,
    })
    expect(redo.genres).toEqual(['rock'])
    expect(redo.avoid_explicit).toBe(true)
    expect(redo.auto_enabled).toBe(false)
    expect(redo.weekly_limit).toBe(7)
  })

  it('sends a clamped limit with the answers', () => {
    const body = payloadFrom({ ...formFrom(null), weekly_limit: 500 })
    expect(body.weekly_limit).toBe(50)
    expect(Object.keys(body).sort()).toEqual(
      [
        'artists',
        'auto_enabled',
        'avoid_artists',
        'avoid_explicit',
        'avoid_genres',
        'eras',
        'genres',
        'moods',
        'weekly_limit',
      ].sort()
    )
    expect(clampLimit('x')).toBe(DEFAULT_LIMIT)
    expect(clampLimit(0)).toBe(1)
    expect(clampLimit('12')).toBe(12)
  })

  it('splits genres into national and international', () => {
    const [national, international] = genreSections(CATALOG)
    expect(national.id).toBe('national')
    expect(national.genres.map((g) => g.id)).toEqual(['mpb', 'samba'])
    expect(international.genres.map((g) => g.id)).toEqual(['rock'])
    expect(genreSections({ genres: [] })).toEqual([])
  })

  it('offers the picked genres example artists not chosen yet', () => {
    const form = {
      ...formFrom(null),
      genres: ['mpb', 'samba'],
      artists: [{ name: 'Caetano Veloso', deezer_id: '' }],
      avoid_artists: [{ name: 'Cartola', deezer_id: '' }],
    }
    expect(exampleArtists(CATALOG, form)).toEqual(['Gilberto Gil'])
  })

  it('opens the quiz on first access only', () => {
    expect(shouldOpenQuiz({ needs_quiz: true }, 'Home')).toBe(true)
    expect(shouldOpenQuiz({ needs_quiz: true }, 'TasteQuiz')).toBe(false)
    expect(shouldOpenQuiz({ needs_quiz: false }, 'Home')).toBe(false)
    expect(shouldOpenQuiz(null, 'Home')).toBe(false)
  })

  it('says what a "download now" did', () => {
    expect(runMessage({ queued: 3, reason: '' })).toBe(
      '3 músicas novas foram para a fila.'
    )
    expect(runMessage({ queued: 1, reason: '' })).toBe(
      '1 música nova foi para a fila.'
    )
    expect(runMessage({ queued: 0, reason: 'limit_reached' })).toBe(
      RUN_RESULT.limit_reached()
    )
    expect(runMessage({ queued: 0, reason: 'unknown' })).toBe(
      RUN_RESULT.nothing_new()
    )
  })

  it('shows dates the Brazilian way', () => {
    expect(shortDate('2026-12-16T12:00:00+00:00')).toBe('16/12/2026')
    expect(shortDate('')).toBe('')
    expect(shortDate('nope')).toBe('')
  })

  it('has its pages in the router, loaded on demand', () => {
    const quiz = routes.find((r) => r.name === 'TasteQuiz')
    const suggestions = routes.find((r) => r.name === 'TasteSuggestions')
    expect(quiz.path).toBe('/quiz')
    expect(suggestions.path).toBe('/quiz/sugestoes')
    expect(typeof quiz.component).toBe('function')
    // Before the catch-all, or they could never be reached.
    const names = routes.map((r) => r.name || r.path)
    expect(names.indexOf('TasteQuiz')).toBeLessThan(
      names.indexOf('/:pathMatch(.*)*')
    )
  })
})
