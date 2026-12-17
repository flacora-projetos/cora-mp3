<template>
  <SettingGroup :title="TEXT.settingsTitle" :description="TEXT.settingsHint">
    <Transition name="reveal" mode="out-in">
      <div v-if="!loaded" key="loading" class="flex flex-col gap-3 p-4">
        <UiSkeleton class="h-5 w-48" />
        <UiSkeleton class="h-5 w-72" />
      </div>
      <div v-else key="content" class="flex flex-col divide-y divide-line">
        <SettingRow
          :label="
            status.answered_at
              ? TEXT.answeredOn(shortDate(status.answered_at))
              : TEXT.notAnswered
          "
        >
          <div class="flex flex-wrap gap-2">
            <UiButton
              v-if="status.answered_at"
              size="sm"
              variant="ghost"
              icon="sparkle"
              :to="{ name: 'TasteSuggestions' }"
            >
              {{ TEXT.seeSuggestions }}
            </UiButton>
            <UiButton
              size="sm"
              :variant="status.answered_at ? 'secondary' : 'primary'"
              icon="pencil"
              :to="{ name: 'TasteQuiz' }"
            >
              {{ status.answered_at ? TEXT.redoQuiz : TEXT.answer }}
            </UiButton>
          </div>
        </SettingRow>
        <SettingRow
          :label="TEXT.autoLabel"
          :description="
            status.answered_at
              ? TEXT.thisWeek(status.queued_this_week, status.weekly_limit)
              : TEXT.autoHint
          "
        >
          <UiSwitch
            :model-value="status.auto_enabled"
            :aria-label="TEXT.autoLabel"
            @update:model-value="save({ auto_enabled: $event })"
          />
        </SettingRow>
        <SettingRow
          :label="TEXT.limitLabel"
          :description="TEXT.limitHintSettings"
        >
          <UiInput
            :model-value="status.weekly_limit"
            type="number"
            inputmode="numeric"
            class="w-24"
            :min="MIN_LIMIT"
            :max="MAX_LIMIT"
            :aria-label="TEXT.limitLabel"
            @change="save({ weekly_limit: clampLimit($event) })"
          />
        </SettingRow>
      </div>
    </Transition>
  </SettingGroup>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import SettingGroup from '/src/components/settings/SettingGroup.vue'
import SettingRow from '/src/components/settings/SettingRow.vue'
import UiButton from '/src/components/ui/UiButton.vue'
import UiInput from '/src/components/ui/UiInput.vue'
import UiSkeleton from '/src/components/ui/UiSkeleton.vue'
import UiSwitch from '/src/components/ui/UiSwitch.vue'
import { useUi } from '/src/model/ui'
import { getQuiz, setDiscovery } from './api'
import { MAX_LIMIT, MIN_LIMIT, clampLimit, shortDate } from './quiz'
import { TEXT } from './texts'

const ui = useUi()
const loaded = ref(false)
const status = ref({
  answered_at: '',
  auto_enabled: false,
  weekly_limit: 50,
  queued_this_week: 0,
})

async function save(change) {
  const before = { ...status.value }
  status.value = { ...status.value, ...change }
  try {
    const saved = await setDiscovery(change)
    status.value = { ...status.value, ...saved }
    ui.toast(TEXT.optionSaved, { kind: 'success' })
  } catch {
    status.value = before
    ui.toast(TEXT.saveFailed, { kind: 'error' })
  }
}

onMounted(async () => {
  try {
    status.value = { ...status.value, ...(await getQuiz()) }
  } catch {
    // Shown as never answered; the quiz page says what went wrong.
  } finally {
    loaded.value = true
  }
})
</script>
