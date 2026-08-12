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

  // R=64 (endpoints at x=21/149, baseline y=92) previously put the arc's
  // stroke as close as ~1.7px from the number text's top corners -- fine
  // for a short 2-digit score, but a decimal score ("78.5", wider) pushed
  // the number's corners far enough out that they visibly touched the arc.
  // A bigger radius pulls the arc's side curve-down points further away
  // from the number regardless of how wide the formatted score is.
  const R = 76
  const C = Math.PI * R
  const offset = C - (v / 100) * C
  const color = riskColorVar(score)
  const CX = 85
  const BASELINE_Y = 92

  return (
    <svg
      width="170"
      height="120"
      viewBox="0 0 170 120"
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
        d={`M ${CX - R} ${BASELINE_Y} A ${R} ${R} 0 0 1 ${CX + R} ${BASELINE_Y}`}
        fill="none"
        stroke="var(--border)"
        strokeWidth="11"
        strokeLinecap="round"
      />
      <path
        d={`M ${CX - R} ${BASELINE_Y} A ${R} ${R} 0 0 1 ${CX + R} ${BASELINE_Y}`}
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
        x={CX}
        y="80"
        textAnchor="middle"
        className="tabular-nums"
        style={{ fill: 'var(--text-primary)', fontSize: 34, fontWeight: 700 }}
      >
        {v}
      </text>
      <text
        x={CX}
        y="100"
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
