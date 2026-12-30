import { tierColorVar } from '@/lib/utils'
import type { RiskTier } from '@/api/types'

const TIER_BG: Record<string, string> = {
  high: 'rgba(255,77,77,0.12)',
  medium: 'rgba(255,149,0,0.12)',
  low: 'rgba(0,200,81,0.12)',
  none: 'rgba(148,163,184,0.1)',
  unscored: 'rgba(148,163,184,0.1)',
}

export function RiskCard({ tier }: { tier: RiskTier | string }) {
  const color = tierColorVar(tier)
  return (
    <span
      className="mono inline-flex items-center gap-1 rounded px-2 py-0.5 text-[10.5px] font-semibold uppercase tracking-wide transition-shadow duration-200"
      style={{
        color,
        background: TIER_BG[tier] ?? TIER_BG.none,
        boxShadow: `0 0 0 1px color-mix(in srgb, ${color} 20%, transparent)`,
      }}
    >
      {tier === 'high' && (
        <span
          className="h-1 w-1 animate-glow-pulse rounded-full"
          style={{ background: color }}
        />
      )}
      {tier}
    </span>
  )
}
