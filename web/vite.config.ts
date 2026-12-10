import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { aboutPages } from './about'

export default defineConfig({
  plugins: [vue(), aboutPages()],
  build: { license: { fileName: 'THIRD_PARTY_LICENSES.md' } },
})
