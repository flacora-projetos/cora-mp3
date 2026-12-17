// Translates English text that comes without a key: what the server answers
// with (its messages are English only) and a few labels upstream wrote
// straight into a component. The texts are in locales/mod/<code>.js.

// Placeholders whose text may itself be a known phrase. The others hold
// names ("Yes" is also a band) and are carried over as they are.
const NESTED = new Set(['reason', 'reasons', 'state'])

const compiled = new WeakMap()

function toRegex(phrase) {
  const body = phrase
    .split(/(\{\w+\})/)
    .map((part) =>
      /^\{\w+\}$/.test(part)
        ? `(?<${part.slice(1, -1)}>.*?)`
        : part.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
    )
    .join('')
  return new RegExp(`^${body}$`, 's')
}

function patternsOf(phrases) {
  if (!compiled.has(phrases)) {
    compiled.set(
      phrases,
      Object.entries(phrases)
        .filter(([from]) => from.includes('{'))
        .map(([from, to]) => ({ to, regex: toRegex(from) }))
    )
  }
  return compiled.get(phrases)
}

/** `text` through `phrases`, or unchanged when none of them fits. */
export function translatePhrase(text, phrases) {
  if (typeof text !== 'string' || !text) return text
  // The queue puts "Error: " before what went wrong; the red line and its
  // icon already say so.
  const bare = text.replace(/^Error: /, '')
  if (Object.hasOwn(phrases, bare)) return phrases[bare]
  for (const { regex, to } of patternsOf(phrases)) {
    const groups = regex.exec(bare)?.groups
    if (!groups) continue
    return to.replace(/\{(\w+)\}/g, (_, name) =>
      NESTED.has(name) ? translatePhrase(groups[name], phrases) : groups[name]
    )
  }
  return text
}

/** Put an API error's message into words through `say`, in place. */
export function translateError(error, say) {
  const data = error?.response?.data
  if (typeof data?.detail === 'string') data.detail = say(data.detail)
  else if (typeof data?.detail?.message === 'string') {
    data.detail.message = say(data.detail.message)
  }
  if (typeof error?.message === 'string') error.message = say(error.message)
}
