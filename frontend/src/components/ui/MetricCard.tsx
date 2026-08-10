import { Card } from './Card'
import { cn } from '@/lib/utils'

interface MetricCardProps {
  value: string | number
  label: string
  sub?: string
  valueColor?: string
  onClick?: () => void
  icon?: React.ReactNode
}

export function MetricCard({
  value,
  label,
  sub,
  valueColor,
  onClick,
  icon,
}: MetricCardProps) {
  const color = valueColor ?? '#38bdf8'
  return (
    <Card
      onClick={onClick}
      role={onClick ? 'button' : undefined}
      tabIndex={onClick ? 0 : undefined}
      className={cn(
        'group relative overflow-hidden p-5 transition-all duration-300',
        onClick && 'cursor-pointer hover:-translate-y-1'
      )}
      onMouseEnter={(e) => {
        if (onClick) {
          e.currentTarget.style.borderColor = `${color}60`
          e.currentTarget.style.boxShadow = `0 16px 36px -8px ${color}30, 0 0 20px 0 ${color}20`
        }
      }}
      onMouseLeave={(e) => {
        if (onClick) {
          e.currentTarget.style.borderColor = ''
          e.currentTarget.style.boxShadow = ''
        }
      }}
    >
      {/* Background ambient corner glow */}
      <div
        className="pointer-events-none absolute -right-8 -top-8 h-28 w-28 rounded-full opacity-10 blur-2xl transition-all duration-500 group-hover:scale-125 group-hover:opacity-30"
        style={{ background: color }}
      />
      
      <div className="flex items-start justify-between">
        <div className="relative">
          <div
            className="text-3xl font-extrabold tracking-tight tabular-nums drop-shadow-sm font-mono"
            style={{ color }}
          >
            {value}
          </div>
          <div className="mt-1 text-sm font-medium text-[var(--text-primary)]">{label}</div>
        </div>
        {icon && (
          <div
            className="flex h-10 w-10 items-center justify-center rounded-xl border border-[var(--border)] bg-[var(--bg-surface)] backdrop-blur-md"
            style={{ color }}
          >
            {icon}
          </div>
        )}
      </div>

      {sub && (
        <div className="mono relative mt-3 text-xs font-medium text-[var(--text-secondary)] flex items-center gap-1.5">
          <span className="h-1 w-1 rounded-full" style={{ background: color }} />
          {sub}
        </div>
      )}
    </Card>
  )
}
