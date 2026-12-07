import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Les appels /api/... sont rediriges vers l'API FastAPI (pas besoin de CORS).
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5174,
    proxy: {
      '/api': {
        target: process.env.API_URL || 'http://localhost:8000',
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
})
