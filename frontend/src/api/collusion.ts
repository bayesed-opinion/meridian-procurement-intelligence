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
  
  const nodes: { id: string; cluster: number }[] = []
  const clusters = data.clusters.map(
    (c: {
      cluster_id: number
      vendor_ids: string[]
      confidence?: number
    }) => {
      // Add each vendor in this cluster to our nodes list
      c.vendor_ids.forEach(v => {
        if (!nodes.find(n => n.id === v)) {
          nodes.push({ id: v, cluster: c.cluster_id })
        }
      })
      
      return {
        cluster_id: c.cluster_id,
        label: `Cluster ${c.cluster_id}`,
        score: Math.round((c.confidence || 0) * 100),
        members: c.vendor_ids,
      }
    }
  )

  // Also make sure any vendors only in edges are added with cluster 0
  const edges = data.graph_edges.map(
    (e: {
      vendor_a_id: string
      vendor_b_id: string
      signal_type: string
      strength: number
    }) => {
      if (!nodes.find(n => n.id === e.vendor_a_id)) {
        nodes.push({ id: e.vendor_a_id, cluster: 0 })
      }
      if (!nodes.find(n => n.id === e.vendor_b_id)) {
        nodes.push({ id: e.vendor_b_id, cluster: 0 })
      }
      return {
        source: e.vendor_a_id,
        target: e.vendor_b_id,
        weight: e.strength,
        kind: e.signal_type,
        signal: e.signal_type,
      }
    }
  )

  return { nodes, edges, clusters }
}
