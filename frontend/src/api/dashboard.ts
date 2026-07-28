import { apiClient, mockDelay, USE_MOCK } from './client'
import { MOCK_DASHBOARD } from './mocks'
import type { DashboardData } from './types'

export async function getDashboard(): Promise<DashboardData> {
  if (USE_MOCK) return mockDelay(MOCK_DASHBOARD)
  const { data } = await apiClient.get('/dashboard')
  return data
}
