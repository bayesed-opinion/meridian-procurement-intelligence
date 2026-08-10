import { Mic, Volume2, Sparkles } from 'lucide-react'
import { useVoice, type VoiceState } from '@/hooks/useVoice'
import { Waveform } from './Waveform'
import { cn } from '@/lib/utils'

interface VoiceMicProps {
  contextType:
    | 'dashboard'
    | 'contract'
    | 'vendor'
    | 'ghostpo'
    | 'negotiation_sim'
  contextId?: string
  onCitation?: (clauseId: string) => void
}

const LABEL: Record<VoiceState, string> = {
  idle: 'Ask Meridian Voice Assistant',
  listening: 'Listening to your query…',
  processing: 'Reasoning with Gemini & GCP TTS…',
  speaking: 'Speaking response · Tap to stop',
}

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
    <div className="fixed bottom-6 right-8 z-40 flex max-w-lg items-center gap-3.5 rounded-2xl border border-cyan-500/30 bg-[var(--panel-bg)] p-3.5 shadow-[0_12px_40px_rgba(0,0,0,0.6),0_0_30px_rgba(6,182,212,0.2)] backdrop-blur-2xl transition-all duration-300">
      {/* Floating Animated Mic Button */}
      <button
        onClick={toggle}
        aria-label={LABEL[state]}
        className={cn(
          'relative flex h-12 w-12 shrink-0 items-center justify-center rounded-xl text-white transition-all duration-300 shadow-md',
          state === 'listening' &&
            'bg-gradient-to-tr from-cyan-500 to-blue-600 shadow-[0_0_24px_rgba(6,182,212,0.8)] scale-105',
          state === 'speaking' &&
            'bg-gradient-to-tr from-emerald-500 to-cyan-500 shadow-[0_0_24px_rgba(5,223,114,0.8)] animate-pulse',
          state === 'processing' &&
            'bg-gradient-to-tr from-purple-600 to-indigo-600 shadow-[0_0_24px_rgba(168,85,247,0.6)] animate-spin',
          state === 'idle' &&
            'bg-gradient-to-tr from-cyan-600 via-blue-600 to-indigo-600 hover:scale-105 hover:shadow-[0_0_20px_rgba(6,182,212,0.5)]'
        )}
      >
        {state === 'idle' && (
          <span className="absolute inset-[-4px] animate-pulse-ring rounded-xl border border-cyan-400/50" />
        )}
        {state === 'speaking' ? (
          <Volume2 size={20} className="drop-shadow-[0_0_6px_rgba(255,255,255,0.8)]" />
        ) : (
          <Mic size={20} className="drop-shadow-[0_0_6px_rgba(255,255,255,0.8)]" />
        )}
      </button>

      {/* Voice Text & Transcript Stream */}
      <div className="min-w-60 pr-2">
        <div className="mono mb-1 text-[11px] font-semibold uppercase tracking-wider text-cyan-400 flex items-center gap-1.5">
          <Sparkles size={12} className="text-cyan-300" />
          {state === 'processing' ? (
            <span className="flex items-center gap-1 text-purple-300">
              Thinking
              <span className="h-1 w-1 animate-bounce rounded-full bg-purple-400" />
              <span className="h-1 w-1 animate-bounce rounded-full bg-purple-400 [animation-delay:0.15s]" />
              <span className="h-1 w-1 animate-bounce rounded-full bg-purple-400 [animation-delay:0.3s]" />
            </span>
          ) : (
            LABEL[state]
          )}
        </div>

        {state === 'listening' && (
          <div className="py-1">
            <Waveform />
          </div>
        )}

        {result && state !== 'idle' && (
          <div className="text-xs leading-relaxed text-[var(--text-primary)] font-medium line-clamp-3">
            {result.response_text}
          </div>
        )}

        {state === 'idle' && (
          <div className="text-[11.5px] text-[var(--text-secondary)] font-normal">
            Click to speak with Meridian Voice &middot; Ask about risks or POs
          </div>
        )}
      </div>
    </div>
  )
}
