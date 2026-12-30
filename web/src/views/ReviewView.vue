<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { errorText, listAnswers, type AnswerResponse } from '../api'
import ReviewItem from '../components/ReviewItem.vue'

const LIMIT = 50
const waitingOnly = ref(true)
const answers = ref<AnswerResponse[]>([])
const loading = ref(false)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  answers.value = []
  try {
    answers.value = await listAnswers(waitingOnly.value, LIMIT)
  } catch (e) {
    error.value = errorText(e)
  } finally {
    loading.value = false
  }
}

function filter(waiting: boolean) {
  waitingOnly.value = waiting
  load()
}

// A reviewed answer stays on screen until the list is loaded again.
function replace(updated: AnswerResponse) {
  answers.value = answers.value.map((a) => (a.id === updated.id ? updated : a))
}

onMounted(load)
</script>

<template>
  <h1>Review</h1>
  <p class="lead">A person checks answers here. Every decision is kept.</p>

  <div class="buttons filters" role="group" aria-label="Which answers to show">
    <button type="button" :aria-pressed="waitingOnly" :disabled="loading" @click="filter(true)">Waiting</button>
    <button type="button" :aria-pressed="!waitingOnly" :disabled="loading" @click="filter(false)">All</button>
  </div>

  <p role="status" aria-live="polite" class="meta">
    {{ loading ? 'Loading answers…' : error ? '' : `${answers.length} shown, newest first.` }}
    <template v-if="!loading && answers.length === LIMIT">Only the newest {{ LIMIT }} are listed.</template>
  </p>

  <div v-if="error" class="error" role="alert">
    <p>{{ error }}</p>
    <button type="button" @click="load">Try again</button>
  </div>
  <p v-else-if="!loading && !answers.length" class="empty">
    {{ waitingOnly ? 'Nothing is waiting for review.' : 'No answers yet. Ask a question first.' }}
  </p>

  <ReviewItem v-for="answer in answers" :key="answer.id" :answer="answer" @updated="replace" />
</template>
