import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { RefreshCw, Scale, Users } from 'lucide-react'
import { PageHeader } from '@/components/layout/PageHeader'
import { Card } from '@/components/ui/Card'
import { RadarChart } from '@/components/charts/RadarChart'
import { CounterfactualSlider } from '@/components/contract/CounterfactualSlider'
import { ErrorState } from '@/components/ui/ErrorState'
import { compareVendors, listVendors } from '@/api/vendors'
import type { VendorComparisonData } from '@/api/types'
import { CRITERION_LABELS } from '@/lib/constants'
import { resolveHighlightRoute } from '@/lib/clauseLookup'
import { cn } from '@/lib/utils'

// 5 distinct colors -- enough for the full-roster view; a pairwise
// comparison only ever needs the first 2, but reuses the same palette so a
// given vendor doesn't change color between the two views.
const RADAR_COLORS = ['#4D9EFF', '#FF9500', '#00C851', '#E94BE0', '#FFD23F']

const DEMO_TENDER_ID = '00000000-0000-0000-0000-000000000020'

// sessionStorage, not a module-level variable -- a plain in-memory variable
// only survives client-side route navigation, not a full page reload/tab
// refresh, which is exactly the "why does elapsed reset to 0" report: it
// still reset on refresh even after the first cache fix. sessionStorage
// survives reloads within the same tab (cleared only when the tab closes),
// matching what "I just want to come back and see it" actually expects.
// compareVendors() is a genuinely expensive live call (5 vendors x 4 real
// Gemini calls each, 1.5-3 min for the full roster), so re-running it from
// scratch on every reload/back-navigation was the real bug.
function loadCached(key: string): VendorComparisonData | null {
  try {
    const raw = sessionStorage.getItem(key)
    return raw ? (JSON.parse(raw) as VendorComparisonData) : null
  } catch {
    return null
  }
}
function saveCached(key: string, data: VendorComparisonData) {
  try {
    sessionStorage.setItem(key, JSON.stringify(data))
  } catch {
    // sessionStorage can throw in private-browsing/quota-exceeded cases --
    // losing the cache just means the next visit re-fetches, not a crash.
  }
}

function totalScore(scores: Record<string, number>) {
  return Object.values(scores).reduce((sum, v) => sum + v, 0)
}

interface LoadingCardProps {
  vendorCount: number
  elapsed: number
}

function LoadingCard({ vendorCount, elapsed }: LoadingCardProps) {
  const callCount = vendorCount * 5
  return (
    <Card className="flex flex-col items-center gap-4 p-12 text-center">
      <div className="relative flex h-14 w-14 items-center justify-center">
        <span className="absolute inset-0 animate-ping rounded-full bg-accent-blue/20" />
        <Scale size={26} className="relative text-accent-blue animate-pulse" />
      </div>
      <div className="text-sm font-semibold text-text-primary">
        Scoring {vendorCount} vendor{vendorCount === 1 ? '' : 's'} live with Gemini 2.5 Flash&hellip; {elapsed}s
      </div>
      <div className="max-w-md text-xs leading-relaxed text-text-muted">
        Each vendor is graded fresh, one after another, against all five criteria
        below, with citations back to the actual contract clauses. That&rsquo;s ~
        {callCount} real model calls, so this can take a while, not seconds. Once
        done, the result is kept for the rest of this browser tab (including
        across a page reload) — a &ldquo;Recompare&rdquo; button lets you force a
        fresh run on demand.
      </div>
      <div className="mt-2 flex flex-wrap items-center justify-center gap-2">
        {Object.entries(CRITERION_LABELS).map(([key, label], i) => (
          <span
            key={key}
            className="mono animate-pulse rounded-full border border-border bg-bg-elevated px-3 py-1 text-[11px] text-text-secondary"
            style={{ animationDelay: `${i * 0.15}s` }}
          >
            {label}
          </span>
        ))}
      </div>
    </Card>
  )
}

// Cards + radar + counterfactual sliders for one comparison result --
// shared by both the "all vendors" and "pick two" views so the pairwise
// mode gets the exact same radar chart / slider machinery, not a stripped
// -down copy. Mounted with a `key` tied to the vendor set so switching
// which pair is selected always starts this panel's local state fresh.
function ComparisonPanel({ data }: { data: VendorComparisonData }) {
  const navigate = useNavigate()
  const [expandedId, setExpandedId] = useState<string | null>(null)
  const [lastTouched, setLastTouched] = useState<string | null>(null)

  const leader = useMemo(
    () =>
      [...data.ranked_vendors].sort(
        (a, b) => totalScore(b.scores) - totalScore(a.scores)
      )[0],
    [data]
  )
  const [adjusted, setAdjusted] = useState<Record<string, number>>({
    ...leader.scores,
  })

  const rankedForDisplay = useMemo(() => {
    return [...data.ranked_vendors]
      .map((v) => ({
        ...v,
        liveTotal:
          v.vendor_id === leader.vendor_id ? totalScore(adjusted) : totalScore(v.scores),
      }))
      .sort((a, b) => b.liveTotal - a.liveTotal)
  }, [data, leader, adjusted])

  const resultText = useMemo(() => {
    const runnerUp = data.ranked_vendors.find((v) => v.vendor_id !== leader.vendor_id)
    if (!runnerUp) return ''
    const leaderTotal = totalScore(adjusted)
    const runnerTotal = totalScore(runnerUp.scores)
    if (leaderTotal > runnerTotal) {
      if (!lastTouched)
        return data.counterfactual?.explanation ?? `${leader.vendor_name} currently leads.`
      const baseline = leader.scores[lastTouched]
      const current = adjusted[lastTouched]
      const delta = current - baseline
      if (Math.abs(delta) < 0.05)
        return `${leader.vendor_name} currently leads ${runnerUp.vendor_name}.`
      return `${leader.vendor_name} still leads — ${CRITERION_LABELS[lastTouched] ?? lastTouched} score ${
        delta > 0 ? 'up' : 'down'
      } ${Math.abs(delta).toFixed(1)}, but not enough to flip the ranking.`
    }
    return `Ranking flipped: ${runnerUp.vendor_name} would now win${
      lastTouched
        ? ` — ${leader.vendor_name}'s ${CRITERION_LABELS[lastTouched] ?? lastTouched} score dropped to ${adjusted[lastTouched].toFixed(1)}.`
        : '.'
    }`
  }, [data, leader, adjusted, lastTouched])

  return (
    <>
      <div className="mb-5 flex gap-4">
        {rankedForDisplay.map((v, i) => (
          <Card
            key={v.vendor_id}
            className={cn(
              'relative flex-1 cursor-pointer overflow-hidden p-4 transition-all duration-300 hover:-translate-y-0.5',
              i === 0 ? 'border-accent-blue/50 shadow-glow-blue' : 'hover:border-accent-blue/30'
            )}
            style={{ order: i }}
            onClick={() => setExpandedId(expandedId === v.vendor_id ? null : v.vendor_id)}
          >
            {i === 0 && <div className="absolute inset-x-0 top-0 h-0.5 bg-brand-gradient" />}
            <div className="flex items-center justify-between">
              <span className="text-base font-semibold text-text-primary">{v.vendor_name}</span>
              {i === 0 && (
                <span className="mono inline-flex items-center gap-1 rounded bg-brand-gradient px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-white">
                  Recommended
                </span>
              )}
            </div>
            <div className="mono mt-1 text-2xl font-bold tabular-nums">{v.liveTotal.toFixed(1)}</div>
            {expandedId === v.vendor_id && (
              <p className="mt-2 text-xs leading-relaxed text-text-secondary">
                {v.reasoning}
                {v.cited_clause_id && (
                  <button
                    onClick={async (e) => {
                      e.stopPropagation()
                      navigate(
                        await resolveHighlightRoute(
                          `/contracts/20000000-0000-0000-0000-000000000001?highlight=${v.cited_clause_id}`
                        )
                      )
                    }}
                    className="mono ml-1.5 rounded bg-accent-blue/10 px-1.5 py-0.5 text-[10.5px] text-accent-blue hover:bg-accent-blue/20"
                  >
                    clause →
                  </button>
                )}
              </p>
            )}
          </Card>
        ))}
      </div>

      <Card className="mb-5 flex justify-center p-5">
        <RadarChart
          vendors={data.ranked_vendors.map((v) =>
            v.vendor_id === leader.vendor_id ? { ...v, scores: adjusted } : v
          )}
          colors={RADAR_COLORS}
        />
      </Card>

      <CounterfactualSlider
        vendorName={leader.vendor_name}
        criteria={Object.keys(leader.scores)}
        values={adjusted}
        dirty={JSON.stringify(adjusted) !== JSON.stringify(leader.scores)}
        onChange={(criterion, value) => {
          setLastTouched(criterion)
          setAdjusted((prev) => ({ ...prev, [criterion]: value }))
        }}
        onReset={() => {
          setAdjusted({ ...leader.scores })
          setLastTouched(null)
        }}
        resultText={resultText}
      />
    </>
  )
}

export default function VendorComparison() {
  const [mode, setMode] = useState<'all' | 'pair'>('all')

  // -- All-vendor mode (existing behavior) --
  const [data, setData] = useState<VendorComparisonData | null>(() => loadCached('all'))
  const [error, setError] = useState(false)
  const [elapsed, setElapsed] = useState(0)

  function load() {
    setError(false)
    setData(null)
    setElapsed(0)
    listVendors()
      .then((vendors) => compareVendors(DEMO_TENDER_ID, vendors.map((v) => v.id)))
      .then((res) => {
        saveCached('all', res)
        setData(res)
      })
      .catch(() => setError(true))
  }

  useEffect(() => {
    if (!loadCached('all')) load()
  }, [])

  useEffect(() => {
    if (data) return
    const t = setInterval(() => setElapsed((s) => s + 1), 1000)
    return () => clearInterval(t)
  }, [data])

  // -- Pairwise mode --
  const [vendorList, setVendorList] = useState<{ id: string; name: string }[]>([])
  const [vendorA, setVendorA] = useState('')
  const [vendorB, setVendorB] = useState('')
  const [pairData, setPairData] = useState<VendorComparisonData | null>(null)
  const [pairError, setPairError] = useState(false)
  const [pairLoading, setPairLoading] = useState(false)
  const [pairElapsed, setPairElapsed] = useState(0)

  useEffect(() => {
    listVendors().then((vendors) => {
      setVendorList(vendors)
      if (vendors.length >= 2) {
        setVendorA(vendors[0].id)
        setVendorB(vendors[1].id)
      }
    })
  }, [])

  useEffect(() => {
    if (!pairLoading) return
    const t = setInterval(() => setPairElapsed((s) => s + 1), 1000)
    return () => clearInterval(t)
  }, [pairLoading])

  function pairCacheKey(a: string, b: string) {
    return `pair:${[a, b].sort().join(',')}`
  }

  function runPairCompare() {
    if (!vendorA || !vendorB || vendorA === vendorB) return
    const key = pairCacheKey(vendorA, vendorB)
    const cached = loadCached(key)
    if (cached) {
      setPairData(cached)
      setPairError(false)
      return
    }
    setPairData(null)
    setPairError(false)
    setPairLoading(true)
    setPairElapsed(0)
    compareVendors(DEMO_TENDER_ID, [vendorA, vendorB])
      .then((res) => {
        saveCached(key, res)
        setPairData(res)
      })
      .catch(() => setPairError(true))
      .finally(() => setPairLoading(false))
  }

  // Restore a cached pair result the moment both selectors already point at
  // a pair that's been compared before, so switching back to a previously
  // -run pair is instant instead of re-prompting for a fresh compare.
  useEffect(() => {
    if (!vendorA || !vendorB || vendorA === vendorB) {
      setPairData(null)
      return
    }
    const cached = loadCached(pairCacheKey(vendorA, vendorB))
    setPairData(cached)
  }, [vendorA, vendorB])

  const modeToggle = (
    <div className="mono flex items-center gap-1 rounded-lg border border-border bg-bg-elevated p-1 text-xs font-medium">
      <button
        onClick={() => setMode('all')}
        className={cn(
          'rounded px-3 py-1.5 transition-colors',
          mode === 'all' ? 'bg-accent-blue text-white' : 'text-text-secondary hover:text-text-primary'
        )}
      >
        All vendors
      </button>
      <button
        onClick={() => setMode('pair')}
        className={cn(
          'flex items-center gap-1.5 rounded px-3 py-1.5 transition-colors',
          mode === 'pair' ? 'bg-accent-blue text-white' : 'text-text-secondary hover:text-text-primary'
        )}
      >
        <Users size={13} />
        Compare two
      </button>
    </div>
  )

  if (mode === 'all') {
    if (error) {
      return (
        <div>
          <PageHeader eyebrow="Pre-signature · Mode 1" title="Vendor Comparison" actions={modeToggle} />
          <ErrorState message="Couldn't load the vendor comparison." onRetry={load} />
        </div>
      )
    }
    if (!data) {
      return (
        <div>
          <PageHeader
            eyebrow="Pre-signature · Mode 1"
            title="Vendor Comparison"
            description="Vendors ranked by weighted score across five criteria. Every score cites its source."
            actions={modeToggle}
          />
          <LoadingCard vendorCount={vendorList.length || 5} elapsed={elapsed} />
        </div>
      )
    }
    return (
      <div>
        <PageHeader
          eyebrow="Pre-signature · Mode 1"
          title="Vendor Comparison"
          description="Vendors ranked by weighted score across five criteria. Every score cites its source. New vendors show up here automatically the next time this runs — every vendor in the system is included, not a fixed list."
          actions={
            <div className="flex items-center gap-3">
              {modeToggle}
              <button
                onClick={load}
                className="mono flex items-center gap-1.5 rounded-lg border border-border bg-bg-elevated px-3 py-1.5 text-xs font-medium text-text-secondary hover:text-text-primary"
              >
                <RefreshCw size={13} />
                Recompare now
              </button>
            </div>
          }
        />
        <ComparisonPanel key="all" data={data} />
      </div>
    )
  }

  // -- Pairwise mode render --
  return (
    <div>
      <PageHeader
        eyebrow="Pre-signature · Mode 1"
        title="Vendor Comparison"
        description="Pick any two vendors to compare head-to-head — same live scoring, radar chart, and counterfactual sliders as the full roster view, just scoped to two."
        actions={modeToggle}
      />

      <Card className="mb-5 flex flex-wrap items-end gap-4 p-4">
        <div className="flex flex-col gap-1.5">
          <span className="mono text-[10.5px] uppercase tracking-wider text-text-muted">Vendor A</span>
          <select
            value={vendorA}
            onChange={(e) => setVendorA(e.target.value)}
            className="mono rounded-lg border border-border bg-bg-elevated px-2.5 py-1.5 text-xs text-text-primary"
          >
            {vendorList.map((v) => (
              <option key={v.id} value={v.id}>
                {v.name}
              </option>
            ))}
          </select>
        </div>
        <div className="flex flex-col gap-1.5">
          <span className="mono text-[10.5px] uppercase tracking-wider text-text-muted">Vendor B</span>
          <select
            value={vendorB}
            onChange={(e) => setVendorB(e.target.value)}
            className="mono rounded-lg border border-border bg-bg-elevated px-2.5 py-1.5 text-xs text-text-primary"
          >
            {vendorList.map((v) => (
              <option key={v.id} value={v.id}>
                {v.name}
              </option>
            ))}
          </select>
        </div>
        <button
          onClick={runPairCompare}
          disabled={!vendorA || !vendorB || vendorA === vendorB || pairLoading}
          className="mono rounded-lg bg-accent-blue px-4 py-1.5 text-xs font-semibold text-white disabled:opacity-50"
        >
          {pairLoading ? 'Comparing…' : 'Compare'}
        </button>
        {vendorA === vendorB && (
          <span className="text-xs text-accent-red">Pick two different vendors.</span>
        )}
      </Card>

      {pairError && (
        <ErrorState message="Couldn't compare these vendors." onRetry={runPairCompare} />
      )}
      {!pairError && pairLoading && <LoadingCard vendorCount={2} elapsed={pairElapsed} />}
      {!pairError && !pairLoading && pairData && (
        <ComparisonPanel key={pairCacheKey(vendorA, vendorB)} data={pairData} />
      )}
      {!pairError && !pairLoading && !pairData && (
        <div className="rounded-2xl border border-dashed border-border p-10 text-center text-sm text-text-muted">
          Pick two vendors above and click Compare.
        </div>
      )}
    </div>
  )
}
