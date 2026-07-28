import { Mic, Volume2 } from 'lucide-react'
import { useVoice, type VoiceState } from '@/hooks/useVoice'
import { Waveform } from './Waveform'
import { cn } from '@/lib/utils'

interface VoiceMicProps {
  contextType:
    'dashboard' | 'contract' | 'vendor' | 'ghostpo' | 'negotiation_sim'
  contextId?: string
  onCitation?: (clauseId: string) => void
}

const LABEL: Record<VoiceState, string> = {
  idle: 'Ask Meridian',
  listening: 'Listening…',
  processing: 'Thinking…',
  speaking: 'Speaking · tap to stop',
}

// Isolated, self-contained floating mic. Not mounted in AppShell by default —
// see docs/08_agent_instructions.md T-213 (gated on the voice cut-line).
export function VoiceMic({
  contextType,
  contextId,
  onCitation,
}: VoiceMicProps) {
  const { state, result, toggle } = useVoice({
    contextType,
    contextId,
    onCitation: (c) => onCitation?.(c.id),
  })

  return (
    <div className="fixed bottom-5 right-6 z-30 flex max-w-md items-start gap-3 rounded-xl border border-border bg-bg-surface p-3 shadow-lg">
      <button
        onClick={toggle}
        aria-label={LABEL[state]}
        className={cn(
          'relative flex h-11 w-11 shrink-0 items-center justify-center rounded-full text-white transition-colors',
          state === 'processing' ? 'bg-bg-elevated' : 'bg-accent-blue'
        )}
      >
        {state === 'idle' && (
          <span className="absolute inset-[-5px] animate-pulse-ring rounded-full border-2 border-accent-blue" />
        )}
        {state === 'speaking' ? <Volume2 size={18} /> : <Mic size={18} />}
      </button>
      <div className="min-w-52 pt-1.5">
        <div className="mono mb-1 text-[10px] uppercase tracking-wider text-text-muted">
          {state === 'processing' ? (
            <span className="flex gap-1">
              <span className="h-1 w-1 animate-bounce rounded-full bg-text-muted" />
              <span className="h-1 w-1 animate-bounce rounded-full bg-text-muted [animation-delay:0.15s]" />
              <span className="h-1 w-1 animate-bounce rounded-full bg-text-muted [animation-delay:0.3s]" />
            </span>
          ) : (
            LABEL[state]
          )}
        </div>
        {state === 'listening' && <Waveform />}
        {result && state !== 'idle' && (
          <div className="text-[13px] leading-relaxed text-text-primary">
            {result.response_text}
          </div>
        )}
      </div>
    </div>
  )
}
