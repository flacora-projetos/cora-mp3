// Corá MP3 Revival opens in Brazilian Portuguese, whatever the browser
// speaks, and a language somebody picks is kept.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import en from '../i18n/locales/en.js'
import { gaps, phrases } from '../i18n/locales/mod/pt-BR.js'
import { translateError, translatePhrase } from '../i18n/phrases'

const placeholders = (text) =>
  [...text.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort()

let store
async function boot(saved = {}) {
  vi.resetModules()
  vi.stubEnv('VITE_START_LOCALE', '')
  store = { ...saved }
  vi.stubGlobal('localStorage', {
    getItem: (key) => store[key] ?? null,
    setItem: (key, value) => {
      store[key] = value
    },
  })
  vi.stubGlobal('navigator', { language: 'en-US', languages: ['en-US'] })
  const i18n = await import('../i18n/index.js')
  await i18n.localeReady
  return i18n
}

afterEach(() => {
  vi.doUnmock('/src/model/api')
  vi.unstubAllEnvs()
  vi.unstubAllGlobals()
})

describe('the starting language', () => {
  it('is Portuguese in an English browser', async () => {
    const { currentLocale, t } = await boot()
    expect(currentLocale.value).toBe('pt-BR')
    expect(t('auth.signIn')).toBe('Entrar')
  })

  it('shows no server command on the sign-in screen', async () => {
    const { t } = await boot()
    expect(t('auth.forgotHint')).not.toMatch(/python|auth-reset|servidor/)
  })

  it('does not follow the English the old default left behind', async () => {
    const { currentLocale } = await boot({ 'downtify-locale': 'en' })
    expect(currentLocale.value).toBe('pt-BR')
  })

  it('keeps a language that was picked', async () => {
    const first = await boot()
    await first.setLocale('en')
    const again = await boot(store)
    expect(again.currentLocale.value).toBe('en')
    expect(again.t('auth.signIn')).toBe('Sign in')
    expect((await boot({ 'downtify-locale': 'es' })).currentLocale.value).toBe(
      'es'
    )
  })
})

describe('the language kept with the account', () => {
  let setPreferences

  async function signIn(preferences) {
    const i18n = await boot()
    setPreferences = vi.fn(() => Promise.resolve({ data: {} }))
    vi.doMock('/src/model/api', () => ({
      default: {
        onUnauthorized: () => () => {},
        onMessage: () => () => {},
        getAuthStatus: () => Promise.resolve({ data: { signed_in: true } }),
        getMe: () => Promise.resolve({ data: { preferences } }),
        setPreferences,
      },
    }))
    // Only the language matters here; the player needs a whole browser.
    vi.doMock('/src/model/player', () => ({ usePlayer: () => ({}) }))
    const { useAccount } = await import('../model/account.js')
    await useAccount().start()
    return i18n
  }
  const full = { theme: 'dark', show_lyrics: true, search_albums: true }

  beforeEach(() => vi.resetModules())
  afterEach(() => vi.doUnmock('/src/model/player'))

  it('is put right when it is English nobody picked', async () => {
    const { currentLocale } = await signIn({ ...full, locale: 'en' })
    expect(currentLocale.value).toBe('pt-BR')
    expect(setPreferences).toHaveBeenCalledTimes(1)
    expect(setPreferences.mock.calls[0][0]).toMatchObject({
      locale: 'pt-BR',
      locale_chosen: false,
    })
  })

  it('is followed when it was picked', async () => {
    const picked = { ...full, locale: 'en', locale_chosen: true }
    expect((await signIn(picked)).currentLocale.value).toBe('en')
    expect(setPreferences).not.toHaveBeenCalled()
  })

  it('is followed when it is another language', async () => {
    const { currentLocale } = await signIn({ ...full, locale: 'es' })
    expect(currentLocale.value).toBe('es')
  })
})

describe('what pt-BR.js still has in English', () => {
  const valueAt = (key) => key.split('.').reduce((cur, k) => cur?.[k], en)

  it('only fills keys that exist, with the same placeholders', () => {
    for (const [key, text] of Object.entries(gaps)) {
      expect(typeof valueAt(key), key).toBe('string')
      expect(placeholders(text), key).toEqual(placeholders(valueAt(key)))
    }
  })

  it('is shown in Portuguese', async () => {
    const { t } = await boot()
    expect(t('libraryOnly.title')).not.toBe(en.libraryOnly.title)
  })
})

describe('text that comes without a key', () => {
  const pt = (text) => translatePhrase(text, phrases)

  it('carries over only what the English text has', () => {
    for (const [from, to] of Object.entries(phrases)) {
      const known = placeholders(from)
      for (const name of placeholders(to)) expect(known, from).toContain(name)
    }
  })

  it('is translated, names and numbers kept', () => {
    expect(pt('The current password is wrong')).toBe(
      'A senha atual está errada'
    )
    expect(pt('Use at least 8 characters')).toBe('Use pelo menos 8 caracteres')
    expect(pt('A playlist named Yes already exists')).toBe(
      'Já existe uma playlist chamada Yes'
    )
    expect(pt('slskd · queued (1/3)')).toBe('slskd · na fila (1/3)')
    expect(pt('Download failed: Network Error')).toContain('Sem conexão')
  })

  it('understands the errors of a failed download', () => {
    expect(pt('Error: ERROR: [youtube] abc: Video unavailable')).toBe(
      'Este vídeo não está disponível no YouTube.'
    )
    expect(
      pt(
        'ERROR: [youtube] x: Sign in to confirm you’re not a bot. Use --cookies'
      )
    ).toContain('YouTube')
  })

  it('stays as it is when unknown, or in another language', async () => {
    expect(pt('Something new')).toBe('Something new')
    expect(pt(undefined)).toBeUndefined()
    const { say, setLocale } = await boot()
    expect(say('Playlist not found')).toBe('Playlist não encontrada')
    await setLocale('en')
    expect(say('Playlist not found')).toBe('Playlist not found')
  })

  it('is put into an API error in place', () => {
    const error = {
      message: 'Request failed with status code 404',
      response: { data: { detail: 'Playlist not found' } },
    }
    translateError(error, pt)
    expect(error.response.data.detail).toBe('Playlist não encontrada')
    expect(error.message).toContain('404')
    const coded = {
      response: { data: { detail: { code: 'x', message: 'Not Found' } } },
    }
    translateError(coded, pt)
    expect(coded.response.data.detail).toEqual({
      code: 'x',
      message: 'Não encontrado',
    })
    expect(() => translateError(undefined, pt)).not.toThrow()
  })

  it('leaves alone the answers the code compares', () => {
    for (const text of [
      'Wrong username or password',
      'ListenBrainz refused the token',
      'The server address must start with http:// or https://',
    ]) {
      expect(pt(text)).toBe(text)
    }
  })
})
