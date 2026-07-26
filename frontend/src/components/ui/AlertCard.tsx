import { AlertTriangle } from 'lucide-react'
import type { ReactNode } from 'react'

interface AlertCardProps {
  title: string
  children: ReactNode
  actionLabel?: string
  onAction?: () => void
}

export function AlertCard({
  title,
  children,
  actionLabel,
  onAction,
}: AlertCardProps) {
  return (
    <div
      className="animate-alert-in relative overflow-hidden rounded-xl border border-accent-red/40 p-4 shadow-glow-red"
      style={{ background: 'rgba(255,77,77,0.08)' }}
    >
      <div className="pointer-events-none absolute -right-8 -top-8 h-24 w-24 rounded-full bg-accent-red/20 blur-2xl" />
      <div className="relative flex items-center gap-2 text-sm font-semibold text-accent-red">
        <AlertTriangle size={16} className="animate-glow-pulse" />
        {title}
      </div>
      <div className="relative mt-2 text-sm leading-relaxed text-text-primary">
        {children}
      </div>
      {actionLabel && (
        <button
          onClick={onAction}
          className="mono relative mt-3 inline-flex items-center gap-1 text-xs font-medium text-accent-blue transition-transform hover:translate-x-0.5 hover:underline"
        >
          {actionLabel} &rarr;
        </button>
      )}
    </div>
  )
}
