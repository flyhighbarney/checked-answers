<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { NOTICE } from './api'
import AskView from './views/AskView.vue'
import DashboardView from './views/DashboardView.vue'
import ReviewView from './views/ReviewView.vue'

const views = {
  ask: { label: 'Ask', component: AskView },
  review: { label: 'Review', component: ReviewView },
  dashboard: { label: 'Dashboard', component: DashboardView },
}
type ViewName = keyof typeof views

const fromHash = (): ViewName => {
  const name = location.hash.replace(/^#\//, '')
  return Object.hasOwn(views, name) ? (name as ViewName) : 'ask'
}

const current = ref<ViewName>(fromHash())
const main = ref<HTMLElement>()
const setTitle = () => (document.title = `${views[current.value].label} · Checked Answers`)

async function onHashChange() {
  const next = fromHash()
  if (next === current.value) return
  current.value = next
  setTitle()
  await nextTick()
  main.value?.focus()
}

onMounted(() => {
  setTitle()
  window.addEventListener('hashchange', onHashChange)
})
onBeforeUnmount(() => window.removeEventListener('hashchange', onHashChange))
</script>

<template>
  <a class="skip" href="#main" @click.prevent="main?.focus()">Skip to content</a>
  <header class="top">
    <div class="wrap">
      <p class="brand">Checked Answers</p>
      <nav aria-label="Main">
        <a
          v-for="(view, name) in views"
          :key="name"
          :href="`#/${name}`"
          :aria-current="current === name ? 'page' : undefined"
        >{{ view.label }}</a>
      </nav>
    </div>
  </header>
  <main id="main" ref="main" class="wrap" tabindex="-1">
    <KeepAlive include="AskView">
      <component :is="views[current].component" />
    </KeepAlive>
  </main>
  <footer class="notice">
    <p class="wrap">{{ NOTICE }}</p>
  </footer>
</template>
