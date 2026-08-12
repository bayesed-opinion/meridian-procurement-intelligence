import { apiClient, mockDelay, USE_MOCK } from './client'
import { MOCK_COLLUSION } from './mocks'
import type { CollusionData, CollusionEdge } from './types'

// The live backend (POST /collusion/analyze) only returns vendor id/name --
// no coordinates, since collusion_engine.py's synthetic bid dataset was
// never built with geo data. The map view needs lat/lng to plot anything,
// so this fills it in client-side using the SAME registration addresses
// data/generated/collusion_bids.json actually seeds each vendor with (the
// real ones the shared_address collusion signal itself is computed from --
// not arbitrary points, so vendors flagged for sharing an address
// genuinely plot at the same spot on the map). Approximate Chennai-area
// coordinates per real locality; vendors sharing a street/estate share the
// same point on purpose.
const GEOCODE_MAP: Record<string, { lat: number; lng: number; city: string; address: string }> = {
  AlphaBuilders: { lat: 13.0937, lng: 80.2846, city: 'George Town', address: '42 Commerce Street, Unit A, Chennai' },
  AlphaCon: { lat: 13.0937, lng: 80.2846, city: 'George Town', address: '42 Commerce Street, Unit B, Chennai' },
  AlfaWorks: { lat: 13.0937, lng: 80.2846, city: 'George Town', address: '42 Commerce Street, Unit C, Chennai' },
  MetalWorks: { lat: 13.1143, lng: 80.1548, city: 'Ambattur', address: '18 Foundry Road, Ambattur, Chennai' },
  SteelStar: { lat: 13.1143, lng: 80.1548, city: 'Ambattur', address: '18 Foundry Road, Ambattur, Chennai' },
  IronCore: { lat: 13.0100, lng: 80.2200, city: 'Guindy', address: '63 Industrial Layout, Chennai' },
  AlloyCraft: { lat: 13.1050, lng: 80.1650, city: 'Ambattur', address: '86 Industrial Layout, Chennai' },
  'Meridian Aggregates': { lat: 13.1150, lng: 80.2450, city: 'Vyasarpadi', address: '187 Meridian Road, Chennai' },
  'Chennai Cement Co': { lat: 12.9600, lng: 80.2200, city: 'Pallikaranai', address: '70 Chennai Road, Chennai' },
  'TN Hardware Traders': { lat: 12.9010, lng: 80.2279, city: 'Sholinganallur', address: '69 TN Road, Chennai' },
  'Coastal Construction Supplies': { lat: 13.0280, lng: 80.2570, city: 'Kotturpuram', address: '386 Coastal Road, Chennai' },
  'Anna Nagar Builders': { lat: 13.0850, lng: 80.2101, city: 'Anna Nagar', address: '105 Anna Road, Chennai' },
  'OMR Infra Solutions': { lat: 12.9420, lng: 80.2350, city: 'Thoraipakkam', address: '174 OMR Road, Chennai' },
  'Velachery Materials': { lat: 12.9750, lng: 80.2200, city: 'Velachery', address: '235 Velachery Road, Chennai' },
  'Guindy Steel Traders': { lat: 13.0080, lng: 80.2150, city: 'Guindy', address: '4 Guindy Road, Chennai' },
  'Porur Concrete Works': { lat: 13.0380, lng: 80.1580, city: 'Porur', address: '186 Porur Road, Chennai' },
  'Adyar Construction Co': { lat: 13.0012, lng: 80.2565, city: 'Adyar', address: '327 Adyar Road, Chennai' },
}

export async function analyzeCollusion(
  tenderId: string
): Promise<CollusionData> {
  if (USE_MOCK) return mockDelay(MOCK_COLLUSION, 700)
  const { data } = await apiClient.post('/collusion/analyze', {
    tender_id: tenderId,
  })
  
  const nodes: {
    id: string
    name: string
    cluster: number
    city?: string
    address?: string
    lat?: number
    lng?: number
  }[] = []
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

  nodes.forEach((n) => {
    const geo = GEOCODE_MAP[n.name]
    if (geo) {
      n.city = geo.city
      n.address = geo.address
      n.lat = geo.lat
      n.lng = geo.lng
    }
  })

  return { nodes, edges, clusters }
}
