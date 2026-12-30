/// <reference types="vitest/config" />
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

const api = 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [vue()],
  server: {
    proxy: {
      '/search': api,
      '/answer': api,
      '/answers': api,
      '/dashboard': api,
      '/health': api,
    },
  },
  test: {
    environment: 'jsdom',
  },
})
