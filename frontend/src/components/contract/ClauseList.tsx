import type { Clause } from '@/api/types'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { ClauseCard } from './ClauseCard'
import { ClauseCardSkeleton } from '@/components/ui/Skeleton'

interface ClauseListProps {
  clauses: Clause[]
  loading?: boolean
  selectedId: string | null
  onSelect: (clauseId: string) => void
  title?: string
}

export function ClauseList({
  clauses,
  loading,
  selectedId,
  onSelect,
  title = 'Flagged clauses',
}: ClauseListProps) {
  const flagged = clauses.filter(
    (c) => c.risk_tier !== 'low' && c.risk_tier !== 'none'
  )

  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
        {!loading && (
          <span className="mono text-xs text-text-muted">
            {flagged.length} of {clauses.length} clauses flagged
          </span>
        )}
      </CardHeader>
      <div className="max-h-[520px] overflow-y-auto">
        {loading
          ? Array.from({ length: 8 }).map((_, i) => (
              <ClauseCardSkeleton key={i} />
            ))
          : flagged.map((clause) => (
              <ClauseCard
                key={clause.clause_id}
                clause={clause}
                selected={selectedId === clause.clause_id}
                onSelect={onSelect}
              />
            ))}
      </div>
    </Card>
  )
}
