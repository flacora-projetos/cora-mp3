<template>
  <div
    class="mx-auto flex max-w-[1280px] flex-col gap-6 px-4 pt-6 pb-10 sm:px-6 md:pt-8 lg:px-10"
  >
    <PageHeader
      :title="TEXT.suggestionsTitle"
      :subtitle="TEXT.suggestionsSubtitle"
    >
      <UiButton variant="ghost" icon="pencil" :to="{ name: 'TasteQuiz' }">
        {{ TEXT.redoQuiz }}
      </UiButton>
      <UiButton
        v-if="answered"
        variant="ghost"
        icon="refresh"
        :loading="loading && loaded"
        @click="load(true)"
      >
        <span class="max-sm:sr-only">{{ TEXT.refresh }}</span>
      </UiButton>
      <UiButton
        v-if="answered"
        variant="primary"
        icon="download"
        :loading="running"
        @click="run"
      >
        {{ TEXT.runNow }}
      </UiButton>
    </PageHeader>

    <Transition name="reveal" mode="out-in">
      <div v-if="!loaded" key="loading" class="flex flex-col gap-6">
        <div class="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
          <UiSkeleton v-for="n in 8" :key="n" class="h-16 rounded-panel" />
        </div>
        <UiSkeletonRows :count="8" action :label="TEXT.songsTitle" />
      </div>

      <UiEmpty
        v-else-if="!answered"
        key="no-quiz"
        icon="sparkle"
        :title="TEXT.noQuiz"
        :body="TEXT.noQuizHint"
      />

      <div v-else key="content" class="flex flex-col gap-8">
        <p
          v-if="data.partial"
          class="rounded-panel border border-line-2 bg-surface px-4 py-3 text-[13px] text-muted"
          role="status"
        >
          {{ TEXT.partial }}
        </p>

        <section v-if="data.artists.length" class="flex flex-col gap-3">
          <h2 class="text-display text-lg font-semibold">
            {{ TEXT.artistsTitle }}
          </h2>
          <ul class="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
            <li
              v-for="artist in data.artists"
              :key="artist.name"
              class="flex min-w-0 flex-col gap-0.5 rounded-panel border border-line-2 bg-surface px-4 py-3"
            >
              <span class="truncate text-sm font-medium">
                {{ artist.name }}
              </span>
              <span class="truncate text-[12px] text-muted">
                {{ reason(artist) }}
              </span>
            </li>
          </ul>
        </section>

        <section class="flex flex-col gap-3">
          <h2 class="text-display text-lg font-semibold">
            {{ TEXT.songsTitle }}
          </h2>
          <UiEmpty
            v-if="!data.songs.length"
            icon="music"
            :title="TEXT.noSongs"
            :body="TEXT.noSongsHint"
          />
          <ul
            v-else
            class="flex flex-col divide-y divide-line rounded-panel border border-line-2 bg-surface"
          >
            <li
              v-for="song in data.songs"
              :key="song.key"
              class="flex h-16 items-center gap-3 px-3"
            >
              <CoverArt
                :src="song.cover_url"
                :alt="song.album_name || song.name"
                :name="song.name"
                :icon-size="18"
                :letter-size="18"
                class="size-11 shrink-0"
              />
              <div class="min-w-0 flex-1">
                <p class="truncate text-sm font-medium">{{ song.name }}</p>
                <p class="truncate text-[12px] text-muted">
                  {{ (song.artists || []).join(', ') }}
                  <span v-if="song.year"> · {{ song.year }}</span>
                </p>
              </div>
            </li>
          </ul>
        </section>
      </div>
    </Transition>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import CoverArt from '/src/components/ui/CoverArt.vue'
import PageHeader from '/src/components/library/PageHeader.vue'
import UiButton from '/src/components/ui/UiButton.vue'
import UiEmpty from '/src/components/ui/UiEmpty.vue'
import UiSkeleton from '/src/components/ui/UiSkeleton.vue'
import UiSkeletonRows from '/src/components/ui/UiSkeletonRows.vue'
import { useUi } from '/src/model/ui'
import { getQuiz, getSuggestions, runNow } from './api'
import { runMessage } from './quiz'
import { TEXT } from './texts'

const ui = useUi()
const loaded = ref(false)
const loading = ref(false)
const running = ref(false)
const answered = ref(false)
const data = ref({ artists: [], songs: [], partial: false })

function reason(artist) {
  if (artist.kind === 'favourite') return TEXT.favourite
  if (artist.because?.length) return TEXT.because(artist.because)
  return TEXT.genre
}

async function load(refresh = false) {
  loading.value = true
  try {
    if (!loaded.value) {
      const status = await getQuiz()
      answered.value = Boolean(status.answered_at)
    }
    if (answered.value) {
      const found = await getSuggestions(refresh)
      data.value = {
        artists: found.artists || [],
        songs: found.songs || [],
        partial: Boolean(found.partial),
      }
    }
  } catch {
    ui.toast(TEXT.loadFailed, { kind: 'error' })
  } finally {
    loading.value = false
    loaded.value = true
  }
}

async function run() {
  running.value = true
  try {
    const result = await runNow()
    ui.toast(runMessage(result), {
      kind: result.queued ? 'success' : 'info',
    })
    if (result.queued) await load(false)
  } catch {
    ui.toast(TEXT.saveFailed, { kind: 'error' })
  } finally {
    running.value = false
  }
}

onMounted(() => load(false))
</script>
