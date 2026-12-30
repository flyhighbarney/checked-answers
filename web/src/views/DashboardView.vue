<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { errorText, getDashboard, type Dashboard, type SearchMethodResult } from '../api'
import Bars from '../components/Bars.vue'
import { percent } from '../text'

const data = ref<Dashboard | null>(null)
const loading = ref(false)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    data.value = await getDashboard()
  } catch (e) {
    error.value = errorText(e)
  } finally {
    loading.value = false
  }
}
onMounted(load)

const tiles = computed(() => {
  const d = data.value
  if (!d) return []
  return [
    ['Answers in total', d.answers_total],
    ['Answered', d.answered],
    ['Not sure', d.not_sure],
    ['Waiting for review', d.waiting_review],
    ['Approved', d.approved],
    ['Corrected', d.corrected],
  ] as const
})

const METHODS: Record<string, string> = { meaning: 'Meaning', keyword: 'Keyword' }
const metrics: { title: string; key: 'hit_at_1' | 'hit_at_5' | 'mrr'; help: string }[] = [
  { title: 'Hit in top 1', key: 'hit_at_1', help: 'Share of test questions where the first result was an expected passage.' },
  { title: 'Hit in top 5', key: 'hit_at_5', help: 'Share where an expected passage was in the first five results.' },
  { title: 'MRR', key: 'mrr', help: 'Mean reciprocal rank, from 0 to 1. Higher means expected passages come earlier.' },
]

const searchRows = (key: 'hit_at_1' | 'hit_at_5' | 'mrr') =>
  (data.value?.search_results ?? []).map((r: SearchMethodResult) => ({
    label: METHODS[r.name] ?? r.name,
    value: r[key],
    text: key === 'mrr' ? r[key].toFixed(2) : percent(r[key]),
  }))

const promptRows = computed(() =>
  (data.value?.prompt_results ?? []).map((r) => ({
    label: `Prompt ${r.prompt_version}`,
    value: r.right_rate,
    text: `${percent(r.right_rate)} right`,
  })),
)
</script>

<template>
  <h1>Dashboard</h1>
  <p class="lead">The counts are live. The evaluation numbers come from a saved run on a small test set.</p>

  <p role="status" aria-live="polite" class="meta">{{ loading ? 'Loading the dashboard…' : '' }}</p>
  <div v-if="error" class="error" role="alert">
    <p>{{ error }}</p>
    <button type="button" :disabled="loading" @click="load">Try again</button>
  </div>

  <template v-if="data">
    <section aria-labelledby="live-title">
      <h2 id="live-title">Live counts</h2>
      <p v-if="!data.answers_total" class="empty">No questions have been asked yet.</p>
      <dl class="tiles">
        <div v-for="[label, value] in tiles" :key="label" class="tile">
          <dt>{{ label }}</dt>
          <dd>{{ value }}</dd>
        </div>
      </dl>
      <div class="card rate">
        <h3>Approved rate</h3>
        <p v-if="data.approved_rate === null" class="big">No reviews yet</p>
        <template v-else>
          <p class="big">{{ percent(data.approved_rate) }}</p>
          <p class="meta">Approved answers out of those approved or corrected.</p>
        </template>
      </div>
    </section>

    <section aria-labelledby="search-title">
      <h2 id="search-title">Search: meaning and keyword</h2>
      <p class="meta">Saved evaluation run on a small test set.</p>
      <p v-if="!data.search_results.length" class="empty">Not measured yet.</p>
      <div v-else class="metrics">
        <div v-for="metric in metrics" :key="metric.key" class="card">
          <h3>{{ metric.title }}</h3>
          <p class="meta">{{ metric.help }}</p>
          <Bars :rows="searchRows(metric.key)" />
        </div>
      </div>
    </section>

    <section aria-labelledby="prompt-title">
      <h2 id="prompt-title">Prompt A and prompt B</h2>
      <p class="meta">Saved evaluation run on a small test set. "Right" means a correct answer, or saying "not sure" when the pages do not hold the answer.</p>
      <p v-if="!data.prompt_results.length" class="empty">Not measured yet.</p>
      <div v-else class="card">
        <Bars :rows="promptRows" />
        <ul class="prompt-counts">
          <li v-for="r in data.prompt_results" :key="r.prompt_version">
            Prompt {{ r.prompt_version }}: {{ r.questions }} questions, {{ r.answered }} answered,
            {{ r.right }} judged right.
          </li>
        </ul>
      </div>
    </section>
  </template>
</template>
