<template>
  <div class="flex flex-col gap-3">
    <UiInput
      v-model="query"
      icon="search"
      :label="label"
      :placeholder="TEXT.searchPlaceholder"
    />

    <Transition name="reveal" mode="out-in">
      <UiSkeletonRows
        v-if="searching"
        key="searching"
        :count="3"
        cover="size-9"
        round
        :lines="1"
        row-class="h-12 px-3"
        :label="TEXT.searching"
      />
      <ul
        v-else-if="results.length"
        key="results"
        class="flex flex-col divide-y divide-line rounded-panel border border-line-2 bg-surface"
      >
        <li v-for="artist in results" :key="artist.name">
          <button
            type="button"
            class="press transition-press flex h-12 w-full items-center gap-3 px-3 text-left text-sm transition-colors duration-(--dur-fast) ease-out-soft hover:bg-surface-2 disabled:opacity-50"
            :disabled="hasArtist(modelValue, artist.name)"
            :aria-label="TEXT.add(artist.name)"
            @click="add(artist)"
          >
            <img
              v-if="artist.image_url"
              :src="artist.image_url"
              alt=""
              loading="lazy"
              decoding="async"
              class="size-9 shrink-0 rounded-full object-cover"
            />
            <span
              v-else
              class="grid size-9 shrink-0 place-items-center rounded-full bg-surface-2 text-muted"
            >
              <AppIcon name="user" :size="16" />
            </span>
            <span class="min-w-0 flex-1 truncate">{{ artist.name }}</span>
            <AppIcon
              :name="hasArtist(modelValue, artist.name) ? 'check' : 'plus'"
              :size="16"
              class="text-muted"
            />
          </button>
        </li>
      </ul>
      <p v-else-if="message" key="message" class="text-[13px] text-muted">
        {{ message }}
      </p>
    </Transition>

    <div v-if="quickPicks.length" class="flex flex-col gap-2">
      <p class="text-[13px] text-muted">{{ TEXT.fromGenres }}</p>
      <div class="flex flex-wrap gap-2">
        <button
          v-for="name in quickPicks"
          :key="name"
          type="button"
          class="press transition-press inline-flex h-8 items-center gap-1.5 rounded-full bg-surface-2 px-3 text-[13px] text-fg-3 transition-colors duration-(--dur-fast) ease-out-soft hover:bg-raised"
          :aria-label="TEXT.add(name)"
          @click="add({ name })"
        >
          <AppIcon name="plus" :size="14" />
          {{ name }}
        </button>
      </div>
    </div>

    <div class="flex flex-col gap-2">
      <p class="text-[13px] font-medium">{{ chosenLabel }}</p>
      <p v-if="!modelValue.length" class="text-[13px] text-muted">
        {{ TEXT.noArtistsYet }}
      </p>
      <TransitionGroup
        v-else
        name="list"
        tag="div"
        class="flex flex-wrap gap-2"
      >
        <button
          v-for="artist in modelValue"
          :key="artist.name"
          type="button"
          class="press transition-press inline-flex h-8 items-center gap-1.5 rounded-full bg-fg px-3 text-[13px] font-medium text-bg"
          :aria-label="TEXT.remove(artist.name)"
          @click="remove(artist.name)"
        >
          {{ artist.name }}
          <AppIcon name="x" :size="14" />
        </button>
      </TransitionGroup>
    </div>
  </div>
</template>

<script setup>
import { onUnmounted, ref, watch } from 'vue'
import AppIcon from '/src/components/ui/AppIcon.vue'
import UiInput from '/src/components/ui/UiInput.vue'
import UiSkeletonRows from '/src/components/ui/UiSkeletonRows.vue'
import { searchArtists } from './api'
import { addArtist, hasArtist, removeArtist } from './quiz'
import { TEXT } from './texts'

const props = defineProps({
  modelValue: { type: Array, required: true },
  label: { type: String, default: TEXT.searchArtist },
  chosenLabel: { type: String, default: TEXT.yourArtists },
  // Names offered as one-tap picks (examples of the picked genres).
  quickPicks: { type: Array, default: () => [] },
})
const emit = defineEmits(['update:modelValue'])

const query = ref('')
const results = ref([])
const searching = ref(false)
const message = ref('')
let timer = null
let controller = null

function add(artist) {
  emit('update:modelValue', addArtist(props.modelValue, artist))
}

function remove(name) {
  emit('update:modelValue', removeArtist(props.modelValue, name))
}

async function search(text) {
  controller?.abort()
  controller = new AbortController()
  const { signal } = controller
  searching.value = true
  message.value = ''
  try {
    const found = await searchArtists(text, { signal })
    if (signal.aborted) return
    results.value = Array.isArray(found) ? found : []
    if (!results.value.length) message.value = TEXT.noArtistFound
  } catch (error) {
    if (signal.aborted) return
    results.value = []
    message.value = TEXT.searchFailed
  } finally {
    if (!signal.aborted) searching.value = false
  }
}

watch(query, (text) => {
  clearTimeout(timer)
  const value = text.trim()
  if (value.length < 2) {
    controller?.abort()
    searching.value = false
    results.value = []
    message.value = ''
    return
  }
  timer = setTimeout(() => search(value), 300)
})

onUnmounted(() => {
  clearTimeout(timer)
  controller?.abort()
})
</script>
