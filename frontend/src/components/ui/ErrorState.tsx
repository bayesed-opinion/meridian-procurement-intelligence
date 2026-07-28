import { AlertCircle, RotateCw } from 'lucide-react'
import { Button } from './Button'

interface ErrorStateProps {
  message?: string
  onRetry: () => void
}

export function ErrorState({
  message = "Couldn't load this data.",
  onRetry,
}: ErrorStateProps) {
  return (
    <div className="flex flex-col items-center gap-3 rounded-xl border border-border bg-bg-surface p-10 text-center">
      <AlertCircle size={22} className="text-accent-red" />
      <div className="text-sm text-text-secondary">{message}</div>
      <Button variant="secondary" onClick={onRetry}>
        <RotateCw size={13} />
        Retry
      </Button>
    </div>
  )
}
