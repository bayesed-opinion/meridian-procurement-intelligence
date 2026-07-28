import { apiClient, mockDelay, USE_MOCK } from './client'
import { MOCK_COLLUSION } from './mocks'
import type { CollusionData } from './types'

export async function analyzeCollusion(
  tenderId: string
): Promise<CollusionData> {
  if (USE_MOCK) return mockDelay(MOCK_COLLUSION, 700)
  const { data } = await apiClient.post('/collusion/analyze', {
    tender_id: tenderId,
  })
  return {
    nodes: [],
    edges: data.edges.map(
      (e: {
        vendor_a_id: string
        vendor_b_id: string
        signal_type: string
        strength: number
      }) => ({
        source: e.vendor_a_id,
        target: e.vendor_b_id,
        weight: e.strength,
        kind: e.signal_type,
        signal: e.signal_type,
      })
    ),
    clusters: data.clusters.map(
      (c: {
        cluster_id: number
        vendor_ids: string[]
        confidence: number
      }) => ({
        cluster_id: c.cluster_id,
        label: `Cluster ${c.cluster_id}`,
        score: Math.round(c.confidence * 100),
        members: c.vendor_ids,
      })
    ),
  }
}
