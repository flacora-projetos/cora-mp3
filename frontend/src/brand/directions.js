// The visual directions of Corá MP3 Revival. The colours and type
// of each live in styles/brands.css; here is what CSS can't say: the
// logo, the icon's own colours and the fonts a <canvas> needs by name.
//
// No Vue in here: tools/marca.mjs (the command that switches direction
// and draws the app icons) reads this file too.

export const BRAND_NAME = 'Corá MP3 Revival'
/** Under a phone's home-screen icon, where the full name is cut. */
export const BRAND_SHORT_NAME = 'Corá MP3'
export const DEFAULT_DIRECTION = 'disco'

const round = (value) => Math.round(value * 100) / 100

/** A point `radius` away from the disc's centre, `angle` in degrees. */
function at(radius, angle) {
  const rad = (angle * Math.PI) / 180
  return `${round(32 + radius * Math.cos(rad))} ${round(32 + radius * Math.sin(rad))}`
}

/** A slice of the disc between two angles (clockwise, 0 = right). */
function slice(inner, outer, from, to) {
  const large = to - from > 180 ? 1 : 0
  return (
    `M${at(outer, from)}A${outer} ${outer} 0 ${large} 1 ${at(outer, to)}` +
    `L${at(inner, to)}A${inner} ${inner} 0 ${large} 0 ${at(inner, from)}Z`
  )
}

// A CD whose missing slice makes it a C, with "play" coming out of it.
function discMark({ accent, ink }) {
  return (
    `<path fill="${accent}" d="${slice(13, 30, 33, 327)}"/>` +
    `<path fill="#fff" fill-opacity=".62" d="${slice(13, 30, 212, 234)}"/>` +
    `<path fill="#fff" fill-opacity=".3" d="${slice(13, 30, 234, 246)}"/>` +
    `<path fill="#fff" fill-opacity=".4" d="${slice(13, 30, 62, 78)}"/>` +
    `<path fill="${ink}" d="M27 23.5v17L47 32z"/>`
  )
}

// The pen-drive player: a screen showing "play", and its one button.
function stickMark({ accent, ground }) {
  // "Play" in pixels: how many are lit on each row of the screen.
  const play = [1, 2, 3, 2, 1]
  return (
    `<rect fill="${accent}" x="2" y="15" width="60" height="34" rx="11"/>` +
    `<rect fill="${ground}" x="9" y="22" width="29" height="20" rx="3"/>` +
    play
      .map(
        (lit, row) =>
          `<rect fill="${accent}" x="18" y="${24 + row * 3.2}" width="${lit * 4}" height="3.3"/>`
      )
      .join('') +
    `<circle fill="${ground}" cx="49.5" cy="32" r="7"/>` +
    `<circle fill="${accent}" cx="49.5" cy="32" r="2.6"/>`
  )
}

// A C lit on a level meter, its last block in the red.
function meterMark({ accent, peak }) {
  const blocks = []
  for (let row = 0; row < 5; row += 1) {
    for (let col = 0; col < 3; col += 1) {
      if (col > 0 && row > 0 && row < 4) continue
      const fill = row === 0 && col === 2 ? peak : accent
      blocks.push(
        `<rect fill="${fill}" x="${4 + col * 19.5}" y="${3.5 + row * 12}" width="17" height="9" rx="1.5"/>`
      )
    }
  }
  return blocks.join('')
}

// A record on the platter with the tonearm resting on it. The arm is
// outlined in the ground colour, so it reads over the record.
function vinylMark({ accent, ink, ground }) {
  const arm = 'M56 8L51 25L41 36'
  return (
    `<circle fill="${ink}" cx="28" cy="36" r="26"/>` +
    `<circle fill="none" stroke="${ground}" stroke-opacity=".4" cx="28" cy="36" r="21"/>` +
    `<circle fill="none" stroke="${ground}" stroke-opacity=".4" cx="28" cy="36" r="16.5"/>` +
    `<circle fill="${accent}" cx="28" cy="36" r="10"/>` +
    `<circle fill="${ground}" cx="28" cy="36" r="2.2"/>` +
    `<path d="${arm}" fill="none" stroke="${ground}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>` +
    `<path d="${arm}" fill="none" stroke="${ink}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>` +
    `<circle fill="${ink}" stroke="${ground}" stroke-width="2.5" cx="56" cy="8" r="5.5"/>`
  )
}

const FALLBACK = '"Segoe UI", system-ui, sans-serif'

export const DIRECTIONS = {
  disco: {
    label: 'Disco Gravado',
    mark: discMark,
    icon: { ground: '#121317', accent: '#ff5fa2', ink: '#ffffff' },
    display: `"Unbounded Variable", ${FALLBACK}`,
    sans: `"Onest Variable", ${FALLBACK}`,
  },
  visor: {
    label: 'Visor Azul',
    mark: stickMark,
    icon: { ground: '#0a1030', accent: '#73baff' },
    display: `"Handjet Variable", ${FALLBACK}`,
    sans: `"Instrument Sans Variable", ${FALLBACK}`,
  },
  mini: {
    label: 'Mini System',
    mark: meterMark,
    icon: { ground: '#0d1415', accent: '#45e0cf', peak: '#ff6a3d' },
    display: `"Anybody Variable", ${FALLBACK}`,
    sans: `"Hanken Grotesk Variable", ${FALLBACK}`,
  },
  vitrola: {
    label: 'Vitrola',
    mark: vinylMark,
    icon: { ground: '#1b130d', accent: '#e8a92a', ink: '#f5e9d6' },
    display: `"Fraunces Variable", ${FALLBACK}`,
    sans: `"Jost Variable", ${FALLBACK}`,
  },
}

/** The mark as an SVG fragment on a 64 × 64 grid. */
export function markSvg(id, colors) {
  const direction = DIRECTIONS[id] || DIRECTIONS[DEFAULT_DIRECTION]
  return direction.mark({ ...direction.icon, ...colors })
}

/** The app icon: the mark on its ground, inside a maskable safe zone. */
export function iconSvg(id) {
  const { ground } = (DIRECTIONS[id] || DIRECTIONS[DEFAULT_DIRECTION]).icon
  return (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">' +
    `<rect width="64" height="64" fill="${ground}"/>` +
    `<g transform="translate(11.5 11.5) scale(.640625)">${markSvg(id)}</g></svg>`
  )
}
