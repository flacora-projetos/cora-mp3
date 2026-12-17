<template>
  <!-- Vitrola: the artwork is the record's label; press play and the arm
       comes down on the record, which turns with the song. -->
  <div v-if="direction === 'vitrola'" class="brand-turntable" data-brand-sleeve>
    <div class="brand-record" :style="{ rotate: `${spin}deg` }">
      <div class="brand-record-cover"><slot /></div>
    </div>
    <div class="brand-record brand-record-still" aria-hidden="true">
      <div class="brand-record-sheen" />
    </div>
    <svg
      class="brand-tonearm"
      :class="playing ? 'is-down' : ''"
      viewBox="0 0 100 100"
      aria-hidden="true"
    >
      <circle class="brand-tonearm-base" cx="92" cy="10" r="6.5" />
      <g class="brand-tonearm-arm">
        <path d="M92 10L93 58L87.5 69" class="brand-tonearm-edge" />
        <path d="M92 10L93 58L87.5 69" class="brand-tonearm-rod" />
        <rect
          x="83.5"
          y="66"
          width="7"
          height="9"
          rx="1.5"
          transform="rotate(28 87 70.5)"
          class="brand-tonearm-head"
        />
        <circle cx="92" cy="10" r="3.2" class="brand-tonearm-head" />
      </g>
    </svg>
  </div>
  <!-- Now playing's artwork as a sleeve: while music plays, the disc comes
       out of it (or a meter shows how far the song is). -->
  <div v-else class="relative">
    <div
      v-if="direction === 'disco'"
      class="brand-sleeve-disc absolute inset-y-0 left-0 my-auto h-fit w-4/5 transition-transform duration-(--dur-sheet) ease-drawer"
      :class="playing ? 'translate-x-1/4' : 'translate-x-[6%]'"
      aria-hidden="true"
      data-brand-sleeve
    >
      <div class="brand-disc w-full">
        <div class="brand-disc-light" :style="{ rotate: `${turn}deg` }" />
        <div class="brand-disc-hub" />
      </div>
    </div>
    <div
      v-else
      class="absolute inset-y-[8%] right-0 w-[9%] transition-opacity duration-(--dur-slow) ease-out-soft"
      :class="playing ? 'opacity-100' : 'opacity-0'"
      aria-hidden="true"
      data-brand-sleeve
    >
      <div class="flex h-full flex-col-reverse gap-[1.6%]">
        <span
          v-for="n in STEPS"
          :key="n"
          class="flex-1 rounded-[2px]"
          :class="stepColor(n)"
        />
      </div>
    </div>
    <div
      class="relative origin-left transition-transform duration-(--dur-sheet) ease-drawer"
      :class="playing ? 'scale-[0.84]' : 'translate-x-[3%] scale-[0.94]'"
    >
      <slot />
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { direction } from './index'

const props = defineProps({
  playing: { type: Boolean, default: false },
  /** Seconds into the song, and its length. */
  time: { type: Number, default: 0 },
  duration: { type: Number, default: 0 },
})

const STEPS = 18
const PEAK_STEPS = 3
const turn = computed(() => Math.round(props.time * 24))
// 33⅓ turns a minute: 200 degrees a second.
const spin = computed(() => Math.round(props.time * 200))
const lit = computed(() =>
  props.duration
    ? Math.max(1, Math.round((props.time / props.duration) * STEPS))
    : 0
)

function stepColor(step) {
  if (step > lit.value) return 'bg-white/12'
  return step > STEPS - PEAK_STEPS ? 'bg-(--c-peak)' : 'bg-accent'
}
</script>
