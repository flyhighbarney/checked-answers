<script setup lang="ts">
import { computed, nextTick, ref } from 'vue'
import {
  errorText, listDecisions, reviewAnswer,
  type AnswerResponse, type Decision, type ReviewRequest,
} from '../api'
import { allFound, formatDate, reasonText, stateLabel } from '../text'
import AnswerText from './AnswerText.vue'
import PassageList from './PassageList.vue'

const props = defineProps<{ answer: AnswerResponse }>()
const emit = defineEmits<{ updated: [answer: AnswerResponse] }>()

const id = computed(() => `a${props.answer.id}`)
const notSure = computed(() => props.answer.status === 'not_sure')

const correcting = ref(false)
const correction = ref('')
const note = ref('')
const sending = ref(false)
const message = ref('')
const error = ref('')
const missing = ref(false)
const box = ref<HTMLTextAreaElement>()

const decisions = ref<Decision[] | null>(null)
const loadingHistory = ref(false)
const historyError = ref('')

async function openCorrection() {
  correcting.value = true
  await nextTick()
  box.value?.focus()
}

async function send(body: ReviewRequest) {
  sending.value = true
  error.value = ''
  message.value = 'Saving…'
  try {
    const updated = await reviewAnswer(props.answer.id, {
      ...body,
      note: note.value.trim() || null,
    })
    emit('updated', updated)
    message.value = 'Decision saved.'
    correcting.value = false
    correction.value = ''
    note.value = ''
    if (decisions.value) await loadHistory()
  } catch (e) {
    message.value = ''
    error.value = errorText(e)
  } finally {
    sending.value = false
  }
}

function saveCorrection() {
  const text = correction.value.trim()
  missing.value = !text
  if (!text) {
    box.value?.focus()
    return
  }
  send({ decision: 'corrected', corrected_answer: text })
}

async function loadHistory() {
  loadingHistory.value = true
  historyError.value = ''
  try {
    decisions.value = await listDecisions(props.answer.id)
  } catch (e) {
    historyError.value = errorText(e)
  } finally {
    loadingHistory.value = false
  }
}

function decisionLabel(d: Decision) {
  if (d.decision === 'approved') return notSure.value ? 'Approved: saying not sure was right' : 'Approved'
  return d.decision === 'corrected' ? 'Corrected' : d.decision
}
</script>

<template>
  <article class="card review-item" :aria-labelledby="`${id}-q`">
    <p class="meta">
      No. {{ answer.id }} · {{ formatDate(answer.created_at) }} · prompt {{ answer.prompt_version }} · {{ answer.model }}
    </p>
    <h2 :id="`${id}-q`">{{ answer.question }}</h2>
    <p><span class="tag" :class="answer.review_state">{{ stateLabel(answer) }}</span></p>

    <template v-if="notSure">
      <div class="unsure">
        <p><strong>I'm not sure.</strong> {{ reasonText(answer.reason) }}</p>
      </div>
    </template>
    <template v-else>
      <h3>The model's answer</h3>
      <AnswerText :text="answer.answer" :found-count="answer.found.length" :id-prefix="`${id}-source`" />
    </template>

    <details>
      <summary>Passages found ({{ answer.found.length }})</summary>
      <PassageList v-if="answer.found.length" :items="allFound(answer)" :id-prefix="`${id}-source`" />
      <p v-else class="empty">Search found no passages.</p>
    </details>

    <div class="actions">
      <label :for="`${id}-note`">Note (optional)</label>
      <input :id="`${id}-note`" v-model="note" type="text" maxlength="500" autocomplete="off" />

      <div class="buttons">
        <button type="button" class="primary approve" :disabled="sending" @click="send({ decision: 'approved' })">
          {{ notSure ? 'Approve: saying not sure was right' : 'Approve' }}
        </button>
        <button
          v-if="!correcting"
          type="button"
          class="correct"
          :disabled="sending"
          @click="openCorrection"
        >Correct</button>
      </div>

      <form v-if="correcting" novalidate @submit.prevent="saveCorrection">
        <label :for="`${id}-fix`">Corrected answer (required)</label>
        <textarea
          :id="`${id}-fix`"
          ref="box"
          v-model="correction"
          rows="4"
          maxlength="4000"
          required
          :aria-invalid="missing ? 'true' : undefined"
          :aria-describedby="`${id}-fix-error`"
          @input="missing = false"
        />
        <p :id="`${id}-fix-error`" class="error-text" aria-live="polite">
          {{ missing ? 'Write the corrected answer before saving.' : '' }}
        </p>
        <div class="buttons">
          <button type="submit" class="primary" :disabled="sending">Save correction</button>
          <button type="button" :disabled="sending" @click="correcting = false; missing = false">Cancel</button>
        </div>
      </form>

      <p role="status" aria-live="polite" class="meta">{{ message }}</p>
      <p v-if="error" class="error" role="alert">{{ error }}</p>
    </div>

    <div class="history">
      <button type="button" class="link show-history" :disabled="loadingHistory" @click="loadHistory">
        {{ decisions ? 'Refresh past decisions' : 'Show past decisions' }}
      </button>
      <p role="status" aria-live="polite" class="meta">{{ loadingHistory ? 'Loading decisions…' : '' }}</p>
      <p v-if="historyError" class="error" role="alert">{{ historyError }}</p>
      <template v-if="decisions">
        <p v-if="!decisions.length" class="empty">No decisions yet.</p>
        <ol v-else class="decisions">
          <li v-for="d in decisions" :key="d.id">
            <p><strong>{{ decisionLabel(d) }}</strong> <span class="meta">{{ formatDate(d.created_at) }}</span></p>
            <p v-if="d.corrected_answer" class="answer-text">{{ d.corrected_answer }}</p>
            <p v-if="d.note" class="meta">Note: {{ d.note }}</p>
          </li>
        </ol>
      </template>
    </div>
  </article>
</template>
