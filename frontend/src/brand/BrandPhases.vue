<template>
  <!-- The radiogram's tuning dial, on Home: drag the needle through the
       years and the whole app changes phase. Vitrola only. -->
  <div
    v-if="direction === 'vitrola'"
    class="relative flex flex-col gap-4 border-t border-line-2 pt-5 sm:flex-row sm:items-end sm:gap-8"
    data-brand-phases
  >
    <div class="min-w-0 flex-1">
      <div class="mb-2 flex items-baseline justify-between gap-3">
        <p class="text-xs font-semibold tracking-[0.14em] text-faint uppercase">
          Fase
        </p>
        <Transition name="text-swap" mode="out-in">
          <p :key="current.id" class="flex items-baseline gap-2 text-right">
            <span class="text-display text-lg font-bold text-fg">
              {{ current.name }}
            </span>
            <span class="text-[13px] text-muted tabular">
              {{ current.years }}
            </span>
          </p>
        </Transition>
      </div>

      <div
        class="brand-dial relative h-[4.5rem] rounded-[12px] border border-line-3"
      >
        <div class="absolute inset-y-0 right-4 left-4" aria-hidden="true">
          <!-- What each phase looks like, in a strip under the years. -->
          <div class="brand-dial-strip absolute inset-x-0 bottom-3 h-1.5" />
          <span
            v-for="year in YEARS"
            :key="year"
            class="absolute top-2 flex -translate-x-1/2 flex-col items-center gap-1"
            :style="{ left: `${((year - 63) / 6) * 100}%` }"
          >
            <span
              class="text-[11px] font-semibold tabular"
              :class="year % 2 ? 'text-fg-2' : 'text-faint'"
              >{{ year }}</span
            >
            <span
              class="w-px"
              :class="year % 2 ? 'h-3 bg-muted' : 'h-2 bg-line-3'"
            />
          </span>
          <!-- The needle glides between stops (a transform). -->
          <div
            class="absolute inset-0 transition-transform duration-(--dur-slow) ease-out-soft"
            :style="{ translate: `${(index / 3) * 100}% 0` }"
          >
            <span class="brand-dial-needle absolute top-6 bottom-1.5 left-0" />
          </div>
        </div>
        <input
          type="range"
          min="0"
          max="3"
          step="1"
          :value="index"
          class="absolute inset-0 h-full w-full cursor-pointer opacity-0"
          aria-label="Fase do visual"
          :aria-valuetext="`${current.name}, ${current.years}`"
          @input="choosePhase(PHASES[Number($event.target.value)].id)"
        />
      </div>
    </div>

    <UiSwitch
      v-model="followMusic"
      label="Seguir a música"
      description="A fase muda com o ano da faixa tocando."
      class="sm:w-60"
    />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import UiSwitch from '/src/components/ui/UiSwitch.vue'
import { direction } from './index'
import { PHASES, choosePhase, followMusic, phase } from './phase'

const YEARS = [63, 64, 65, 66, 67, 68, 69]

const index = computed(() =>
  Math.max(
    0,
    PHASES.findIndex((p) => p.id === phase.value)
  )
)
const current = computed(() => PHASES[index.value])
</script>
