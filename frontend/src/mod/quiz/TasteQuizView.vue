<template>
  <div
    class="mx-auto flex w-full max-w-3xl flex-col gap-6 px-4 pt-6 pb-10 sm:px-6 md:pt-8"
  >
    <header class="flex flex-col gap-3">
      <div class="flex items-center justify-between gap-3">
        <h1 class="text-display text-2xl font-bold">{{ TEXT.pageTitle }}</h1>
        <span v-if="loaded" class="tabular text-[13px] text-muted">
          {{ TEXT.stepOf(index + 1, STEPS.length) }}
        </span>
      </div>
      <p v-if="first && index === 0" class="text-sm text-pretty text-muted">
        {{ TEXT.firstTime }}
      </p>
      <UiProgress :value="loaded ? ((index + 1) / STEPS.length) * 100 : 0" />
    </header>

    <Transition name="reveal" mode="out-in">
      <UiPanelSkeleton
        v-if="!loaded"
        key="loading"
        :count="2"
        :rows="4"
        :label="TEXT.pageTitle"
      />
      <UiEmpty
        v-else-if="failed"
        key="failed"
        icon="alert"
        :title="TEXT.loadFailed"
      />
      <div v-else key="quiz" class="flex flex-col gap-6">
        <Transition name="page" mode="out-in">
          <section :key="step" class="flex flex-col gap-5">
            <div>
              <h2 class="text-display text-lg font-semibold">
                {{ STEP_TEXT[step].title }}
              </h2>
              <p class="mt-1 text-[13px] text-pretty text-muted">
                {{ STEP_TEXT[step].hint }}
              </p>
            </div>

            <!-- 1. Genres -->
            <template v-if="step === 'generos'">
              <div
                v-for="part in sections"
                :key="part.id"
                class="flex flex-col gap-3"
              >
                <h3 class="text-[13px] font-semibold tracking-wide text-muted">
                  {{ TEXT[part.id] }}
                </h3>
                <div class="grid grid-cols-1 gap-2 sm:grid-cols-2">
                  <button
                    v-for="genre in part.genres"
                    :key="genre.id"
                    type="button"
                    class="press transition-press flex items-start gap-3 rounded-panel border p-3 text-left transition-colors duration-(--dur-fast) ease-out-soft"
                    :class="
                      form.genres.includes(genre.id)
                        ? 'border-accent bg-surface-2'
                        : 'border-line-2 bg-surface hover:bg-surface-2'
                    "
                    :aria-pressed="form.genres.includes(genre.id)"
                    @click="form = pickGenre(form, genre.id)"
                  >
                    <span
                      class="mt-0.5 grid size-5 shrink-0 place-items-center rounded-full border transition-colors duration-(--dur-fast) ease-out-soft"
                      :class="
                        form.genres.includes(genre.id)
                          ? 'border-accent bg-accent text-bg'
                          : 'border-line-2'
                      "
                    >
                      <Transition name="swap" mode="out-in">
                        <AppIcon
                          v-if="form.genres.includes(genre.id)"
                          name="check"
                          :size="12"
                          :stroke-width="3"
                        />
                      </Transition>
                    </span>
                    <span class="min-w-0">
                      <span class="block text-sm font-medium">
                        {{ genre.label }}
                      </span>
                      <span class="block text-[12px] text-muted">
                        {{ TEXT.examples }} {{ genre.examples.join(', ') }}
                      </span>
                    </span>
                  </button>
                </div>
              </div>
              <p
                v-if="!canAdvance(step, form)"
                class="text-[13px] text-muted"
                role="status"
              >
                {{ TEXT.needOneGenre }}
              </p>
            </template>

            <!-- 2. Favourite artists -->
            <ArtistPicker
              v-else-if="step === 'artistas'"
              v-model="form.artists"
              :quick-picks="exampleArtists(catalog, form)"
            />

            <!-- 3. Decades -->
            <div
              v-else-if="step === 'epocas'"
              class="flex flex-wrap gap-2"
              role="group"
              :aria-label="STEP_TEXT.epocas.title"
            >
              <button
                v-for="era in catalog.eras"
                :key="era.id"
                type="button"
                :class="chipClass(form.eras.includes(era.id))"
                :aria-pressed="form.eras.includes(era.id)"
                @click="form.eras = toggle(form.eras, era.id)"
              >
                {{ era.label }}
              </button>
            </div>

            <!-- 4. Moods -->
            <div
              v-else-if="step === 'clima'"
              class="flex flex-wrap gap-2"
              role="group"
              :aria-label="STEP_TEXT.clima.title"
            >
              <button
                v-for="mood in catalog.moods"
                :key="mood.id"
                type="button"
                :class="chipClass(form.moods.includes(mood.id))"
                :aria-pressed="form.moods.includes(mood.id)"
                @click="form.moods = toggle(form.moods, mood.id)"
              >
                {{ mood.label }}
              </button>
            </div>

            <!-- 5. What not to hear -->
            <div v-else-if="step === 'evitar'" class="flex flex-col gap-6">
              <div class="flex flex-col gap-2">
                <p class="text-[13px] font-medium">{{ TEXT.avoidGenres }}</p>
                <div class="flex flex-wrap gap-2">
                  <button
                    v-for="genre in catalog.genres"
                    :key="genre.id"
                    type="button"
                    :class="chipClass(form.avoid_genres.includes(genre.id))"
                    :aria-pressed="form.avoid_genres.includes(genre.id)"
                    @click="form = rejectGenre(form, genre.id)"
                  >
                    {{ genre.label }}
                  </button>
                </div>
              </div>
              <ArtistPicker
                v-model="form.avoid_artists"
                :label="TEXT.avoidArtists"
                :chosen-label="TEXT.avoidChosen"
              />
              <div
                class="rounded-panel border border-line-2 bg-surface px-4 py-3"
              >
                <UiSwitch
                  v-model="form.avoid_explicit"
                  :label="TEXT.avoidExplicit"
                />
              </div>
            </div>

            <!-- 6. Weekly discovery -->
            <div
              v-else-if="step === 'descoberta'"
              class="flex flex-col gap-4 rounded-panel border border-line-2 bg-surface p-4"
            >
              <UiSwitch
                v-model="form.auto_enabled"
                :label="TEXT.autoLabel"
                :description="TEXT.autoHint"
              />
              <UiInput
                v-model.number="form.weekly_limit"
                type="number"
                inputmode="numeric"
                :min="MIN_LIMIT"
                :max="MAX_LIMIT"
                :label="TEXT.limitLabel"
                :hint="TEXT.limitHint"
                @change="form.weekly_limit = clampLimit(form.weekly_limit)"
              />
            </div>
          </section>
        </Transition>

        <footer
          class="flex flex-wrap items-center justify-between gap-3 border-t border-line pt-4"
        >
          <UiButton
            v-if="index > 0"
            variant="ghost"
            icon="chevron-left"
            @click="go(-1)"
          >
            {{ TEXT.back }}
          </UiButton>
          <UiButton v-else variant="ghost" :loading="postponing" @click="later">
            {{ TEXT.later }}
          </UiButton>
          <UiButton
            v-if="index < STEPS.length - 1"
            variant="primary"
            icon-right="chevron-right"
            :disabled="!canAdvance(step, form)"
            @click="go(1)"
          >
            {{ TEXT.next }}
          </UiButton>
          <UiButton
            v-else
            variant="primary"
            icon="check"
            :loading="saving"
            @click="finish"
          >
            {{ TEXT.finish }}
          </UiButton>
        </footer>
      </div>
    </Transition>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import AppIcon from '/src/components/ui/AppIcon.vue'
import UiButton from '/src/components/ui/UiButton.vue'
import UiEmpty from '/src/components/ui/UiEmpty.vue'
import UiInput from '/src/components/ui/UiInput.vue'
import UiPanelSkeleton from '/src/components/ui/UiPanelSkeleton.vue'
import UiProgress from '/src/components/ui/UiProgress.vue'
import UiSwitch from '/src/components/ui/UiSwitch.vue'
import { useUi } from '/src/model/ui'
import ArtistPicker from './ArtistPicker.vue'
import { answerLater, getQuiz, saveQuiz } from './api'
import {
  MAX_LIMIT,
  MIN_LIMIT,
  STEPS,
  canAdvance,
  clampLimit,
  exampleArtists,
  formFrom,
  genreSections,
  payloadFrom,
  pickGenre,
  rejectGenre,
  toggle,
} from './quiz'
import { STEP_TEXT, TEXT } from './texts'

const router = useRouter()
const ui = useUi()

const loaded = ref(false)
const failed = ref(false)
const first = ref(false)
const catalog = ref({ genres: [], eras: [], moods: [] })
const form = ref(formFrom(null))
const index = ref(0)
const saving = ref(false)
const postponing = ref(false)

const step = computed(() => STEPS[index.value])
const sections = computed(() => genreSections(catalog.value))

function chipClass(active) {
  return [
    'press transition-press inline-flex h-9 items-center rounded-full px-4 text-[13px] font-medium transition-colors duration-(--dur-fast) ease-out-soft',
    active ? 'bg-fg text-bg' : 'bg-surface-2 text-fg-3 hover:bg-raised',
  ]
}

function go(delta) {
  index.value = Math.min(STEPS.length - 1, Math.max(0, index.value + delta))
}

async function later() {
  postponing.value = true
  try {
    await answerLater()
  } catch {
    // Not saved: the quiz opens again next time, nothing else changes.
  } finally {
    postponing.value = false
  }
  router.push({ name: 'Home' })
}

async function finish() {
  saving.value = true
  try {
    await saveQuiz(payloadFrom(form.value))
    ui.toast(TEXT.saved, { kind: 'success' })
    router.push({ name: 'TasteSuggestions' })
  } catch {
    ui.toast(TEXT.saveFailed, { kind: 'error' })
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  try {
    const status = await getQuiz()
    catalog.value = status.catalog || catalog.value
    first.value = !status.answered_at
    form.value = formFrom(status)
  } catch {
    failed.value = true
  } finally {
    loaded.value = true
  }
})
</script>
