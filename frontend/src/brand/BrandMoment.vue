<template>
  <!-- Decoration only: the parent is `relative overflow-hidden`. -->
  <div
    ref="root"
    class="pointer-events-none absolute"
    :class="place"
    aria-hidden="true"
    data-brand-moment
  >
    <div v-if="direction === 'disco'" class="brand-disc w-full">
      <div class="brand-disc-light" :style="{ rotate: `${tilt}deg` }" />
      <div class="brand-disc-hub" />
    </div>

    <div v-else-if="direction === 'vitrola'" class="brand-record w-full">
      <div class="brand-record-sheen" :style="{ rotate: `${tilt}deg` }" />
      <div class="brand-record-label" />
    </div>

    <svg
      v-else-if="direction === 'visor'"
      viewBox="0 0 13 13"
      class="w-full"
      :class="large ? 'fill-accent/15' : 'fill-fg/85'"
      shape-rendering="crispEdges"
    >
      <rect
        v-for="[x, y, w, h] in NOTE"
        :key="`${x}-${y}`"
        :x="x"
        :y="y"
        :width="w"
        :height="h"
      />
    </svg>

    <div v-else class="flex h-full gap-[5px]">
      <span
        v-for="(level, i) in levels"
        :key="i"
        class="brand-meter-column min-w-0 flex-1"
        :style="{ clipPath: `inset(${Math.round((1 - level) * 100)}% 0 0)` }"
      />
    </div>
  </div>
</template>

<script setup>
// The app's one showpiece, on Home and the sign-in page: light sliding
// over a burned CD or a vinyl record, a pixel note on the player's lit
// screen, or a level meter. The disc and the meter answer the mouse; nothing loops.
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { direction } from './index'

const props = defineProps({
  /** Behind the whole sign-in page instead of in the corner of a panel. */
  large: { type: Boolean, default: false },
})

// Two joined quavers on a 13 × 13 screen: [x, y, width, height].
const NOTE = [
  [4, 0, 9, 3],
  [4, 3, 1, 7],
  [12, 3, 1, 5],
  [1, 9, 3, 1],
  [0, 10, 5, 2],
  [1, 12, 3, 1],
  [9, 7, 3, 1],
  [8, 8, 5, 2],
  [9, 10, 3, 1],
]
const SHAPE = [
  0.3, 0.48, 0.62, 0.8, 0.7, 0.9, 0.66, 0.52, 0.74, 0.96, 0.82, 0.6, 0.44, 0.58,
  0.72, 0.5, 0.38, 0.46, 0.3, 0.2,
]

// In a panel's corner (sized by the panel, a `@container`, so it never
// reaches its words or its form), and behind a whole page.
const PLACES = {
  disco: [
    '-top-20 -right-16 w-40 sm:-top-28 sm:-right-12 sm:w-64 @xl:-top-48 @xl:-right-28 @xl:w-[25rem]',
    'top-1/2 left-1/2 w-[max(135vmin,44rem)] -translate-1/2',
  ],
  visor: [
    'top-5 right-5 w-14 sm:top-7 sm:right-8 sm:w-24 @xl:w-32',
    'top-1/2 left-1/2 w-[95vmin] -translate-1/2',
  ],
  vitrola: [
    '-top-16 -right-20 w-44 sm:-top-24 sm:-right-16 sm:w-64 @xl:-top-40 @xl:-right-24 @xl:w-[23rem]',
    'top-1/2 left-1/2 w-[max(125vmin,40rem)] -translate-1/2',
  ],
  mini: [
    'top-0 right-6 hidden h-36 w-36 sm:block @xl:w-60 @3xl:w-96',
    'inset-x-0 bottom-0 h-[70vh] opacity-45',
  ],
}
const place = computed(() => PLACES[direction][props.large ? 1 : 0])

const root = ref(null)
// The pointer across the parent, 0 to 1; null while it is elsewhere.
const across = ref(null)
const tilt = computed(() =>
  across.value === null ? 0 : Math.round((across.value - 0.5) * 110)
)
const levels = computed(() =>
  SHAPE.map((level, i) => {
    if (across.value === null) return level
    const distance = i / (SHAPE.length - 1) - across.value
    const near = Math.exp(-((distance / 0.16) ** 2))
    return Math.min(1, level * 0.7 + near * 0.5)
  })
)

let stage = null
function move(event) {
  const box = stage.getBoundingClientRect()
  across.value = box.width ? (event.clientX - box.left) / box.width : null
}
function leave() {
  across.value = null
}
onMounted(() => {
  // A still note needs no mouse; a finger has no hover to follow.
  if (direction === 'visor') return
  if (!window.matchMedia?.('(hover: hover)').matches) return
  stage = root.value?.parentElement
  stage?.addEventListener('pointermove', move, { passive: true })
  stage?.addEventListener('pointerleave', leave)
})
onBeforeUnmount(() => {
  stage?.removeEventListener('pointermove', move)
  stage?.removeEventListener('pointerleave', leave)
})
</script>
