// The Vitrola direction's four phases and which one a song's year calls
// for. Plain data, no Vue (phase.js holds which one is on).

export const PHASES = [
  { id: '63', name: 'Iê-iê-iê', years: '1963–64' },
  { id: '65', name: 'Folk', years: '1965–66' },
  { id: '67', name: 'Psicodelia', years: '1967' },
  { id: '69', name: 'Maturidade', years: '1968–69' },
]
export const DEFAULT_PHASE = '65'

/**
 * The phase a song's year calls for: the 1960s year by year, then each
 * later decade the phase that dresses it best (the earthy 70s are Folk,
 * the neon 80s Psicodelia, from the 90s on the clean Maturidade). Before
 * 1963 it is Iê-iê-iê; with no year, null.
 */
export function phaseForYear(value) {
  const year = Number(/\d{4}/.exec(String(value ?? ''))?.[0])
  if (!year) return null
  if (year < 1965) return '63'
  if (year < 1967) return '65'
  if (year < 1968) return '67'
  if (year < 1970) return '69'
  if (year < 1980) return '65'
  if (year < 1990) return '67'
  return '69'
}
