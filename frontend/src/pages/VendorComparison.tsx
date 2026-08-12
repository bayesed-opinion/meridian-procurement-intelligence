import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { RefreshCw, Scale } from 'lucide-react'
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

// 5 distinct colors, one per seeded vendor -- the old 3-color palette
// wrapped via `colors[i % colors.length]` in RadarChart, so vendors 4 and 5
// silently reused vendor 1 and 2's colors and were indistinguishable on the
// chart. Needs to stay >= the vendor count for the legend to mean anything.
const RADAR_COLORS = ['#4D9EFF', '#FF9500', '#00C851', '#E94BE0', '#FFD23F']

// Module-level, not component state, so it survives unmount/remount when
// the user navigates away and back -- compareVendors() is a genuinely
// expensive live call (5 vendors x 4 real Gemini calls each, 1.5-3 min),
// and re-running it from scratch on every innocent back-navigation was the
// actual bug the "elapsed resets to 0" report was pointing at, not the
// timer display itself. Mirrors the "cache + explicit recompute" pattern
// already used for Ghost PO's watchlist.
let cachedComparison: VendorComparisonData | null = null

function totalScore(scores: Record<string, number>) {
  return Object.values(scores).reduce((sum, v) => sum + v, 0)
}

export default function VendorComparison() {
  const navigate = useNavigate()
  const [data, setData] = useState<VendorComparisonData | null>(cachedComparison)
  const [error, setError] = useState(false)
  const [expandedId, setExpandedId] = useState<string | null>(null)
  const [adjusted, setAdjusted] = useState<Record<string, number> | null>(
    cachedComparison
      ? {
          ...[...cachedComparison.ranked_vendors].sort(
            (a, b) => totalScore(b.scores) - totalScore(a.scores)
          )[0].scores,
        }
      : null
  )
  const [lastTouched, setLastTouched] = useState<string | null>(null)
  const [elapsed, setElapsed] = useState(0)

  function load() {
    setError(false)
    setData(null)
    setElapsed(0)
    listVendors()
      .then((vendors) =>
        compareVendors(
          '00000000-0000-0000-0000-000000000020',
          vendors.map((v) => v.id)
        )
      )
      .then((res) => {
        cachedComparison = res
        setData(res)
        const leader = [...res.ranked_vendors].sort(
          (a, b) => totalScore(b.scores) - totalScore(a.scores)
        )[0]
        if (leader) setAdjusted({ ...leader.scores })
      })
      .catch(() => setError(true))
  }

  // A cached result from an earlier visit is shown instantly (no reload,
  // no refetch) -- only run the expensive live comparison when nothing has
  // been fetched yet this session at all.
  useEffect(() => {
    if (!cachedComparison) load()
  }, [])

  // 5 vendors are scored one after another (never concurrently -- they
  // share one AsyncSession, see vendor_engine.py's compare_vendors()), each
  // running 4 real Gemini calls -- realistically 1.5-3 minutes total, not
  // the ~20-30s a single vendor alone would take. Without a ticking timer,
  // anything past 30s reads as frozen exactly like the old upload-progress
  // bug did.
  useEffect(() => {
    if (data) return
    const t = setInterval(() => setElapsed((s) => s + 1), 1000)
    return () => clearInterval(t)
  }, [data])

  const leader = useMemo(() => {
    if (!data) return null
    return [...data.ranked_vendors].sort(
      (a, b) => totalScore(b.scores) - totalScore(a.scores)
    )[0]
  }, [data])

  const rankedForDisplay = useMemo(() => {
    if (!data || !leader || !adjusted) {
      return (data?.ranked_vendors ?? []).map((v) => ({
        ...v,
        liveTotal: totalScore(v.scores),
      }))
    }
    return [...data.ranked_vendors]
      .map((v) => ({
        ...v,
        liveTotal:
          v.vendor_id === leader.vendor_id
            ? totalScore(adjusted)
            : totalScore(v.scores),
      }))
      .sort((a, b) => b.liveTotal - a.liveTotal)
  }, [data, leader, adjusted])

  const resultText = useMemo(() => {
    if (!data || !leader || !adjusted) return ''
    const runnerUp = data.ranked_vendors.find(
      (v) => v.vendor_id !== leader.vendor_id
    )
    if (!runnerUp) return ''
    const leaderTotal = totalScore(adjusted)
    const runnerTotal = totalScore(runnerUp.scores)
    if (leaderTotal > runnerTotal) {
      if (!lastTouched)
        return (
          data.counterfactual?.explanation ??
          `${leader.vendor_name} currently leads.`
        )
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

  if (error) {
    return (
      <div>
        <PageHeader
          eyebrow="Pre-signature · Mode 1"
          title="Vendor Comparison"
        />
        <ErrorState
          message="Couldn't load the vendor comparison."
          onRetry={load}
        />
      </div>
    )
  }

  if (!data || !leader) {
    // Every vendor is scored live (5 vendors x 5 criteria, no caching --
    // see api/vendors.py's own comment on why), and vendors are graded one
    // after another rather than in parallel, so this realistically takes
    // 1.5-3 minutes end to end. A generic gray skeleton looked
    // indistinguishable from a frozen/broken page for that long; this
    // instead says plainly what's actually happening, shows a live elapsed
    // timer as visible proof of life, and which real criteria are being
    // graded, rather than faking a progress percentage this endpoint
    // doesn't report.
    return (
      <div>
        <PageHeader
          eyebrow="Pre-signature · Mode 1"
          title="Vendor Comparison"
          description="Vendors ranked by weighted score across five criteria. Every score cites its source."
        />
        <Card className="flex flex-col items-center gap-4 p-12 text-center">
          <div className="relative flex h-14 w-14 items-center justify-center">
            <span className="absolute inset-0 animate-ping rounded-full bg-accent-blue/20" />
            <Scale size={26} className="relative text-accent-blue animate-pulse" />
          </div>
          <div className="text-sm font-semibold text-text-primary">
            Scoring every vendor live with Gemini 2.5 Flash&hellip; {elapsed}s
          </div>
          <div className="max-w-md text-xs leading-relaxed text-text-muted">
            Each of the 5 vendors is graded fresh, one after another, against all
            five criteria below, with citations back to the actual contract
            clauses. That&rsquo;s ~25 real model calls, so this typically takes
            1.5&ndash;3 minutes, not seconds. Once done, the result is kept for the
            rest of this browser session — leaving and coming back won&rsquo;t
            re-run it; a &ldquo;Recompare now&rdquo; button lets you force a fresh
            run on demand.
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
      </div>
    )
  }

  return (
    <div>
      <PageHeader
        eyebrow="Pre-signature · Mode 1"
        title="Vendor Comparison"
        description="Vendors ranked by weighted score across five criteria. Every score cites its source."
        actions={
          <button
            onClick={load}
            className="mono flex items-center gap-1.5 rounded-lg border border-border bg-bg-elevated px-3 py-1.5 text-xs font-medium text-text-secondary hover:text-text-primary"
          >
            <RefreshCw size={13} />
            Recompare now
          </button>
        }
      />

      <div className="mb-5 flex gap-4">
        {rankedForDisplay.map((v, i) => (
          <Card
            key={v.vendor_id}
            className={cn(
              'relative flex-1 cursor-pointer overflow-hidden p-4 transition-all duration-300 hover:-translate-y-0.5',
              i === 0
                ? 'border-accent-blue/50 shadow-glow-blue'
                : 'hover:border-accent-blue/30'
            )}
            style={{ order: i }}
            onClick={() =>
              setExpandedId(expandedId === v.vendor_id ? null : v.vendor_id)
            }
          >
            {i === 0 && (
              <div className="absolute inset-x-0 top-0 h-0.5 bg-brand-gradient" />
            )}
            <div className="flex items-center justify-between">
              <span className="text-base font-semibold text-text-primary">
                {v.vendor_name}
              </span>
              {i === 0 && (
                <span className="mono inline-flex items-center gap-1 rounded bg-brand-gradient px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-white">
                  Recommended
                </span>
              )}
            </div>
            <div className="mono mt-1 text-2xl font-bold tabular-nums">
              {v.liveTotal.toFixed(1)}
            </div>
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
            v.vendor_id === leader.vendor_id && adjusted
              ? { ...v, scores: adjusted }
              : v
          )}
          colors={RADAR_COLORS}
        />
      </Card>

      {adjusted && (
        <CounterfactualSlider
          vendorName={leader.vendor_name}
          criteria={Object.keys(leader.scores)}
          values={adjusted}
          dirty={JSON.stringify(adjusted) !== JSON.stringify(leader.scores)}
          onChange={(criterion, value) => {
            setLastTouched(criterion)
            setAdjusted((prev) => ({
              ...(prev ?? leader.scores),
              [criterion]: value,
            }))
          }}
          onReset={() => {
            setAdjusted({ ...leader.scores })
            setLastTouched(null)
          }}
          resultText={resultText}
        />
      )}
    </div>
  )
}
