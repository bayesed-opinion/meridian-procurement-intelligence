import { useEffect, useId, useState } from 'react'
import { riskColorVar } from '@/lib/utils'

export function RiskScore({ score }: { score: number }) {
  const [v, setV] = useState(0)
  const glowId = useId()
  useEffect(() => {
    let s = 0
    const iv = setInterval(() => {
      s += 3
      if (s >= score) {
        s = score
        clearInterval(iv)
      }
      setV(s)
    }, 16)
    return () => clearInterval(iv)
  }, [score])

  const R = 64
  const C = Math.PI * R
  const offset = C - (v / 100) * C
  const color = riskColorVar(score)

  return (
    <svg
      width="170"
      height="100"
      viewBox="0 0 170 100"
      role="img"
      aria-label={`Contract risk score ${score} of 100`}
    >
      <defs>
        <filter id={glowId} x="-50%" y="-50%" width="200%" height="200%">
          <feGaussianBlur stdDeviation="4" result="blur" />
          <feMerge>
            <feMergeNode in="blur" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
      </defs>
      <path
        d={`M 21 92 A ${R} ${R} 0 0 1 149 92`}
        fill="none"
        stroke="var(--border)"
        strokeWidth="11"
        strokeLinecap="round"
      />
      <path
        d={`M 21 92 A ${R} ${R} 0 0 1 149 92`}
        fill="none"
        stroke={color}
        strokeWidth="11"
        strokeLinecap="round"
        strokeDasharray={C}
        strokeDashoffset={offset}
        filter={`url(#${glowId})`}
        style={{ transition: 'stroke-dashoffset 0.1s linear' }}
      />
      <text
        x="85"
        y="76"
        textAnchor="middle"
        className="tabular-nums"
        style={{ fill: 'var(--text-primary)', fontSize: 40, fontWeight: 700 }}
      >
        {v}
      </text>
      <text
        x="85"
        y="94"
        textAnchor="middle"
        className="mono"
        style={{
          fill: 'var(--text-muted)',
          fontSize: 10,
          letterSpacing: '0.08em',
        }}
      >
        RISK / 100
      </text>
    </svg>
  )
}
