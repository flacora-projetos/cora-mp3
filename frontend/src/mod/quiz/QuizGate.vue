<!-- Corá MP3 Revival: opens the taste quiz on an account's first access
     (never answered nor put off), once per browser tab. Renders nothing. -->
<template>
  <span v-if="false" />
</template>

<script setup>
import { watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuth } from '/src/model/auth'
import { getQuiz } from './api'
import { shouldOpenQuiz } from './quiz'

const SHOWN = 'cora-taste-quiz-opened'
const auth = useAuth()
const route = useRoute()
const router = useRouter()

watch(
  () => auth.user.value?.id,
  async (id) => {
    if (!id || sessionStorage.getItem(`${SHOWN}:${id}`)) return
    try {
      const status = await getQuiz()
      if (!shouldOpenQuiz(status, route.name)) return
      sessionStorage.setItem(`${SHOWN}:${id}`, '1')
      router.push({ name: 'TasteQuiz' })
    } catch {
      // The quiz stays reachable from Settings.
    }
  },
  { immediate: true }
)
</script>
