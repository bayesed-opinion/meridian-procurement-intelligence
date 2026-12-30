import { loadAudio } from './audio'
import { apiClient, mockDelay, USE_MOCK } from './client'
import { MOCK_DASHBOARD } from './mocks'
import type { DashboardData } from './types'

export async function getDashboard(): Promise<DashboardData> {
  if (USE_MOCK) return mockDelay(MOCK_DASHBOARD)
  const { data } = await apiClient.get('/dashboard/')
  return data
}

export async function getWelcomeAudio(): Promise<string | null> {
  if (USE_MOCK) return null
  const { data } = await apiClient.get('/voice/welcome')
  return data.audio_url ? loadAudio(data.audio_url) : null
}
