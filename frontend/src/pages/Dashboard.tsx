import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ScrollText, Volume2 } from 'lucide-react'
import { PageHeader } from '@/components/layout/PageHeader'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { MetricCard } from '@/components/ui/MetricCard'
import { Button } from '@/components/ui/Button'
import { Skeleton } from '@/components/ui/Skeleton'
import { ErrorState } from '@/components/ui/ErrorState'
import { getDashboard } from '@/api/dashboard'
import { getAuditEvents } from '@/api/audit'
import type { AuditEvent, DashboardData } from '@/api/types'
import { formatDate } from '@/lib/utils'

const ACTION_LABEL: Record<string, string> = {
  clause_classified: 'RISK FLAG',
  contract_scored: 'SCORE',
  ghostpo_computed: 'WATCHLIST',
  vendor_scored: 'VENDOR EVAL',
  collusion_flagged: 'COLLUSION',
}

export default function Dashboard() {
  const navigate = useNavigate()
  const [dashboard, setDashboard] = useState<DashboardData | null>(null)
  const [error, setError] = useState(false)
  const [events, setEvents] = useState<AuditEvent[] | null>(null)

  function load() {
    setError(false)
    setDashboard(null)
    getDashboard()
      .then(setDashboard)
      .catch(() => setError(true))
    getAuditEvents()
      .then(setEvents)
      .catch(() => setEvents([]))
  }

  useEffect(load, [])

  return (
    <div>
      <PageHeader
        eyebrow="Overview"
        title="Dashboard"
        description="Ghost PO engine ran on schedule against all open POs. Briefing is generated once from current scores and cached — never composed live on page load."
      />

      {error && (
        <ErrorState message="Couldn't load the dashboard." onRetry={load} />
      )}

      {!error && (
        <>
          <div className="mb-4 grid grid-cols-3 gap-4">
            {dashboard ? (
              <>
                <MetricCard
                  value={dashboard.cards.contracts_pending}
                  label="Contracts pending review"
                  sub="buildcorp_master_agreement_2026.pdf"
                  onClick={() => navigate('/upload')}
                />
                <MetricCard
                  value={dashboard.cards.po_watchlist_count}
                  label="POs on watchlist"
                  valueColor="var(--accent-red)"
                  sub="PO-1042 (87) · PO-1038 (63)"
                  onClick={() => navigate('/ghost-po')}
                />
                <MetricCard
                  value={dashboard.cards.vendor_decisions_pending}
                  label="Vendor decisions pending"
                  sub="T-2091 · structural steel"
                  onClick={() => navigate('/vendors')}
                />
              </>
            ) : (
              <>
                <Skeleton className="h-24 w-full" />
                <Skeleton className="h-24 w-full" />
                <Skeleton className="h-24 w-full" />
              </>
            )}
          </div>

          <Card className="mb-4">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Volume2 size={14} />
                Morning briefing
              </CardTitle>
            </CardHeader>
            <div className="p-4">
              {dashboard ? (
                <>
                  <p className="text-sm leading-relaxed text-text-primary">
                    {dashboard.briefing.text}
                  </p>
                  <div className="mt-3 flex flex-wrap gap-2">
                    <button
                      onClick={() => navigate('/ghost-po')}
                      className="mono rounded bg-accent-blue/10 px-2 py-1 text-[11px] text-accent-blue hover:bg-accent-blue/20"
                    >
                      PO-1042 · watchlist →
                    </button>
                    <button
                      onClick={() =>
                        navigate('/contracts/c-buildcorp-01?highlight=cl-2-1')
                      }
                      className="mono rounded bg-accent-blue/10 px-2 py-1 text-[11px] text-accent-blue hover:bg-accent-blue/20"
                    >
                      clause 2.1 · liability →
                    </button>
                    <button
                      onClick={() => navigate('/vendors')}
                      className="mono rounded bg-accent-blue/10 px-2 py-1 text-[11px] text-accent-blue hover:bg-accent-blue/20"
                    >
                      T-2091 · vendor comparison →
                    </button>
                  </div>
                </>
              ) : (
                <Skeleton className="h-12 w-full" />
              )}
            </div>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Recent activity</CardTitle>
              <Button variant="ghost" onClick={() => navigate('/audit')}>
                <ScrollText size={13} />
                Full audit trail
              </Button>
            </CardHeader>
            <div>
              {!events &&
                Array.from({ length: 3 }).map((_, i) => (
                  <Skeleton key={i} className="m-3 h-8" />
                ))}
              {events?.slice(0, 5).map((e) => (
                <div
                  key={e.id}
                  className="grid grid-cols-[150px_120px_1fr] items-center gap-3 border-b border-border px-4 py-2.5 text-xs last:border-b-0"
                >
                  <span className="mono text-text-muted">
                    {formatDate(e.timestamp)}
                  </span>
                  <span className="mono font-medium text-accent-blue">
                    {ACTION_LABEL[e.action] ?? e.action}
                  </span>
                  <span className="text-text-secondary">{e.reasoning}</span>
                </div>
              ))}
              {events?.length === 0 && (
                <div className="p-6 text-center text-sm text-text-muted">
                  No activity yet — upload a contract to get started.
                </div>
              )}
            </div>
          </Card>
        </>
      )}
    </div>
  )
}
