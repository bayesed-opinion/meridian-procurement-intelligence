import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'
import type { Clause } from '@/api/types'
import { CATEGORY_LABELS } from '@/lib/constants'
import { tierColorVar } from '@/lib/utils'

interface RiskBarChartProps {
  clauses: Clause[]
}

const TIER_ORDER = ['high', 'medium', 'low', 'none'] as const

export function RiskBarChart({ clauses }: RiskBarChartProps) {
  const byCategory = new Map<
    string,
    { high: number; medium: number; low: number; none: number }
  >()
  for (const c of clauses) {
    const entry = byCategory.get(c.category) ?? {
      high: 0,
      medium: 0,
      low: 0,
      none: 0,
    }
    const tier = c.risk_tier === 'unscored' ? 'none' : c.risk_tier
    entry[tier as 'high' | 'medium' | 'low' | 'none'] += 1
    byCategory.set(c.category, entry)
  }

  const tierTotals = TIER_ORDER.map((tier) => ({
    tier,
    count: clauses.filter(
      (c) => (c.risk_tier === 'unscored' ? 'none' : c.risk_tier) === tier
    ).length,
  })).filter((d) => d.count > 0)

  return (
    <div>
      <div className="h-44">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={tierTotals}
              dataKey="count"
              nameKey="tier"
              innerRadius={45}
              outerRadius={70}
              paddingAngle={2}
            >
              {tierTotals.map((d) => (
                <Cell
                  key={d.tier}
                  fill={tierColorVar(d.tier)}
                  stroke="var(--bg-surface)"
                />
              ))}
            </Pie>
            <Tooltip
              contentStyle={{
                background: 'var(--bg-elevated)',
                border: '1px solid var(--border)',
                borderRadius: 8,
                fontSize: 12,
              }}
            />
          </PieChart>
        </ResponsiveContainer>
      </div>
      <div className="mt-2 space-y-1.5">
        {Array.from(byCategory.entries()).map(([category, tiers]) => (
          <div
            key={category}
            className="flex items-center justify-between text-xs"
          >
            <span className="text-text-secondary">
              {CATEGORY_LABELS[category] ?? category}
            </span>
            <span className="flex gap-1.5">
              {tiers.high > 0 && (
                <span style={{ color: tierColorVar('high') }}>
                  {tiers.high} high
                </span>
              )}
              {tiers.medium > 0 && (
                <span style={{ color: tierColorVar('medium') }}>
                  {tiers.medium} med
                </span>
              )}
              {tiers.low > 0 && (
                <span style={{ color: tierColorVar('low') }}>
                  {tiers.low} low
                </span>
              )}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}
