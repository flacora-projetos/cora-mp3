// The Vitrola direction's phases: the whole app's colours move through a
// band's career, from black-and-white 1963 to the colour of 1967. Each
// person picks one on Home (the dial), or lets the song playing pick it
// by its year. Kept per browser, like the theme.
//
// The colours live in styles/brands.css under <html data-fase>, written
// by tools/fases.mjs; here is only which one is on.
import { computed, ref, watch } from 'vue'
import { usePlayer } from '/src/model/player'
import { direction } from './index'
import { DEFAULT_PHASE, PHASES, phaseForYear } from './phases'

export { DEFAULT_PHASE, PHASES, phaseForYear }

const CHOSEN_KEY = 'cora-fase'
const FOLLOW_KEY = 'cora-fase-segue'

function stored(key, fallback) {
  try {
    return localStorage.getItem(key) ?? fallback
  } catch {
    return fallback
  }
}
function store(key, value) {
  try {
    localStorage.setItem(key, value)
  } catch {
    // Private mode: the choice lasts this visit.
  }
}

const known = (id) => PHASES.some((phase) => phase.id === id)
const saved = stored(CHOSEN_KEY, DEFAULT_PHASE)

/** The phase picked on the dial. */
export const chosenPhase = ref(known(saved) ? saved : DEFAULT_PHASE)
/** True while the song playing decides. */
export const followMusic = ref(stored(FOLLOW_KEY, '0') === '1')

const player = usePlayer()
const songPhase = computed(() => phaseForYear(player.currentTrack.value?.year))

/** The phase on screen now. */
export const phase = computed(
  () => (followMusic.value && songPhase.value) || chosenPhase.value
)

/** Pick a phase on the dial; the song stops deciding. */
export function choosePhase(id) {
  if (!known(id)) return
  chosenPhase.value = id
  followMusic.value = false
}

watch(chosenPhase, (id) => store(CHOSEN_KEY, id))
watch(followMusic, (on) => store(FOLLOW_KEY, on ? '1' : '0'))

function paint(id, animate) {
  const root = document.documentElement
  if (root.dataset.fase === id) return
  const swap = () => {
    root.dataset.fase = id
    // The phone's bar around the app follows the ground colour.
    const ground = getComputedStyle(root).getPropertyValue('--c-bg').trim()
    const meta = document.querySelector('meta[name="theme-color"]')
    if (ground && meta) meta.setAttribute('content', ground)
  }
  const calm = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
  // The whole page dissolves into the next phase (see brands.css).
  if (animate && !calm && document.startViewTransition) {
    document.startViewTransition(swap)
  } else swap()
}

if (direction === 'vitrola' && typeof document !== 'undefined') {
  paint(phase.value, false)
  watch(phase, (id) => paint(id, true))
}
