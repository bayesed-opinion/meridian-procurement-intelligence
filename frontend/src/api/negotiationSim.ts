import { apiClient, mockDelay, USE_MOCK } from './client'
import { MOCK_NEGOTIATION_RESULT } from './mocks'
import type { NegotiationSimResult } from './types'

export async function runNegotiationSim(
  audioClipId: string,
  contractId: string
): Promise<NegotiationSimResult> {
  if (USE_MOCK) return mockDelay(MOCK_NEGOTIATION_RESULT, 500)
  const { data } = await apiClient.post('/negotiation-sim/run', {
    audio_clip_id: audioClipId,
    contract_id: contractId,
  })
  return data
}
