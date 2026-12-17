// Puts one visual direction on the whole app: the page shells, the
// installable app's manifest, and every icon file.
//
//   cd frontend
//   npm install --no-save @resvg/resvg-js   (draws the icons; once)
//   node tools/marca.mjs disco|visor|mini
import { readFile, readdir, writeFile } from 'node:fs/promises'
import { Resvg } from '@resvg/resvg-js'
import {
  BRAND_NAME,
  BRAND_SHORT_NAME,
  DIRECTIONS,
  iconSvg,
} from '../src/brand/directions.js'

const id = process.argv[2]
if (!Object.hasOwn(DIRECTIONS, id ?? '')) {
  console.error(`Use: ${Object.keys(DIRECTIONS).join(' | ')}`)
  process.exit(1)
}

const { ground } = DIRECTIONS[id].icon
const file = (path) => new URL(`../${path}`, import.meta.url)

async function rewrite(path, change) {
  await writeFile(file(path), change(await readFile(file(path), 'utf8')))
}

function png(size) {
  const drawing = new Resvg(iconSvg(id), {
    fitTo: { mode: 'width', value: size },
  })
  return Buffer.from(drawing.render().asPng())
}

/** An .ico that holds PNGs, which every current browser reads. */
function ico(sizes) {
  const images = sizes.map(png)
  const head = Buffer.alloc(6 + 16 * sizes.length)
  head.writeUInt16LE(1, 2)
  head.writeUInt16LE(sizes.length, 4)
  let offset = head.length
  images.forEach((image, i) => {
    const entry = 6 + 16 * i
    head.writeUInt8(sizes[i], entry)
    head.writeUInt8(sizes[i], entry + 1)
    head.writeUInt16LE(1, entry + 4)
    head.writeUInt16LE(32, entry + 6)
    head.writeUInt32LE(image.length, entry + 8)
    head.writeUInt32LE(offset, entry + 12)
    offset += image.length
  })
  return Buffer.concat([head, ...images])
}

const shell = (title) => (html) =>
  html
    .replace(/<html[^>]*>/, `<html lang="pt-BR" data-brand="${id}">`)
    .replace(/<title>.*<\/title>/, `<title>${title}</title>`)
    .replace(
      /(apple-mobile-web-app-title" content=")[^"]*/,
      `$1${BRAND_SHORT_NAME}`
    )
await rewrite('index.html', (html) =>
  shell(BRAND_NAME)(html).replace(
    /(name="theme-color" content=")[^"]*/,
    `$1${ground}`
  )
)
await rewrite('karaoke.html', shell(`${BRAND_NAME} · Karaokê`))

await rewrite('public/manifest.json', (json) => {
  const manifest = {
    ...JSON.parse(json),
    name: BRAND_NAME,
    short_name: BRAND_SHORT_NAME,
    description: 'Busque, baixe e ouça suas músicas em MP3.',
    background_color: ground,
    theme_color: ground,
  }
  return `${JSON.stringify(manifest, null, 2)}\n`
})

const FIXED = {
  'apple-touch-icon.png': 180,
  'favicon-16x16.png': 16,
  'favicon-32x32.png': 32,
  'android-chrome-192x192.png': 192,
  'android-chrome-512x512.png': 512,
}
for (const name of await readdir(file('public/'))) {
  const size = FIXED[name] ?? Number(/^(\d+)\.png$/.exec(name)?.[1])
  if (size) await writeFile(file(`public/${name}`), png(size))
}
await writeFile(file('public/favicon.ico'), ico([16, 32, 48]))
console.log(`${BRAND_NAME}: ${DIRECTIONS[id].label}`)
