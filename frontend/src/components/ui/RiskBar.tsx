import { useEffect, useState } from 'react'
import { riskColorVar } from '@/lib/utils'

interface RiskBarProps {
  score: number
  width?: number
  showValue?: boolean
}

export function RiskBar({
  score,
  width = 100,
  showValue = true,
}: RiskBarProps) {
  const color = riskColorVar(score)
  const clamped = Math.min(100, Math.max(0, score))
  const [fill, setFill] = useState(0)

  useEffect(() => {
    const t = requestAnimationFrame(() => setFill(clamped))
    return () => cancelAnimationFrame(t)
  }, [clamped])

  return (
    <div className="flex items-center gap-2.5">
      <div
        className="h-1.5 overflow-hidden rounded-full bg-bg-elevated"
        style={{ width }}
      >
        <div
          className="h-full rounded-full transition-all duration-700 ease-spring"
          style={{
            width: `${fill}%`,
            background: `linear-gradient(90deg, ${color}99, ${color})`,
            boxShadow: `0 0 8px 0 ${color}80`,
          }}
        />
      </div>
      {showValue && (
        <span
          className="mono text-sm font-semibold tabular-nums"
          style={{ color }}
        >
          {score}
        </span>
      )}
    </div>
  )
}
