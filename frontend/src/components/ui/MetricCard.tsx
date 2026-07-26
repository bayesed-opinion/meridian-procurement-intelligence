import { Card } from './Card'
import { cn } from '@/lib/utils'

interface MetricCardProps {
  value: string | number
  label: string
  sub?: string
  valueColor?: string
  onClick?: () => void
}

export function MetricCard({
  value,
  label,
  sub,
  valueColor,
  onClick,
}: MetricCardProps) {
  const color = valueColor ?? 'var(--accent-blue)'
  return (
    <Card
      onClick={onClick}
      role={onClick ? 'button' : undefined}
      tabIndex={onClick ? 0 : undefined}
      className={cn(
        'group relative overflow-hidden p-4 transition-all duration-300',
        onClick && 'cursor-pointer hover:-translate-y-0.5'
      )}
      onMouseEnter={(e) => {
        if (onClick)
          e.currentTarget.style.boxShadow = `0 0 0 1px ${color}66, 0 12px 28px -8px ${color}55`
      }}
      onMouseLeave={(e) => {
        if (onClick) e.currentTarget.style.boxShadow = ''
      }}
    >
      <div
        className="pointer-events-none absolute -right-6 -top-6 h-20 w-20 rounded-full opacity-0 blur-2xl transition-opacity duration-300 group-hover:opacity-25"
        style={{ background: color }}
      />
      <div
        className="relative text-3xl font-bold tabular-nums"
        style={{ color }}
      >
        {value}
      </div>
      <div className="relative mt-1 text-sm text-text-secondary">{label}</div>
      {sub && (
        <div className="mono relative mt-2 text-xs text-text-muted">{sub}</div>
      )}
    </Card>
  )
}
