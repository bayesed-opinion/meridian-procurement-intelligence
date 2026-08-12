import { useEffect, useMemo, useState } from 'react'
import * as d3 from 'd3'
import type { CollusionEdge, CollusionNode } from '@/api/types'

interface SimNode extends d3.SimulationNodeDatum {
  id: string
  name: string
  cluster: number
}

interface SimLink extends d3.SimulationLinkDatum<SimNode> {
  weight: number
  signal: string
  kind: string
}

// cluster: -1 means "independent / no detected cluster" -- see api/collusion.ts.
// Real cluster ids start at 0 (backend's enumerate()), so 0 is a genuine
// cluster here, not a fallback -- it must not share the independent color.
const INDEPENDENT_COLOR = '#64748b'
const CLUSTER_COLORS: Record<number, string> = {
  0: 'var(--accent-red)',
  1: 'var(--accent-amber)',
  2: '#a855f7',
}

function clusterColor(cluster: number): string {
  return cluster < 0 ? INDEPENDENT_COLOR : (CLUSTER_COLORS[cluster] ?? INDEPENDENT_COLOR)
}

// cluster is a real (possibly 0) id or -1 for independent -- `n.cluster ?
// x : y` would wrongly treat cluster 0 as falsy/independent, so every
// "is this node in a cluster" check below must compare explicitly.
function isClustered(cluster: number): boolean {
  return cluster >= 0
}

const WIDTH = 640
const HEIGHT = 420
const PADDING = 24

interface CollusionGraphProps {
  nodes: CollusionNode[]
  edges: CollusionEdge[]
  onEdgeClick: (edge: CollusionEdge) => void
  onNodeClick: (node: CollusionNode) => void
}

export function CollusionGraph({
  nodes,
  edges,
  onEdgeClick,
  onNodeClick,
}: CollusionGraphProps) {
  const [, forceRender] = useState(0)

  const sim = useMemo(() => {
    const simNodes: SimNode[] = nodes.map((n) => ({ ...n }))
    const simLinks: SimLink[] = edges.map((e) => ({
      ...e,
      source: e.source,
      target: e.target,
    }))
    const simulation = d3
      .forceSimulation(simNodes)
      .force(
        'link',
        d3
          .forceLink<SimNode, SimLink>(simLinks)
          .id((d) => d.id)
          .distance(75)
          .strength(0.9)
      )
      .force('charge', d3.forceManyBody().strength(-170))
      .force('center', d3.forceCenter(WIDTH / 2, HEIGHT / 2))
      .force('collide', d3.forceCollide(28))
      .stop()
    return { simulation, simNodes, simLinks }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [nodes, edges])

  useEffect(() => {
    let frame: number
    let i = 0
    function step() {
      for (let k = 0; k < 4; k++) {
        sim.simulation.tick()
        // Unconnected (independent) nodes have no link force pulling them
        // back toward the cluster -- mutual charge repulsion among 17 nodes
        // routinely pushes them past the SVG's own viewBox, so they never
        // actually appeared on screen even though they were correctly in
        // the data. Clamping every node to stay inside the visible frame
        // (after each tick, so it holds regardless of how the simulation
        // settles) is what actually fixes that, not more physics tuning.
        for (const n of sim.simNodes) {
          if (typeof n.x === 'number') n.x = Math.min(WIDTH - PADDING, Math.max(PADDING, n.x))
          if (typeof n.y === 'number') n.y = Math.min(HEIGHT - PADDING, Math.max(PADDING, n.y))
        }
      }
      i += 4
      forceRender((t) => t + 1)
      if (i < 300) frame = requestAnimationFrame(step)
    }
    step()
    return () => cancelAnimationFrame(frame)
  }, [sim])

  return (
    <svg
      width="100%"
      viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
      role="img"
      aria-label="Vendor collusion relationship graph"
    >
      {sim.simLinks.map((l, i) => {
        const source = l.source as SimNode
        const target = l.target as SimNode
        if (typeof source.x !== 'number' || typeof target.x !== 'number')
          return null
        return (
          <g
            key={i}
            style={{ cursor: 'pointer' }}
            onClick={() => onEdgeClick(edges[i])}
          >
            <line
              x1={source.x}
              y1={source.y}
              x2={target.x}
              y2={target.y}
              stroke="transparent"
              strokeWidth={14}
            />
            <line
              x1={source.x}
              y1={source.y}
              x2={target.x}
              y2={target.y}
              stroke="var(--accent-blue)"
              strokeOpacity={0.55}
              strokeWidth={l.weight * 1.5}
            />
          </g>
        )
      })}
      {sim.simNodes.map((n, i) => {
        if (typeof n.x !== 'number') return null
        return (
          <g
            key={n.id}
            transform={`translate(${n.x},${n.y})`}
            style={{ cursor: 'pointer' }}
            onClick={() => onNodeClick(nodes[i])}
          >
            <circle
              r={isClustered(n.cluster) ? 11 : 7}
              fill={clusterColor(n.cluster)}
              stroke="var(--bg-surface)"
              strokeWidth={2}
            />
            <text
              y={isClustered(n.cluster) ? -16 : -12}
              textAnchor="middle"
              style={{
                fontFamily: 'IBM Plex Mono, monospace',
                fontSize: isClustered(n.cluster) ? 10 : 8.5,
                fill: isClustered(n.cluster) ? 'var(--text-primary)' : 'var(--text-muted)',
                fontWeight: isClustered(n.cluster) ? 600 : 400,
              }}
            >
              {n.name}
            </text>
          </g>
        )
      })}
    </svg>
  )
}
