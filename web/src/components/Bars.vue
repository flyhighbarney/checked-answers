<script setup lang="ts">
// value is a share from 0 to 1; text is the number written out. The bar itself is decoration.
defineProps<{ rows: { label: string; value: number; text: string }[] }>()
const width = (v: number) => `${Math.max(0, Math.min(1, v)) * 100}%`
</script>

<template>
  <ul class="bars">
    <li v-for="row in rows" :key="row.label">
      <span class="bar-label">{{ row.label }}</span>
      <span class="bar-value">{{ row.text }}</span>
      <span class="track" aria-hidden="true"><span class="fill" :style="{ width: width(row.value) }" /></span>
    </li>
  </ul>
</template>
