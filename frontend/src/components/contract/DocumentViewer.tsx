import { useEffect, useRef } from 'react'
import type { Clause } from '@/api/types'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { tierColorVar, cn } from '@/lib/utils'

interface DocumentViewerProps {
  filename: string
  pageCount: number
  clauses: Clause[]
  highlightedId: string | null
  pulseId: string | null
}

const TIER_BG: Record<string, string> = {
  high: 'rgba(255,77,77,0.12)',
  medium: 'rgba(255,149,0,0.12)',
}

export function DocumentViewer({
  filename,
  pageCount,
  clauses,
  highlightedId,
  pulseId,
}: DocumentViewerProps) {
  const refs = useRef<Record<string, HTMLDivElement | null>>({})

  useEffect(() => {
    if (highlightedId)
      refs.current[highlightedId]?.scrollIntoView({
        behavior: 'smooth',
        block: 'center',
      })
  }, [highlightedId])

  return (
    <Card>
      <CardHeader>
        <CardTitle>Document — extracted clauses</CardTitle>
        <span className="mono text-xs text-text-muted">
          {filename} &middot; {pageCount} pp
        </span>
      </CardHeader>
      <div className="max-h-[520px] overflow-y-auto p-4 text-[12.5px] leading-relaxed">
        {clauses.map((clause) => (
          <div
            key={clause.clause_id}
            ref={(el) => {
              refs.current[clause.clause_id] = el
            }}
            data-clause-id={clause.clause_id}
            className={cn(
              'mb-0.5 rounded-md px-2.5 py-2 transition-colors duration-300',
              pulseId === clause.clause_id && 'animate-clause-pulse'
            )}
            style={{
              background:
                highlightedId === clause.clause_id
                  ? (TIER_BG[clause.risk_tier] ?? 'var(--bg-elevated)')
                  : undefined,
            }}
          >
            <span
              className="mono mr-2 text-[10.5px]"
              style={{ color: 'var(--text-muted)' }}
            >
              {clause.section_number}
            </span>
            <span
              style={
                highlightedId === clause.clause_id
                  ? {
                      borderBottom: `2px solid ${tierColorVar(clause.risk_tier)}`,
                      fontWeight: 600,
                    }
                  : undefined
              }
            >
              {clause.text}
            </span>
          </div>
        ))}
      </div>
    </Card>
  )
}
