import { useEffect, useMemo, useState } from 'react'
import * as d3 from 'd3'
import type { CollusionEdge, CollusionNode } from '@/api/types'

interface SimNode extends d3.SimulationNodeDatum {
  id: string
  cluster: number
}

interface SimLink extends d3.SimulationLinkDatum<SimNode> {
  weight: number
  signal: string
  kind: string
}

const CLUSTER_COLORS: Record<number, string> = {
  0: '#64748b',
  1: 'var(--accent-red)',
  2: 'var(--accent-amber)',
}

const WIDTH = 640
const HEIGHT = 420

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
      for (let k = 0; k < 4; k++) sim.simulation.tick()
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
              r={n.cluster ? 11 : 7}
              fill={CLUSTER_COLORS[n.cluster]}
              stroke="var(--bg-surface)"
              strokeWidth={2}
            />
            <text
              y={n.cluster ? -16 : -12}
              textAnchor="middle"
              style={{
                fontFamily: 'IBM Plex Mono, monospace',
                fontSize: n.cluster ? 10 : 8.5,
                fill: n.cluster ? 'var(--text-primary)' : 'var(--text-muted)',
                fontWeight: n.cluster ? 600 : 400,
              }}
            >
              {n.id}
            </text>
          </g>
        )
      })}
    </svg>
  )
}
