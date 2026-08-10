import { apiClient, mockDelay, USE_MOCK } from './client'
import { MOCK_NEGOTIATION_RESULT } from './mocks'
import type { NegotiationSimResult } from './types'

export async function runNegotiationSim(): Promise<NegotiationSimResult> {
  if (USE_MOCK) return mockDelay(MOCK_NEGOTIATION_RESULT, 500)
  const { data } = await apiClient.get('/negotiation-sim/cached')
  return data
}
