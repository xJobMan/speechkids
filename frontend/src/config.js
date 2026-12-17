const apiUrl = import.meta.env.VITE_API_URL?.trim()

if (!apiUrl) {
  throw new Error('La variable de entorno VITE_API_URL no está definida.')
}

export const API_URL = apiUrl.replace(/\/+$/, '')
