import { useEffect, useRef } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import type { CollusionEdge, CollusionNode } from '@/api/types'

// These are passed straight through to Leaflet's SVG renderer as presentation
// attributes, so var() still resolves live against the current data-theme.
// Matches the network graph's convention (-1 = independent, 0+ = real
// Louvain cluster_id from the backend, see CollusionGraph.tsx) so a vendor
// is colored the same way on both views.
const INDEPENDENT_COLOR = '#64748b'
const CLUSTER_COLORS: Record<number, string> = {
  0: 'var(--accent-red)',
  1: 'var(--accent-amber)',
  2: '#a855f7',
}
const EDGE_COLOR = 'var(--accent-green)'
// Marker halo needs to read against the (always light) Google Maps tiles,
// not the app theme — kept as a fixed light color regardless of theme.
const MARKER_STROKE = '#ffffff'

interface CollusionMapProps {
  nodes: CollusionNode[]
  edges: CollusionEdge[]
  onEdgeClick: (edge: CollusionEdge) => void
  onNodeClick: (node: CollusionNode) => void
}

export function CollusionMap({
  nodes,
  edges,
  onEdgeClick,
  onNodeClick,
}: CollusionMapProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const mapRef = useRef<L.Map | null>(null)
  const onEdgeClickRef = useRef(onEdgeClick)
  const onNodeClickRef = useRef(onNodeClick)

  useEffect(() => {
    onEdgeClickRef.current = onEdgeClick
    onNodeClickRef.current = onNodeClick
  }, [onEdgeClick, onNodeClick])

  const located = nodes.filter(
    (n): n is CollusionNode & { lat: number; lng: number } =>
      typeof n.lat === 'number' && typeof n.lng === 'number'
  )

  useEffect(() => {
    if (!containerRef.current || located.length === 0) return

    const map = L.map(containerRef.current, { scrollWheelZoom: false }).setView(
      [located[0].lat, located[0].lng],
      12
    )
    mapRef.current = map

    // Google's own tile server -- no API key needed for basic raster tiles
    // (this is the same tile URL scheme Google Maps' web client itself
    // requests for the standard "m" roadmap layer), unlike the JS Maps
    // SDK/Places APIs which do require a billed key. Fine for a read-only
    // basemap in a demo; a production build would want the official Maps
    // JavaScript API instead of relying on this undocumented endpoint.
    L.tileLayer('https://mt1.google.com/vt/lyrs=m&x={x}&y={y}&z={z}', {
      maxZoom: 20,
      attribution: '&copy; Google Maps',
    }).addTo(map)

    const byId = new Map(located.map((n) => [n.id, n]))

    // Collusion signals drawn as real geographic links between registered locations.
    edges.forEach((e) => {
      const a = byId.get(e.source)
      const b = byId.get(e.target)
      if (!a || !b) return
      const line = L.polyline(
        [
          [a.lat, a.lng],
          [b.lat, b.lng],
        ],
        {
          color: EDGE_COLOR,
          weight: e.weight * 1.6,
          opacity: 0.75,
          dashArray: '1 7',
        }
      ).addTo(map)
      line.on('click', () => onEdgeClickRef.current(e))
    })

    // Callout ring around vendors sharing a registered address — the strongest signal.
    const addressGroups = new Map<string, typeof located>()
    located.forEach((n) => {
      if (!n.address) return
      addressGroups.set(n.address, [...(addressGroups.get(n.address) ?? []), n])
    })
    addressGroups.forEach((group) => {
      if (group.length < 2) return
      L.circle([group[0].lat, group[0].lng], {
        radius: 420,
        color: 'var(--accent-red)',
        weight: 1.5,
        dashArray: '5 5',
        fillColor: 'var(--accent-red)',
        fillOpacity: 0.08,
      })
        .addTo(map)
        .bindTooltip(`${group.length} bidders · 1 registered address`, {
          permanent: true,
          direction: 'top',
          offset: [0, -14],
        })
    })

    located.forEach((n) => {
      const clustered = n.cluster >= 0
      const marker = L.circleMarker([n.lat, n.lng], {
        radius: clustered ? 9 : 6,
        color: MARKER_STROKE,
        weight: 2,
        fillColor: clustered ? (CLUSTER_COLORS[n.cluster] ?? INDEPENDENT_COLOR) : INDEPENDENT_COLOR,
        fillOpacity: 1,
      }).addTo(map)
      marker.bindTooltip(n.city ? `${n.name} · ${n.city}` : n.name, {
        direction: 'top',
        offset: [0, -8],
      })
      marker.on('click', () => onNodeClickRef.current(n))
    })

    return () => {
      map.remove()
      mapRef.current = null
    }
    // located is derived from nodes each render; only re-init the map when the
    // underlying dataset actually changes, not on every click-handler identity change.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [nodes, edges])

  if (located.length === 0) {
    return (
      <div className="flex h-[430px] items-center justify-center text-xs text-text-muted">
        No location data available for this dataset.
      </div>
    )
  }

  return (
    <div
      ref={containerRef}
      className="h-[430px] w-full rounded-md"
      aria-label="Vendor registered locations map"
    />
  )
}
