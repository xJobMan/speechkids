import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, '.', 'VITE_')
  const apiUrl = env.VITE_API_URL?.trim()

  if (!apiUrl) {
    throw new Error(
      'VITE_API_URL no está definida. Copia .env.example a .env o define VITE_API_URL antes de ejecutar Vite.',
    )
  }

  return {
    plugins: [react()],
  }
})
