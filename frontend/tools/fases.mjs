// Writes the colours of the Vitrola direction's four phases into
// styles/brands.css, between the `fases:inicio` and `fases:fim` marks.
// Each phase gives a few seed colours per theme; the rest (surfaces,
// lines, the quieter text) is mixed from them, and the quieter text is
// pulled toward the text colour until it reads on every ground.
//
//   cd frontend
//   node tools/fases.mjs
import { readFile, writeFile } from 'node:fs/promises'

/** Seed colours: [dark, grey, light] for each phase. */
const SEEDS = {
  // 1963-64: newsprint black and white, one red.
  63: [
    { bg: '#111111', text: '#f4f2ee', accent: '#ff5a4e', peak: '#f4f2ee' },
    { bg: '#2e2e2d', text: '#f3f1ec', accent: '#ff8d84', peak: '#f3f1ec' },
    { bg: '#e9e8e4', text: '#111111', accent: '#b8141a', peak: '#111111' },
  ],
  // 1965-66: leather, coffee, mustard and burnt orange.
  65: [
    { bg: '#1b130d', text: '#f5e9d6', accent: '#e8a92a', peak: '#e06a2c' },
    { bg: '#3a2c21', text: '#f6ead8', accent: '#f3c35a', peak: '#f08a4f' },
    { bg: '#e7d3b0', text: '#24170c', accent: '#8f3f0a', peak: '#c0571a' },
  ],
  // 1967: the marching band in colour: pink, yellow, lime on purple.
  67: [
    { bg: '#1c0f2e', text: '#fff3fb', accent: '#ff5cb8', peak: '#c8f53c' },
    { bg: '#3a2a4d', text: '#fff2fa', accent: '#ff93d0', peak: '#d6f76a' },
    { bg: '#f6e3f1', text: '#24102f', accent: '#a3127a', peak: '#4f7a00' },
  ],
  // 1968-69: a white sleeve and an afternoon in the street, green-blue.
  69: [
    { bg: '#0f1c1f', text: '#eef6f4', accent: '#7cc9ec', peak: '#a6dc8e' },
    { bg: '#283a3e', text: '#eef6f4', accent: '#a3dbf4', peak: '#bfe8ab' },
    { bg: '#eef2f1', text: '#10201f', accent: '#15627c', peak: '#3c7a30' },
  ],
}

const DANGER = ['#ff8f6b', '#ffab8f', '#a8320c']
const WARN = ['#f2c14e', '#f6d27a', '#865a00']

const hex = (rgb) =>
  `#${rgb.map((c) => Math.round(c).toString(16).padStart(2, '0')).join('')}`
const rgbOf = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16))
const mix = (a, b, t) => hex(rgbOf(a).map((c, i) => c + (rgbOf(b)[i] - c) * t))

function luminance(h) {
  const [r, g, b] = rgbOf(h)
    .map((c) => c / 255)
    .map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4))
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}
function contrast(a, b) {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x)
  return (hi + 0.05) / (lo + 0.05)
}

/** `ink` mixed `t` toward `ground`, less if it would not read on `grounds`. */
function quieter(ink, ground, t, grounds, min) {
  for (let k = t; k > 0; k -= 0.01) {
    const c = mix(ink, ground, k)
    if (grounds.every((g) => contrast(c, g) >= min)) return c
  }
  return ink
}

/** A readable ink for text on `fill`: the darkest or lightest that works. */
function onColor(fill, dark, light) {
  return contrast(dark, fill) >= contrast(light, fill) ? dark : light
}

function palette(phase, theme) {
  const i = { dark: 0, grey: 1, light: 2 }[theme]
  const { bg, text, accent, peak } = SEEDS[phase][i]
  const lit = theme === 'light'
  const side = lit
    ? mix(bg, '#ffffff', 0.45)
    : mix(
        bg,
        theme === 'grey' ? '#000000' : text,
        theme === 'grey' ? 0.1 : 0.025
      )
  const surface = lit ? mix(bg, '#ffffff', 0.7) : mix(bg, text, 0.05)
  const grounds = [bg, side, surface]
  const deep = mix(text, '#000000', 0.2)
  const c = {
    bg,
    side,
    surface,
    'surface-2': mix(bg, text, lit ? 0.06 : 0.09),
    raised: mix(bg, text, lit ? 0.12 : 0.16),
    line: mix(bg, text, lit ? 0.08 : 0.08),
    'line-2': mix(bg, text, lit ? 0.11 : 0.11),
    'line-3': mix(bg, text, lit ? 0.2 : 0.18),
    text,
    'text-2': quieter(text, bg, 0.12, grounds, 4.6),
    'text-3': quieter(text, bg, 0.24, grounds, 4.6),
    muted: quieter(text, bg, 0.36, grounds, 4.6),
    faint: quieter(text, bg, 0.5, grounds, 4.1),
    accent,
    'accent-hi': lit
      ? mix(accent, '#000000', 0.2)
      : mix(accent, '#ffffff', 0.25),
    'on-accent': '',
    danger: DANGER[i],
    warn: WARN[i],
    glass: '',
    invert: text,
    'on-invert': lit ? '#ffffff' : bg,
    peak,
  }
  c['on-accent'] = lit
    ? '#ffffff'
    : onColor(accent, mix(bg, '#000000', 0.4), deep)
  const [r, g, b] = rgbOf(surface)
  c.glass = `rgb(${r} ${g} ${b} / 0.9)`
  return c
}

/** Every pair brand.test.js checks, below its minimum. */
function unreadable(c) {
  const low = []
  for (const ground of ['bg', 'side', 'surface']) {
    for (const ink of ['text', 'text-2', 'text-3', 'muted', 'accent', 'danger'])
      if (contrast(c[ink], c[ground]) < 4.5) low.push(`${ink}/${ground}`)
    if (contrast(c.faint, c[ground]) < 4) low.push(`faint/${ground}`)
  }
  for (const [ink, ground] of [
    ['on-accent', 'accent'],
    ['on-accent', 'accent-hi'],
    ['on-invert', 'invert'],
  ])
    if (contrast(c[ink], c[ground]) < 4.5) low.push(`${ink}/${ground}`)
  return low
}

function block(selector, c) {
  const lines = Object.entries(c).map(([k, v]) => `  --c-${k}: ${v};`)
  return `${selector} {\n${lines.join('\n')}\n}`
}

const DEFAULT_PHASE = '65'
const root = ":root[data-brand='vitrola']"
const THEME = {
  dark: '',
  grey: "[data-theme='grey']",
  light: "[data-theme='light']",
}

function css() {
  const out = []
  // The default phase sits on the direction itself, so the app is whole
  // before phase.js has run (and in brand.test.js).
  for (const [theme, sel] of Object.entries(THEME))
    out.push(block(`${root}${sel}`, palette(DEFAULT_PHASE, theme)))
  for (const phase of Object.keys(SEEDS))
    for (const [theme, sel] of Object.entries(THEME))
      out.push(
        block(`${root}[data-fase='${phase}']${sel}`, palette(phase, theme))
      )
  return out.join('\n')
}

{
  let failed = false
  for (const phase of Object.keys(SEEDS))
    for (const theme of Object.keys(THEME)) {
      const low = unreadable(palette(phase, theme))
      if (low.length) {
        failed = true
        console.error(`${phase} ${theme}: ${low.join(', ')}`)
      }
    }
  const path = new URL('../src/styles/brands.css', import.meta.url)
  const text = await readFile(path, 'utf8')
  const start = '/* fases:inicio */'
  const end = '/* fases:fim */'
  const a = text.indexOf(start)
  const b = text.indexOf(end)
  if (a < 0 || b < 0) throw new Error('brands.css has no fases marks')
  await writeFile(
    path,
    `${text.slice(0, a + start.length)}\n${css()}\n${text.slice(b)}`
  )
  console.log(
    failed ? 'Written, with colours that do not read (above).' : 'Written.'
  )
  process.exitCode = failed ? 1 : 0
}
