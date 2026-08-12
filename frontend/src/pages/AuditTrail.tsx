import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { PageHeader } from '@/components/layout/PageHeader'
import { Card } from '@/components/ui/Card'
import { Table, Th, Td, Tr } from '@/components/ui/Table'
import { Skeleton } from '@/components/ui/Skeleton'
import { ErrorState } from '@/components/ui/ErrorState'
import { getAuditEvents } from '@/api/audit'
import type { AuditEvent, AuditCitation } from '@/api/types'
import { formatDate, cn } from '@/lib/utils'
import { resolveHighlightRoute } from '@/lib/clauseLookup'

const ACTION_LABEL: Record<string, string> = {
  clause_classified: 'RISK FLAG',
  contract_scored: 'SCORE',
  ghostpo_computed: 'WATCHLIST',
  vendor_scored: 'VENDOR EVAL',
  collusion_flagged: 'COLLUSION',
  counterfactual_computed: 'COUNTERFACTUAL',
  invoice_reconciled: 'INVOICE',
  contradiction_detected: 'CONTRADICTION',
  voice_query_processed: 'VOICE QUERY',
}

// Backend's actor field is always literally "ai" (ActorType has only
// ai/user, and nothing user-triggered gets logged today) -- true, but
// "ai" for every single row tells you nothing about which of six
// different engines actually did the work. action already identifies
// that unambiguously, so derive the displayed actor from it instead of
// showing the raw enum value.
const ACTOR_LABEL: Record<string, string> = {
  clause_classified: 'Risk Engine',
  contract_scored: 'Risk Engine',
  ghostpo_computed: 'Ghost PO Engine',
  vendor_scored: 'Vendor Scoring Engine',
  collusion_flagged: 'Collusion Engine',
  counterfactual_computed: 'Counterfactual Engine',
  invoice_reconciled: 'Invoice Reconciler',
  contradiction_detected: 'Negotiation Engine',
  voice_query_processed: 'Voice Assistant',
}

const ENTITY_TYPE_LABEL: Record<string, string> = {
  contract: 'Contract',
  purchase_order: 'Purchase Order',
  vendor: 'Vendor',
  tender: 'Tender',
  invoice: 'Invoice',
  voice_session: 'Voice Session',
}

interface NormalizedCitation {
  label: string
  route: string | null
}

// Every engine that calls log_action() writes its own citations shape (see
// AuditCitation's own comment in api/types.ts) -- this is what actually
// reconciles all five real shapes into one readable, and where possible
// clickable, label instead of the raw JSON blob. Duck-typed on whichever
// fields are actually present rather than a `kind` discriminant, since
// none of the five shapes carry one.
function normalizeCitation(c: AuditCitation): NormalizedCitation {
  // counterfactual_computed: {id, type: "vendor", role: "winner"|"runner_up"}
  // -- both citations share type "vendor", which is what "vendor vendor"
  // was: role is what actually distinguishes them.
  if (typeof c.role === 'string' && typeof c.id === 'string') {
    return { label: `vendor (${c.role.replace('_', ' ')})`, route: null }
  }
  // vendor_scored: {criterion, score, confidence, cited_clause_id}. No
  // type/id at all -- criterion is the only human-meaningful label here,
  // and it's only navigable when this specific criterion cited a clause.
  if (typeof c.criterion === 'string') {
    const clauseId = c.cited_clause_id
    return {
      label: typeof c.score === 'number' ? `${c.criterion} (${c.score.toFixed(1)})` : c.criterion,
      route:
        typeof clauseId === 'string'
          ? `/contracts/20000000-0000-0000-0000-000000000001?highlight=${clauseId}`
          : null,
    }
  }
  // contradiction_detected (negotiation sim): {section, clause_id} -- no
  // "type" field, uses clause_id instead of id.
  if (typeof c.clause_id === 'string') {
    return {
      label: c.section ? `clause ${c.section}` : 'clause',
      route: `/contracts/20000000-0000-0000-0000-000000000001?highlight=${c.clause_id}`,
    }
  }
  // voice_query_processed: {entity_id} only -- no type, so no route can be
  // built (we don't know what kind of thing this id refers to).
  if (typeof c.entity_id === 'string') {
    return { label: `ref ${c.entity_id.slice(0, 8)}`, route: null }
  }
  // ghostpo_computed / invoice_reconciled: {type, id, ...}. The common
  // case, and the only one the old code actually handled correctly.
  if (typeof c.type === 'string' && typeof c.id === 'string') {
    const label = c.section ? `${c.type} ${c.section}` : `${c.type} ${c.id.slice(0, 8)}`
    if (c.type === 'clause') {
      return { label, route: `/contracts/20000000-0000-0000-0000-000000000001?highlight=${c.id}` }
    }
    if (c.type === 'contract') {
      return { label, route: `/contracts/${c.id}` }
    }
    if (c.type === 'purchase_order') {
      return { label, route: '/ghost-po' }
    }
    if (c.type === 'cluster') {
      return { label, route: '/collusion' }
    }
    return { label, route: null }
  }
  return { label: 'reference', route: null }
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

  // entity_type is the log row's own field (contract/purchase_order/vendor/
  // tender/invoice/voice_session -- 6 real values). The old code built this
  // from citations[].type instead, which most rows don't even have (see
  // normalizeCitation's comment on the five different citation shapes) --
  // that's why the dropdown only ever showed "vendor" and nothing else.
  const entityTypes = useMemo(() => {
    if (!events) return []
    return Array.from(new Set(events.map((e) => e.entity_type))).sort()
  }, [events])

  const filtered = useMemo(() => {
    if (!events) return []
    if (entityFilter === 'all') return events
    return events.filter((e) => e.entity_type === entityFilter)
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
                  {ENTITY_TYPE_LABEL[t] ?? t}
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
                    <Td className="mono text-xs">{ACTOR_LABEL[e.action] ?? 'Meridian AI'}</Td>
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
                        {e.citations.length === 0 && (
                          <span className="text-[10.5px] text-text-muted">&mdash;</span>
                        )}
                        {e.citations.map((c, i) => {
                          const { label, route } = normalizeCitation(c)
                          return (
                            <button
                              key={i}
                              disabled={!route}
                              onClick={async (ev) => {
                                ev.stopPropagation()
                                if (route) navigate(await resolveHighlightRoute(route))
                              }}
                              className={cn(
                                'mono rounded px-1.5 py-0.5 text-[10.5px]',
                                route
                                  ? 'bg-accent-blue/10 text-accent-blue hover:bg-accent-blue/20 cursor-pointer'
                                  : 'bg-bg-elevated text-text-muted cursor-default'
                              )}
                            >
                              {label}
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
