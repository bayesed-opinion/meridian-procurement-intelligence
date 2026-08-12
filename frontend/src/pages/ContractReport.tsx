import { useEffect, useState } from 'react'
import { useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { FileText, Download } from 'lucide-react'
import { PageHeader } from '@/components/layout/PageHeader'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { RiskScore } from '@/components/contract/RiskScore'
import { ClauseList } from '@/components/contract/ClauseList'
import { DocumentViewer } from '@/components/contract/DocumentViewer'
import { RiskBarChart } from '@/components/charts/RiskBarChart'
import { ErrorState } from '@/components/ui/ErrorState'
import { Skeleton } from '@/components/ui/Skeleton'
import { getContractReport } from '@/api/contracts'
import type { ContractReportData } from '@/api/types'
import { CATEGORY_LABELS } from '@/lib/constants'
import { generateReportPdf } from '@/lib/generateReportPdf'
import { tierColorVar } from '@/lib/utils'

export default function ContractReport() {
  const navigate = useNavigate()
  const { contractId } = useParams<{ contractId: string }>()
  const [searchParams] = useSearchParams()
  const [report, setReport] = useState<ContractReportData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(false)
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [pulseId, setPulseId] = useState<string | null>(null)

  function load() {
    if (!contractId) return
    setLoading(true)
    setError(false)
    getContractReport(contractId)
      .then((data) => {
        setReport(data)
        setLoading(false)
      })
      .catch(() => {
        setError(true)
        setLoading(false)
      })
  }

  useEffect(load, [contractId])

  useEffect(() => {
    const target = searchParams.get('highlight')
    if (!target || !report) return
    // `highlight` is usually a human section number now ("2.1") rather than
    // a raw clause UUID (see lib/clauseLookup.ts) -- ClauseList/DocumentViewer
    // key off the actual clause_id though, so resolve whichever form the
    // param is in back to the real id. Falls back to `target` itself so an
    // old-style UUID link (or a failed lookup) still highlights correctly.
    const clause = report.clauses.find(
      (c) => c.section_number === target || c.clause_id === target
    )
    const resolvedId = clause ? clause.clause_id : target
    setSelectedId(resolvedId)
    setPulseId(resolvedId)
    const t = setTimeout(() => setPulseId(null), 2500)
    return () => clearTimeout(t)
  }, [searchParams, report])

  return (
    <div className="space-y-6 pb-12 animate-fade-in">
      <PageHeader
        eyebrow="Pre-signature · Mode 1"
        title="Contract Risk Report"
        description={report ? report.filename : 'Loading contract…'}
        actions={
          <div className="flex items-center gap-3">
            {report && (
              <Button variant="secondary" onClick={() => generateReportPdf(report)}>
                <Download size={14} />
                Download Report
              </Button>
            )}
            <Button variant="secondary" onClick={() => navigate('/upload')}>
              <FileText size={14} />
              New Contract
            </Button>
          </div>
        }
      />

      {error && (
        <ErrorState
          message="Couldn't load this contract report."
          onRetry={load}
        />
      )}

      {!error && (
        <>
          <div className="mb-4 grid grid-cols-[1fr_1.1fr] gap-4">
            <Card className="flex items-center gap-5 p-5">
              {loading || !report ? (
                <div className="flex w-full items-center gap-5">
                  <Skeleton className="h-24 w-24 rounded-full" />
                  <div className="flex-1 space-y-2">
                    <Skeleton className="h-3 w-32" />
                    <Skeleton className="h-3 w-full" />
                    <Skeleton className="h-3 w-4/5" />
                  </div>
                </div>
              ) : (
                <>
                  <RiskScore score={report.overall_risk_score} />
                  <div className="flex-1">
                    <div className="mono mb-2 text-[10.5px] uppercase tracking-wider text-text-muted">
                      Top risk drivers
                    </div>
                    {report.top_drivers.map((driver, i) => (
                      <div
                        key={driver.clause_id}
                        className="flex items-start gap-2.5 border-t border-border py-2.5 first:border-t-0"
                      >
                        <span className="mono pt-0.5 text-[11px] text-text-muted">
                          {String(i + 1).padStart(2, '0')}
                        </span>
                        <div className="flex-1">
                          <div
                            className="text-[13px] font-semibold"
                            style={{ color: tierColorVar(driver.risk_tier) }}
                          >
                            {CATEGORY_LABELS[driver.category] ??
                              driver.category}
                          </div>
                          <div className="text-xs text-text-secondary">
                            {driver.summary}
                          </div>
                        </div>
                        <button
                          onClick={() => {
                            setSelectedId(driver.clause_id)
                            setPulseId(driver.clause_id)
                            setTimeout(() => setPulseId(null), 2500)
                          }}
                          className="mono whitespace-nowrap rounded bg-accent-blue/10 px-2 py-1 text-[11px] text-accent-blue hover:bg-accent-blue/20"
                        >
                          {driver.section_number
                            ? `Clause ${driver.section_number}`
                            : 'View clause'}{' '}
                          →
                        </button>
                      </div>
                    ))}
                  </div>
                </>
              )}
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Category breakdown</CardTitle>
              </CardHeader>
              <div className="p-4">
                {loading || !report ? (
                  <Skeleton className="h-44 w-full" />
                ) : (
                  <RiskBarChart clauses={report.clauses} />
                )}
              </div>
            </Card>
          </div>

          <div className="mb-4">
            <ClauseList
              clauses={report?.clauses ?? []}
              loading={loading}
              selectedId={selectedId}
              onSelect={(id) => {
                setSelectedId(id)
                setPulseId(id)
                setTimeout(() => setPulseId(null), 2500)
              }}
            />
          </div>

          {report && !loading && (
            <DocumentViewer
              filename={report.filename}
              pageCount={Math.max(...report.clauses.map((c) => c.page), 1)}
              clauses={report.clauses}
              highlightedId={selectedId}
              pulseId={pulseId}
            />
          )}
        </>
      )}
    </div>
  )
}
