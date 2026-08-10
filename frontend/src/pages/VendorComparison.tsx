import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { PageHeader } from '@/components/layout/PageHeader'
import { Card } from '@/components/ui/Card'
import { RadarChart } from '@/components/charts/RadarChart'
import { CounterfactualSlider } from '@/components/contract/CounterfactualSlider'
import { Skeleton } from '@/components/ui/Skeleton'
import { ErrorState } from '@/components/ui/ErrorState'
import { compareVendors } from '@/api/vendors'
import type { VendorComparisonData } from '@/api/types'
import { CRITERION_LABELS } from '@/lib/constants'
import { cn } from '@/lib/utils'

const RADAR_COLORS = ['#4D9EFF', '#FF9500', '#00C851']

function totalScore(scores: Record<string, number>) {
  return Object.values(scores).reduce((sum, v) => sum + v, 0)
}

export default function VendorComparison() {
  const navigate = useNavigate()
  const [data, setData] = useState<VendorComparisonData | null>(null)
  const [error, setError] = useState(false)
  const [expandedId, setExpandedId] = useState<string | null>(null)
  const [adjusted, setAdjusted] = useState<Record<string, number> | null>(null)
  const [lastTouched, setLastTouched] = useState<string | null>(null)

  function load() {
    setError(false)
    setData(null)
    compareVendors('00000000-0000-0000-0000-000000000020', [])
      .then((res) => {
        setData(res)
        const leader = [...res.ranked_vendors].sort(
          (a, b) => totalScore(b.scores) - totalScore(a.scores)
        )[0]
        if (leader) setAdjusted({ ...leader.scores })
      })
      .catch(() => setError(true))
  }

  useEffect(load, [])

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
    return (
      <div>
        <PageHeader
          eyebrow="Pre-signature · Mode 1"
          title="Vendor Comparison"
          description="Vendors ranked by weighted score across five criteria. Every score cites its source."
        />
        <div className="mb-5 flex gap-4">
          <Skeleton className="h-28 flex-1" />
          <Skeleton className="h-28 flex-1" />
        </div>
        <Skeleton className="h-64 w-full" />
      </div>
    )
  }

  return (
    <div>
      <PageHeader
        eyebrow="Pre-signature · Mode 1"
        title="Vendor Comparison"
        description="Vendors ranked by weighted score across five criteria. Every score cites its source."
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
                    onClick={(e) => {
                      e.stopPropagation()
                      navigate(
                        `/contracts/20000000-0000-0000-0000-000000000001?highlight=${v.cited_clause_id}`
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
        <RadarChart vendors={data.ranked_vendors} colors={RADAR_COLORS} />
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
