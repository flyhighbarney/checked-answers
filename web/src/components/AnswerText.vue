<script setup lang="ts">
import { computed } from 'vue'
import { segments } from '../text'

const props = defineProps<{ text: string; foundCount: number; idPrefix: string }>()
const parts = computed(() => segments(props.text, props.foundCount))

// The page address holds the view (#/ask), so markers move focus without changing it.
function go(n: number) {
  const el = document.getElementById(`${props.idPrefix}-${n}`)
  if (!el) return
  for (let d = el.closest('details'); d; d = d.parentElement?.closest('details') ?? null) d.open = true
  el.focus()
  el.scrollIntoView?.({ block: 'nearest' })
}
</script>

<template>
  <p class="answer-text"><template v-for="(part, i) in parts" :key="i"><a
    v-if="'marker' in part"
    class="marker"
    :href="`#${idPrefix}-${part.marker}`"
    :aria-label="`Source ${part.marker}`"
    @click.prevent="go(part.marker)"
  >[{{ part.marker }}]</a><template v-else>{{ part.text }}</template></template></p>
</template>
