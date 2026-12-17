// The app's own name and look, in one place, so the rest of the code (and
// the 14 translations) stays as upstream wrote it.
//
// The direction is the `data-brand` attribute of <html>, written in
// index.html and karaoke.html by `node tools/marca.mjs <direction>`.
// `?marca=visor` shows another one in that tab only, to compare them.
import {
  BRAND_NAME,
  BRAND_SHORT_NAME,
  DEFAULT_DIRECTION,
  DIRECTIONS,
} from './directions'

export { BRAND_NAME, BRAND_SHORT_NAME }

const PREVIEW_KEY = 'cora-marca'

function previewed() {
  try {
    const asked = new URLSearchParams(window.location.search).get('marca')
    if (asked) sessionStorage.setItem(PREVIEW_KEY, asked)
    return sessionStorage.getItem(PREVIEW_KEY)
  } catch {
    return null
  }
}

function pick() {
  if (typeof document === 'undefined') return DEFAULT_DIRECTION
  const root = document.documentElement
  if (!root?.dataset) return DEFAULT_DIRECTION
  const id = [previewed(), root.dataset.brand].find(
    (value) => value && Object.hasOwn(DIRECTIONS, value)
  )
  if (id && root.dataset.brand !== id) root.dataset.brand = id
  return id || DEFAULT_DIRECTION
}

/** The direction on screen: 'disco', 'visor', 'mini' or 'vitrola'. */
export const direction = pick()
export const BRAND = DIRECTIONS[direction]

// Where "Downtify" still means Downtify: the project this app is built
// on (credit, source, donations), and the apps and plugins that carry
// its name in their own stores.
const UPSTREAM_KEYS = [
  'settings.support',
  'settings.source',
  'settings.experimentalHint',
  'whatsNew.star',
  'apps.',
  'aurral.',
]

/** `text` with the app's own name, unless message `key` is about upstream. */
export function brandText(text, key = '') {
  if (!text.includes('Downtify')) return text
  if (UPSTREAM_KEYS.some((prefix) => key.startsWith(prefix))) return text
  return text.replaceAll('Downtify', BRAND_NAME)
}
