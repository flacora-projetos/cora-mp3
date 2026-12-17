<template>
  <!-- The mark is our own constant (brand/directions.js), never input. -->
  <svg
    :width="size"
    :height="size"
    viewBox="0 0 64 64"
    class="shrink-0"
    role="img"
    :aria-label="BRAND_NAME"
    v-html="mark"
  />
</template>

<script setup>
import { BRAND_NAME, direction } from '/src/brand'
import { markSvg } from '/src/brand/directions'

defineProps({ size: { type: Number, default: 28 } })

const mark = markSvg(direction, {
  accent: 'var(--c-accent)',
  ink: 'var(--c-text)',
  ground: 'var(--c-bg)',
  peak: 'var(--c-peak)',
})
</script>
