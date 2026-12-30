<script setup lang="ts">
import { computed, onBeforeUnmount, ref } from 'vue'
import { askQuestion, errorText, type AnswerResponse, type PromptVersion } from '../api'
import AnswerText from '../components/AnswerText.vue'
import PassageList from '../components/PassageList.vue'
import { allFound, citedSources, reasonText } from '../text'

const examples = [
  'How many hours of sleep does an adult need?',
  'How can I sleep better at night?',
  'Does caffeine affect sleep?',
  'What is sleep apnea?',
]

const question = ref('')
const prompt = ref<PromptVersion>('A')
const sending = ref(false)
const seconds = ref(0)
const error = ref('')
const invalid = ref('')
const result = ref<AnswerResponse | null>(null)
let timer: ReturnType<typeof setInterval> | undefined

const cited = computed(() => (result.value ? citedSources(result.value) : []))
const closest = computed(() => (result.value ? allFound(result.value) : []))

const status = computed(() => {
  if (sending.value) return 'Looking for an answer. A local model can take up to a minute.'
  if (!result.value) return ''
  return result.value.status === 'answered' ? 'Answer ready.' : 'I am not sure. Details are shown below.'
})

async function submit() {
  if (sending.value) return
  const q = question.value.trim()
  invalid.value = q.length < 3 || q.length > 300 ? 'Write a question of 3 to 300 characters.' : ''
  if (invalid.value) return
  sending.value = true
  error.value = ''
  result.value = null
  seconds.value = 0
  timer = setInterval(() => seconds.value++, 1000)
  try {
    result.value = await askQuestion({ question: q, prompt_version: prompt.value })
  } catch (e) {
    error.value = errorText(e)
  } finally {
    clearInterval(timer)
    sending.value = false
  }
}

function useExample(text: string) {
  question.value = text
  invalid.value = ''
}

onBeforeUnmount(() => clearInterval(timer))
</script>

<template>
  <h1>Ask a question</h1>
  <p class="lead">Answers come only from a small set of public pages on sleep and health, with the passages shown.</p>

  <form class="card" novalidate @submit.prevent="submit">
    <label for="question">Your question</label>
    <textarea
      id="question"
      v-model="question"
      rows="3"
      maxlength="300"
      :aria-invalid="invalid ? 'true' : undefined"
      aria-describedby="question-help question-error"
      @input="invalid = ''"
      @keydown.enter.exact.prevent="submit"
    />
    <p id="question-help" class="meta">3 to 300 characters. {{ question.length }}/300</p>
    <p id="question-error" class="error-text" aria-live="polite">{{ invalid }}</p>

    <fieldset class="choice">
      <legend>Prompt (for comparing two wordings)</legend>
      <label><input v-model="prompt" type="radio" name="prompt" value="A" /> A</label>
      <label><input v-model="prompt" type="radio" name="prompt" value="B" /> B</label>
    </fieldset>

    <button type="submit" class="primary" :disabled="sending">{{ sending ? 'Working…' : 'Ask' }}</button>

    <div class="examples">
      <p id="examples-label" class="meta">Example questions</p>
      <ul aria-labelledby="examples-label">
        <li v-for="text in examples" :key="text">
          <button type="button" class="example" :disabled="sending" @click="useExample(text)">{{ text }}</button>
        </li>
      </ul>
    </div>
  </form>

  <p role="status" aria-live="polite" :class="sending ? 'loading' : 'sr-only'">{{ status }}</p>
  <p v-if="sending" class="meta" aria-hidden="true">{{ seconds }} seconds so far</p>

  <div v-if="error" class="error" role="alert">
    <p>{{ error }}</p>
    <button type="button" @click="submit">Try again</button>
  </div>

  <article v-if="result" class="result">
    <p class="meta">You asked</p>
    <p class="asked">{{ result.question }}</p>

    <template v-if="result.status === 'answered'">
      <h2>Answer</h2>
      <AnswerText :text="result.answer" :found-count="result.found.length" id-prefix="ask-source" />
      <p class="meta">Written by {{ result.model }} with prompt {{ result.prompt_version }}. Check the sources.</p>
      <h2>Sources</h2>
      <PassageList v-if="cited.length" :items="cited" id-prefix="ask-source" />
      <p v-else class="empty">No sources were returned.</p>
    </template>

    <template v-else>
      <section class="unsure" aria-labelledby="unsure-title">
        <h2 id="unsure-title">I'm not sure</h2>
        <p>{{ reasonText(result.reason) }}</p>
        <p>This question was saved for a person to review. See the <a href="#/review">review page</a>.</p>
      </section>
      <h2>Closest passages found</h2>
      <PassageList v-if="closest.length" :items="closest" id-prefix="ask-source" />
      <p v-else class="empty">Search found no passages.</p>
    </template>
  </article>
</template>
