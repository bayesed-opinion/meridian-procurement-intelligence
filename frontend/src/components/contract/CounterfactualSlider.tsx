import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { CRITERION_LABELS } from '@/lib/constants'
import { RotateCcw } from 'lucide-react'

interface CounterfactualSliderProps {
  vendorName: string
  criteria: string[]
  values: Record<string, number>
  onChange: (criterion: string, value: number) => void
  onReset: () => void
  resultText: string
  dirty: boolean
}

export function CounterfactualSlider({
  vendorName,
  criteria,
  values,
  onChange,
  onReset,
  resultText,
  dirty,
}: CounterfactualSliderProps) {
  return (
    <Card>
      <CardHeader>
        <div>
          <CardTitle>
            Counterfactual — adjust {vendorName}&rsquo;s scores
          </CardTitle>
          <p className="mt-1 max-w-2xl text-xs leading-relaxed text-text-muted">
            {vendorName} is the current top-ranked vendor. Drag a criterion down to
            test how much its score would have to drop before the runner-up would
            outrank it instead — the radar chart above and the result below update
            live as you move each slider. This doesn&rsquo;t change any real score,
            it&rsquo;s a &ldquo;what would it take&rdquo; simulation only.
          </p>
        </div>
        <Button variant="ghost" onClick={onReset} disabled={!dirty}>
          <RotateCcw size={13} />
          Reset
        </Button>
      </CardHeader>
      <div className="grid grid-cols-2 gap-x-8 gap-y-4 p-5">
        {criteria.map((criterion) => (
          <div key={criterion}>
            <div className="mb-1.5 flex items-center justify-between text-xs">
              <span className="text-text-secondary">
                {CRITERION_LABELS[criterion] ?? criterion}
              </span>
              <span className="mono font-semibold text-text-primary">
                {values[criterion].toFixed(1)}
              </span>
            </div>
            <input
              type="range"
              min={0}
              max={2}
              step={0.1}
              value={values[criterion]}
              onChange={(e) => onChange(criterion, Number(e.target.value))}
              className="w-full"
            />
          </div>
        ))}
      </div>
      <div className="border-t border-border px-5 py-3.5 text-[13px] leading-relaxed text-text-secondary">
        {resultText}
      </div>
    </Card>
  )
}
