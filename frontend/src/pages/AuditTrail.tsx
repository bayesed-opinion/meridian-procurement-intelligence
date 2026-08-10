import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { PageHeader } from '@/components/layout/PageHeader'
import { Card } from '@/components/ui/Card'
import { Table, Th, Td, Tr } from '@/components/ui/Table'
import { Skeleton } from '@/components/ui/Skeleton'
import { ErrorState } from '@/components/ui/ErrorState'
import { getAuditEvents } from '@/api/audit'
import type { AuditEvent } from '@/api/types'
import { formatDate, cn } from '@/lib/utils'

const ACTION_LABEL: Record<string, string> = {
  clause_classified: 'RISK FLAG',
  contract_scored: 'SCORE',
  ghostpo_computed: 'WATCHLIST',
  vendor_scored: 'VENDOR EVAL',
  collusion_flagged: 'COLLUSION',
}

const CITATION_ROUTE: Record<string, (id: string) => string> = {
  clause: (id) => `/contracts/20000000-0000-0000-0000-000000000001?highlight=${id}`,
  contract: (id) => `/contracts/${id}`,
  purchase_order: () => '/ghost-po',
  cluster: () => '/collusion',
}

export default function AuditTrail() {
  const navigate = useNavigate()
  const [events, setEvents] = useState<AuditEvent[] | null>(null)
  const [error, setError] = useState(false)
  const [entityFilter, setEntityFilter] = useState('all')
  const [expandedId, setExpandedId] = useState<string | null>(null)

  function load() {
    setError(false)
    setEvents(null)
    getAuditEvents()
      .then(setEvents)
      .catch(() => setError(true))
  }

  useEffect(load, [])

  const entityTypes = useMemo(() => {
    if (!events) return []
    return Array.from(
      new Set(events.flatMap((e) => e.citations.map((c) => c.type)))
    )
  }, [events])

  const filtered = useMemo(() => {
    if (!events) return []
    if (entityFilter === 'all') return events
    return events.filter((e) =>
      e.citations.some((c) => c.type === entityFilter)
    )
  }, [events, entityFilter])

  return (
    <div>
      <PageHeader
        eyebrow="Compliance"
        title="Audit Trail"
        description="Every score, flag, and recommendation Meridian produces is logged with its source reference. An unexplained number is treated as a bug."
      />

      {error && (
        <ErrorState message="Couldn't load the audit trail." onRetry={load} />
      )}

      {!error && (
        <>
          <div className="mb-3 flex items-center gap-2">
            <select
              value={entityFilter}
              onChange={(e) => setEntityFilter(e.target.value)}
              className="mono rounded-lg border border-border bg-bg-elevated px-2.5 py-1.5 text-xs text-text-primary"
            >
              <option value="all">All entity types</option>
              {entityTypes.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
            {!events && <Skeleton className="h-7 w-32" />}
          </div>

          <Card>
            <Table>
              <thead>
                <tr>
                  <Th>Timestamp</Th>
                  <Th>Type</Th>
                  <Th>Actor</Th>
                  <Th>Detail</Th>
                  <Th>Citations</Th>
                </tr>
              </thead>
              <tbody>
                {!events &&
                  Array.from({ length: 5 }).map((_, i) => (
                    <Tr key={i}>
                      <Td colSpan={5}>
                        <Skeleton className="h-5 w-full" />
                      </Td>
                    </Tr>
                  ))}
                {events && filtered.length === 0 && (
                  <Tr>
                    <Td
                      colSpan={5}
                      className="py-10 text-center text-sm text-text-muted"
                    >
                      No entries for this filter. Clear it to see the full log.
                    </Td>
                  </Tr>
                )}
                {filtered.map((e) => (
                  <Tr
                    key={e.id}
                    className="cursor-pointer hover:bg-bg-elevated/50"
                    onClick={() =>
                      setExpandedId(expandedId === e.id ? null : e.id)
                    }
                  >
                    <Td className="mono text-xs text-text-muted">
                      {formatDate(e.timestamp)}
                    </Td>
                    <Td className="mono text-xs font-medium text-accent-blue">
                      {ACTION_LABEL[e.action] ?? e.action}
                    </Td>
                    <Td className="mono text-xs">{e.actor}</Td>
                    <Td
                      className={cn(
                        'max-w-md text-[13px] text-text-secondary',
                        expandedId !== e.id && 'truncate'
                      )}
                    >
                      {e.reasoning}
                    </Td>
                    <Td>
                      <div className="flex flex-wrap gap-1.5">
                        {e.citations.map((c, i) => {
                          const route = CITATION_ROUTE[c.type]
                          return (
                            <button
                              key={i}
                              onClick={(ev) => {
                                ev.stopPropagation()
                                if (route) navigate(route(c.id))
                              }}
                              className="mono rounded bg-accent-blue/10 px-1.5 py-0.5 text-[10.5px] text-accent-blue hover:bg-accent-blue/20"
                            >
                              {c.section ? `${c.type} ${c.section}` : c.type}
                            </button>
                          )
                        })}
                      </div>
                    </Td>
                  </Tr>
                ))}
              </tbody>
            </Table>
          </Card>
        </>
      )}
    </div>
  )
}
