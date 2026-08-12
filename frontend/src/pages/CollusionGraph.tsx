import { useEffect, useRef, useState } from 'react'
import { Share2, Map, Network, ZoomIn } from 'lucide-react'
import { PageHeader } from '@/components/layout/PageHeader'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { Skeleton } from '@/components/ui/Skeleton'
import { CollusionGraph as GraphViz, type CollusionGraphHandle } from '@/components/charts/CollusionGraph'
import { CollusionMap } from '@/components/charts/CollusionMap'
import { ErrorState } from '@/components/ui/ErrorState'
import { analyzeCollusion } from '@/api/collusion'
import type { CollusionData, CollusionEdge, CollusionNode } from '@/api/types'
import { SIGNAL_LABELS } from '@/lib/constants'
import { cn } from '@/lib/utils'

interface Detail {
  title: string
  body: string
  kv: { k: string; v: string }[]
}

export default function CollusionGraph() {
  const [data, setData] = useState<CollusionData | null>(null)
  const [error, setError] = useState(false)
  const [detail, setDetail] = useState<Detail | null>(null)
  const [view, setView] = useState<'map' | 'network'>('map')
  const graphRef = useRef<CollusionGraphHandle>(null)

  function load() {
    setError(false)
    setData(null)
    analyzeCollusion('00000000-0000-0000-0000-000000000020')
      .then(setData)
      .catch(() => setError(true))
  }

  useEffect(load, [])

  function showEdge(edge: CollusionEdge) {
    // Real edges carry `signals` (every contributing signal type, from
    // collusion_engine.py's WEIGHTS keys) -- mock data predates that field
    // and already has a hand-written descriptive `signal` sentence instead,
    // so that's the fallback rather than the raw `kind` label.
    const hasRealSignals = edge.signals.length > 0
    const body = hasRealSignals
      ? edge.signals.map((s) => SIGNAL_LABELS[s]?.description ?? s).join(' ')
      : edge.signal
    setDetail({
      title: `${edge.sourceName} ↔ ${edge.targetName}`,
      body,
      kv: [
        {
          k: 'Signals found',
          v: hasRealSignals
            ? edge.signals.map((s) => SIGNAL_LABELS[s]?.label ?? s).join(', ')
            : edge.kind,
        },
        { k: 'Collusion strength', v: `${Math.round(edge.weight * 100)}%` },
      ],
    })
  }

  function showNode(node: CollusionNode) {
    const cluster = data?.clusters.find((c) => c.members.includes(node.id))
    const connectedEdges = (data?.edges ?? []).filter(
      (e) => e.source === node.id || e.target === node.id
    )
    // city/address only exist once the map view's geocoding has run (see
    // api/collusion.ts's GEOCODE_MAP) -- purely additive when present, and
    // this still works with no location data at all.
    const sharesAddress = data?.nodes.some(
      (n) => n.id !== node.id && n.address && n.address === node.address
    )

    if (!cluster || connectedEdges.length === 0) {
      setDetail({
        title: node.name,
        body: node.address
          ? `Registered address: ${node.address}`
          : "No cross-bidder signals detected for this vendor — it doesn't share an IP subnet, registration address, bank account prefix, or suspicious bid pattern with any other vendor in this dataset.",
        kv: [
          { k: 'Cluster', v: 'Independent' },
          ...(node.city ? [{ k: 'Location', v: node.city }] : []),
        ],
      })
      return
    }

    // Same idea as the edge panel's normalizeCitation approach -- collect
    // every distinct signal type across all of this node's edges (it can
    // have more than one, e.g. one edge for shared IP, another for shared
    // bank prefix) rather than only ever showing the first one found.
    const connectedNames = connectedEdges.map((e) =>
      e.source === node.id ? e.targetName : e.sourceName
    )
    const allSignals = new Set<string>()
    connectedEdges.forEach((e) =>
      (e.signals.length ? e.signals : [e.kind]).forEach((s) => allSignals.add(s))
    )
    const body = Array.from(allSignals)
      .map((s) => SIGNAL_LABELS[s]?.description ?? s)
      .join(' ')

    setDetail({
      title: node.name,
      body,
      kv: [
        { k: 'Cluster', v: cluster.label },
        { k: 'Connected to', v: connectedNames.join(', ') },
        ...(node.city ? [{ k: 'Location', v: node.city }] : []),
        ...(sharesAddress ? [{ k: 'Flag', v: 'Shared registered address' }] : []),
      ],
    })
  }

  return (
    <div>
      <PageHeader
        eyebrow="Tender screening · Mode 3"
        title="Collusion Graph"
        description="Signals that shouldn't correlate across independent bidders — shared IPs, bank accounts, registration overlap, synchronized timing. Click any edge or node to see the exact shared signal. Scroll to zoom, drag to pan on the network view."
      />

      {error && (
        <ErrorState
          message="Couldn't load the collusion analysis."
          onRetry={load}
        />
      )}

      {!error && (
        <div className="grid grid-cols-[1fr_300px] gap-4">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                {view === 'map' ? <Map size={14} /> : <Share2 size={14} />}
                {view === 'map' ? 'Signal map' : 'Signal graph'}
              </CardTitle>
              <div className="flex items-center gap-4">
                <span className="flex items-center gap-4 text-[11px]">
                  <span className="flex items-center gap-1.5 text-text-secondary">
                    <span
                      className="h-2 w-2 rounded-full"
                      style={{ background: 'var(--accent-red)' }}
                    />
                    cluster A
                  </span>
                  <span className="flex items-center gap-1.5 text-text-secondary">
                    <span
                      className="h-2 w-2 rounded-full"
                      style={{ background: 'var(--accent-amber)' }}
                    />
                    cluster B
                  </span>
                  <span className="flex items-center gap-1.5 text-text-secondary">
                    <span className="h-2 w-2 rounded-full bg-text-muted" />
                    independent
                  </span>
                </span>
                {view === 'network' && (
                  <button
                    onClick={() => graphRef.current?.resetView()}
                    className="mono flex items-center gap-1 rounded-lg border border-border bg-bg-elevated px-2 py-1 text-[10.5px] text-text-secondary hover:text-text-primary"
                  >
                    <ZoomIn size={11} />
                    Reset view
                  </button>
                )}
                <div className="mono flex items-center gap-0.5 rounded-md border border-border bg-bg-elevated p-0.5 text-[11px]">
                  <button
                    onClick={() => setView('map')}
                    className={cn(
                      'flex items-center gap-1.5 rounded px-2.5 py-1 uppercase tracking-wide transition-colors',
                      view === 'map'
                        ? 'bg-accent-blue/15 text-accent-blue'
                        : 'text-text-muted hover:text-text-primary'
                    )}
                  >
                    <Map size={12} />
                    Map
                  </button>
                  <button
                    onClick={() => setView('network')}
                    className={cn(
                      'flex items-center gap-1.5 rounded px-2.5 py-1 uppercase tracking-wide transition-colors',
                      view === 'network'
                        ? 'bg-accent-blue/15 text-accent-blue'
                        : 'text-text-muted hover:text-text-primary'
                    )}
                  >
                    <Network size={12} />
                    Network
                  </button>
                </div>
              </div>
            </CardHeader>
            <div className="p-3">
              {data ? (
                view === 'map' ? (
                  <CollusionMap
                    nodes={data.nodes}
                    edges={data.edges}
                    onEdgeClick={showEdge}
                    onNodeClick={showNode}
                  />
                ) : (
                  <GraphViz
                    ref={graphRef}
                    nodes={data.nodes}
                    edges={data.edges}
                    onEdgeClick={showEdge}
                    onNodeClick={showNode}
                  />
                )
              ) : (
                <Skeleton className="h-[420px] w-full" />
              )}
            </div>
          </Card>

          <div className="flex flex-col gap-4">
            {!data && (
              <>
                <Skeleton className="h-28 w-full" />
                <Skeleton className="h-28 w-full" />
              </>
            )}
            {data?.clusters.map((c) => (
              <Card key={c.cluster_id} className="p-4">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="text-[13px] font-semibold text-text-primary">
                      {c.label}
                    </div>
                    <div className="mt-2 text-xs leading-relaxed text-text-secondary">
                      {c.memberNames.join(' · ')}
                    </div>
                  </div>
                  <div className="shrink-0 text-right">
                    <div className="mono text-2xl font-bold tabular-nums text-accent-red">
                      {c.score}
                    </div>
                    <div className="mono text-[9px] uppercase tracking-wider text-text-muted">
                      / 100 risk
                    </div>
                  </div>
                </div>
              </Card>
            ))}
            {data && data.clusters.length === 0 && (
              <Card className="p-4 text-xs text-text-muted">
                No collusion clusters detected for this tender.
              </Card>
            )}
            <Card className="p-3.5 text-xs leading-relaxed text-text-muted">
              Louvain community detection over the weighted signal graph.
              Dataset contains deliberately planted clusters so detection runs
              on known-answer cases.
            </Card>
          </div>
        </div>
      )}

      {detail && (
        <div
          className="fixed inset-0 z-20 flex justify-end bg-black/40"
          onClick={() => setDetail(null)}
        >
          <div
            className="h-full w-80 border-l border-border bg-bg-surface p-5"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="mb-4 flex items-center justify-between">
              <span className="mono rounded bg-accent-blue/15 px-2 py-0.5 text-[10px] uppercase tracking-wide text-accent-blue">
                Source &middot; shared signal
              </span>
              <button
                onClick={() => setDetail(null)}
                className="text-text-muted hover:text-text-primary"
              >
                ✕
              </button>
            </div>
            <div className="mb-3 text-sm font-semibold text-text-primary">
              {detail.title}
            </div>
            <div className="mb-4 rounded-lg border-l-2 border-accent-blue bg-bg-elevated p-3 text-xs leading-relaxed text-text-secondary">
              {detail.body}
            </div>
            {detail.kv.map((row) => (
              <div
                key={row.k}
                className="flex justify-between border-b border-border py-2 text-xs"
              >
                <span className="text-text-secondary">{row.k}</span>
                <span className="mono">{row.v}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
