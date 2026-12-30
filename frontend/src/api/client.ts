import axios from 'axios'

export const USE_MOCK = import.meta.env.VITE_USE_MOCK === 'true'

export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1',
  headers: { 'Content-Type': 'application/json' },
})

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('meridian_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// The token lasts 24 hours. Once the API refuses it, sign in again.
apiClient.interceptors.response.use(undefined, (error) => {
  if (error.response?.status === 401 && localStorage.getItem('meridian_token')) {
    localStorage.removeItem('meridian_token')
    localStorage.removeItem('meridian.auth.user')
    window.location.assign('/login')
  }
  return Promise.reject(error)
})

export function mockDelay<T>(data: T, ms = 400): Promise<T> {
  return new Promise((resolve) => setTimeout(() => resolve(data), ms))
}
