<script setup lang="ts">
import { safeUrl, type Numbered } from '../text'

defineProps<{ items: Numbered[]; idPrefix: string }>()
</script>

<template>
  <ol class="passages">
    <li v-for="{ n, hit } in items" :id="`${idPrefix}-${n}`" :key="n" tabindex="-1" class="passage">
      <span class="num" aria-hidden="true">[{{ n }}]</span>
      <div>
        <p class="passage-title"><span class="sr-only">Source {{ n }}: </span>{{ hit.passage.title }}</p>
        <p class="meta">{{ hit.passage.heading }} · {{ hit.passage.publisher }}</p>
        <p class="passage-text">{{ hit.passage.text }}</p>
        <a
          v-if="safeUrl(hit.passage.url)"
          :href="hit.passage.url"
          target="_blank"
          rel="noopener noreferrer"
        >Read the original page<span class="sr-only">: {{ hit.passage.title }} (opens in a new tab)</span></a>
      </div>
    </li>
  </ol>
</template>
