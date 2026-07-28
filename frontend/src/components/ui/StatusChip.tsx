import { cn } from '@/lib/utils'

const STATUS_STYLE: Record<string, { color: string; label: string }> = {
  processing: { color: 'var(--accent-amber)', label: 'Processing' },
  scored: { color: 'var(--accent-green)', label: 'Scored' },
  completed: { color: 'var(--accent-green)', label: 'Completed' },
  failed: { color: 'var(--accent-red)', label: 'Failed' },
}

export function StatusChip({
  status,
  className,
}: {
  status: string
  className?: string
}) {
  const style = STATUS_STYLE[status] ?? {
    color: 'var(--text-muted)',
    label: status,
  }
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 text-xs font-medium',
        className
      )}
    >
      <span
        className={cn(
          'h-1.5 w-1.5 rounded-full',
          status === 'processing' && 'animate-glow-pulse'
        )}
        style={{
          background: style.color,
          boxShadow: `0 0 6px 0 ${style.color}`,
        }}
      />
      <span style={{ color: style.color }}>{style.label}</span>
    </span>
  )
}
