import type { LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'
import { Button } from './Button'

interface EmptyStateProps {
  icon: LucideIcon
  title: string
  description?: string
  actionLabel?: string
  onAction?: () => void
  children?: ReactNode
}

export function EmptyState({
  icon: Icon,
  title,
  description,
  actionLabel,
  onAction,
  children,
}: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center gap-2 rounded-xl border border-dashed border-border p-12 text-center">
      <Icon size={22} className="mb-1 text-text-muted" />
      <div className="text-sm font-medium text-text-primary">{title}</div>
      {description && (
        <div className="max-w-sm text-xs text-text-secondary">
          {description}
        </div>
      )}
      {actionLabel && onAction && (
        <Button variant="primary" className="mt-2" onClick={onAction}>
          {actionLabel}
        </Button>
      )}
      {children}
    </div>
  )
}
