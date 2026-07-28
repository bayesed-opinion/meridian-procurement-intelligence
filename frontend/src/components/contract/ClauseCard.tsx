import { ChevronRight } from 'lucide-react'
import type { Clause } from '@/api/types'
import { RiskCard } from '@/components/ui/RiskCard'
import { CATEGORY_LABELS } from '@/lib/constants'
import { tierColorVar, cn } from '@/lib/utils'

interface ClauseCardProps {
  clause: Clause
  selected?: boolean
  onSelect: (clauseId: string) => void
}

export function ClauseCard({ clause, selected, onSelect }: ClauseCardProps) {
  const tierColor = tierColorVar(clause.risk_tier)
  return (
    <div
      data-clause-id={clause.clause_id}
      onClick={() => onSelect(clause.clause_id)}
      className={cn(
        'group flex cursor-pointer items-start gap-3 border-b border-border p-4 transition-all duration-200 last:border-b-0 hover:bg-bg-elevated/50',
        selected && 'bg-accent-blue/10'
      )}
      style={{
        borderLeft: `3px solid ${tierColor}`,
        boxShadow: selected ? `inset 0 0 24px -12px ${tierColor}` : undefined,
      }}
    >
      <span className="mono min-w-9 pt-0.5 text-xs text-text-muted transition-colors group-hover:text-text-secondary">
        {clause.section_number}
      </span>
      <div className="flex-1">
        <div className="flex items-center gap-2">
          <span className="text-sm font-semibold text-text-primary">
            {CATEGORY_LABELS[clause.category] ?? clause.category}
          </span>
          <RiskCard tier={clause.risk_tier} />
          {clause.confidence === 'low' && (
            <span className="mono rounded border border-dashed border-border px-1.5 py-0.5 text-[9.5px] uppercase text-text-muted">
              lower confidence
            </span>
          )}
        </div>
        <p className="mt-1.5 text-[12.5px] leading-relaxed text-text-secondary">
          {clause.explanation}
        </p>
      </div>
      <ChevronRight
        size={15}
        className="mt-1 text-text-muted transition-transform duration-200 group-hover:translate-x-0.5 group-hover:text-accent-blue"
      />
    </div>
  )
}
