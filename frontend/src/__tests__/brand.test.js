import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { BRAND_NAME, brandText, direction } from '../brand'
import { DIRECTIONS, iconSvg, markSvg } from '../brand/directions'
import { DEFAULT_PHASE, PHASES, phaseForYear } from '../brand/phases'
import { t } from '../i18n'

const css = readFileSync(new URL('../styles/brands.css', import.meta.url), {
  encoding: 'utf8',
})

/** The `--c-*` hex colours a selector sets in brands.css. */
function colors(selector) {
  const start = css.indexOf(`${selector} {`)
  if (start < 0) throw new Error(`${selector} is not in brands.css`)
  const body = css.slice(start, css.indexOf('}', start))
  return Object.fromEntries(
    [...body.matchAll(/--c-([\w-]+):\s*(#[0-9a-f]{6})/g)].map((m) => [
      m[1],
      m[2],
    ])
  )
}

function luminance(hex) {
  const [r, g, b] = [1, 3, 5]
    .map((i) => parseInt(hex.slice(i, i + 2), 16) / 255)
    .map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4))
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

function contrast(a, b) {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x)
  return (hi + 0.05) / (lo + 0.05)
}

/** The ink/ground pairs of a palette that read below their minimum. */
function unreadable(c) {
  const pairs = []
  for (const ground of ['bg', 'side', 'surface']) {
    for (const ink of ['text', 'text-2', 'text-3', 'muted', 'accent'])
      pairs.push([ink, ground, 4.5])
    pairs.push(['danger', ground, 4.5])
    pairs.push(['faint', ground, 4])
  }
  pairs.push(['on-accent', 'accent', 4.5])
  pairs.push(['on-accent', 'accent-hi', 4.5])
  pairs.push(['on-invert', 'invert', 4.5])
  return pairs
    .map(([ink, ground, min]) => [
      `${ink} on ${ground}`,
      Number(contrast(c[ink], c[ground]).toFixed(2)),
      min,
    ])
    .filter(([, ratio, min]) => ratio < min)
}

describe('brand directions', () => {
  for (const id of Object.keys(DIRECTIONS)) {
    const base = `:root[data-brand='${id}']`
    const themes = {
      dark: colors(base),
      grey: { ...colors(base), ...colors(`${base}[data-theme='grey']`) },
      light: { ...colors(base), ...colors(`${base}[data-theme='light']`) },
    }
    for (const [theme, c] of Object.entries(themes)) {
      it(`${id} stays readable in the ${theme} theme`, () => {
        expect(unreadable(c)).toEqual([])
      })
    }

    it(`${id} draws its icon with its own colours`, () => {
      const { ground, accent } = DIRECTIONS[id].icon
      expect(themes.dark.bg).toBe(ground)
      expect(themes.dark.accent).toBe(accent)
      expect(iconSvg(id)).toContain(ground)
      expect(markSvg(id)).not.toMatch(/undefined|NaN/)
    })
  }

  it('keeps the lit screen of the visor readable', () => {
    const c = colors(`:root[data-brand='visor'] [data-brand-stage]`)
    for (const ink of ['text', 'muted', 'faint', 'accent'])
      expect(contrast(c[ink], c.surface)).toBeGreaterThan(4.5)
    expect(contrast(c.text, c.bg)).toBeGreaterThan(4.5)
    expect(contrast(c['on-accent'], c.accent)).toBeGreaterThan(4.5)
  })
})

describe('vitrola phases', () => {
  const base = `:root[data-brand='vitrola']`
  for (const { id } of PHASES) {
    for (const theme of ['', 'grey', 'light']) {
      const sel = `${base}[data-fase='${id}']${theme ? `[data-theme='${theme}']` : ''}`
      it(`phase ${id} stays readable in the ${theme || 'dark'} theme`, () => {
        // Each phase block is whole: nothing leaks from another phase.
        const c = colors(sel)
        expect(Object.keys(c).length).toBeGreaterThanOrEqual(20)
        expect(unreadable(c)).toEqual([])
      })
    }
  }

  it('starts on the phase the direction itself is painted in', () => {
    expect(colors(`${base}[data-fase='${DEFAULT_PHASE}']`)).toEqual(
      colors(base)
    )
  })

  it('picks a phase from a song year', () => {
    expect(phaseForYear('1963')).toBe('63')
    expect(phaseForYear('1966-05-16')).toBe('65')
    expect(phaseForYear(1967)).toBe('67')
    expect(phaseForYear('1969')).toBe('69')
    expect(phaseForYear('1975')).toBe('65')
    expect(phaseForYear('1984')).toBe('67')
    expect(phaseForYear('2021')).toBe('69')
    expect(phaseForYear('1958')).toBe('63')
    expect(phaseForYear('')).toBeNull()
    expect(phaseForYear(undefined)).toBeNull()
  })
})

describe('brand name', () => {
  it('replaces Downtify in the messages', () => {
    expect(t('auth.signInTitle')).toContain(BRAND_NAME)
    expect(t('auth.signInTitle')).not.toContain('Downtify')
    expect(Object.keys(DIRECTIONS)).toContain(direction)
  })

  it('leaves the original project its credit, and settings their names', () => {
    expect(t('settings.sourceHint')).toContain('Downtify')
    expect(t('settings.supportTitle')).toContain('Downtify')
    expect(t('apps.androidGroup')).toContain('Downtify')
    expect(brandText('Set DOWNTIFY_PORT')).toBe('Set DOWNTIFY_PORT')
  })
})
