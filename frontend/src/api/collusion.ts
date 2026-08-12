import { apiClient, mockDelay, USE_MOCK } from './client'
import { MOCK_COLLUSION } from './mocks'
import type { CollusionData, CollusionEdge } from './types'

export async function analyzeCollusion(
  tenderId: string
): Promise<CollusionData> {
  if (USE_MOCK) return mockDelay(MOCK_COLLUSION, 700)
  const { data } = await apiClient.post('/collusion/analyze', {
    tender_id: tenderId,
  })
  
  const nodes: { id: string; name: string; cluster: number }[] = []
  const nameById: Record<string, string> = {}

  // -1 = "not yet known to be in a cluster" (reassigned below once
  // data.clusters is processed). Backend cluster_ids start at 0
  // (Python enumerate()), so 0 must never be used as this default --
  // otherwise a node that turns out to be independent is indistinguishable
  // from a node that's genuinely in the first real cluster.
  const UNASSIGNED = -1

  // Seed every vendor in the dataset first, not just the ones that end up
  // with an edge -- otherwise the graph only ever shows the handful of
  // flagged vendors with no surrounding "sea of independents" for contrast,
  // which is what actually makes a cluster detection look meaningful rather
  // than arbitrary. Edges/clusters below only ever update these nodes'
  // `cluster` field, never add duplicates (guarded by the `find` checks).
  ;(data.vendors ?? []).forEach((v: { id: string; name: string }) => {
    nameById[v.id] = v.name
    nodes.push({ id: v.id, name: v.name, cluster: UNASSIGNED })
  })

  // Backend edges are the only place per-pair strength lives (clusters carry
  // no confidence field), so a cluster's displayed score is the average
  // strength of edges with both endpoints inside it -- computed below once
  // edges are built.
  const edges: CollusionEdge[] = data.graph_edges.map(
    (e: {
      vendor_a_id: string
      vendor_a_name: string
      vendor_b_id: string
      vendor_b_name: string
      signal_type: string
      signals: string[]
      strength: number
    }) => {
      nameById[e.vendor_a_id] = e.vendor_a_name
      nameById[e.vendor_b_id] = e.vendor_b_name
      if (!nodes.find(n => n.id === e.vendor_a_id)) {
        nodes.push({ id: e.vendor_a_id, name: e.vendor_a_name, cluster: UNASSIGNED })
      }
      if (!nodes.find(n => n.id === e.vendor_b_id)) {
        nodes.push({ id: e.vendor_b_id, name: e.vendor_b_name, cluster: UNASSIGNED })
      }
      return {
        source: e.vendor_a_id,
        target: e.vendor_b_id,
        sourceName: e.vendor_a_name,
        targetName: e.vendor_b_name,
        weight: e.strength,
        kind: e.signal_type,
        signal: e.signal_type,
        signals: e.signals ?? [e.signal_type],
      }
    }
  )

  const clusters = data.clusters.map(
    (c: {
      cluster_id: number
      vendor_ids: string[]
      vendor_names: string[]
    }) => {
      c.vendor_ids.forEach((v, i) => {
        nameById[v] = c.vendor_names[i]
        const existing = nodes.find(n => n.id === v)
        if (existing) existing.cluster = c.cluster_id
        else nodes.push({ id: v, name: c.vendor_names[i], cluster: c.cluster_id })
      })

      const memberSet = new Set(c.vendor_ids)
      const internalStrengths = edges
        .filter((e) => memberSet.has(e.source) && memberSet.has(e.target))
        .map((e) => e.weight)
      const avgStrength =
        internalStrengths.length > 0
          ? internalStrengths.reduce((a, b) => a + b, 0) / internalStrengths.length
          : 0

      return {
        cluster_id: c.cluster_id,
        label: `Cluster ${c.cluster_id}`,
        score: Math.round(avgStrength * 100),
        members: c.vendor_ids,
        memberNames: c.vendor_names,
      }
    }
  )

  return { nodes, edges, clusters }
}
