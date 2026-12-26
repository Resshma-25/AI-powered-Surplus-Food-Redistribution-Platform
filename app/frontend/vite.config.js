import {defineConfig} from 'vite'
import react from '@vitejs/plugin-react'
import tailwind from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwind()],
  build:{rollupOptions:{output:{manualChunks:{maps:['leaflet'],charts:['recharts']}}}},
  server: {proxy: {'/api':'http://127.0.0.1:8000','/docs':'http://127.0.0.1:8000','/openapi.json':'http://127.0.0.1:8000'}}
})
