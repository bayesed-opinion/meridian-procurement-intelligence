import { useState } from 'react'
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
  const { state, result, error, toggle } = useVoice({
    contextType,
    contextId,
    onCitation: (c) => onCitation?.(c.id),
  })
  const [hovered, setHovered] = useState(false)
  // Idle: a plain circular icon, expanding to the full panel only on
  // hover. Once actually in use (listening/processing/speaking) it stays
  // expanded unconditionally -- collapsing back on mouse-out mid-answer
  // would hide the waveform/response the user is meant to be reading.
  // A fresh error is the same story: reverting to idle would otherwise
  // shrink the panel back to a bare circle before anyone could read why
  // it failed, which is exactly what made past failures look like the mic
  // silently doing nothing.
  const expanded = state !== 'idle' || !!error

  return (
    <div
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      // Width is driven by inline style (below), not a `hover:max-w-*`
      // utility class -- an arbitrary-value utility (`max-w-[76px]`) was
      // silently winning the cascade over both `max-w-lg` and its `hover:`
      // variant regardless of specificity/source order (a real Tailwind
      // arbitrary-value ordering quirk, verified in devtools), so the panel
      // never actually widened on hover at all. Inline style has no
      // specificity ambiguity to lose.
      //
      // Always rounded-full (a stadium/pill shape) at every width, collapsed
      // or expanded -- animating border-radius from 9999px down to 16px at
      // the same time as width was what made this snap from "circle" to
      // "rounded rectangle" partway through instead of looking like one
      // continuous shape. A pill stays a pill whether it's 76px or 512px
      // wide, so leaving radius alone and only transitioning width is what
      // actually reads as smooth.
      style={{ maxWidth: expanded || hovered ? 512 : 76 }}
      className="group fixed bottom-6 right-8 z-40 flex min-h-[76px] items-center gap-3.5 overflow-hidden rounded-full border border-cyan-500/30 bg-[var(--panel-bg)] p-3.5 shadow-[0_12px_40px_rgba(0,0,0,0.6),0_0_30px_rgba(6,182,212,0.2)] backdrop-blur-2xl transition-[max-width] duration-700 ease-[cubic-bezier(0.22,1,0.36,1)]"
    >

      {/* Floating Animated Mic Button -- rounded-full (a true circle) at
          every state, not rounded-xl: a 48px rounded-SQUARE only just fits
          inside the 76px circular collapsed bubble (~4px clearance at the
          corners), which read as a shape mismatch between the icon and its
          own container. A circle-in-circle has even, consistent spacing
          all the way around instead. */}
      <button
        onClick={toggle}
        aria-label={LABEL[state]}
        className={cn(
          'relative flex h-12 w-12 shrink-0 items-center justify-center rounded-full text-white transition-all duration-500 ease-in-out shadow-md',
          state === 'listening' &&
            'bg-gradient-to-tr from-cyan-500 to-blue-600 shadow-[0_0_24px_rgba(6,182,212,0.8)] scale-105',
          state === 'speaking' &&
            'bg-gradient-to-tr from-emerald-500 to-cyan-500 shadow-[0_0_24px_rgba(5,223,114,0.8)] animate-pulse',
          state === 'processing' &&
            'bg-gradient-to-tr from-purple-600 to-indigo-600 shadow-[0_0_24px_rgba(168,85,247,0.6)] animate-spin',
          state === 'idle' && error &&
            'bg-gradient-to-tr from-rose-600 to-red-600 shadow-[0_0_20px_rgba(225,29,72,0.5)]',
          state === 'idle' && !error &&
            'bg-gradient-to-tr from-cyan-600 via-blue-600 to-indigo-600 hover:scale-105 hover:shadow-[0_0_20px_rgba(6,182,212,0.5)]'
        )}
      >
        {state === 'idle' && (
          <span className="absolute inset-[-4px] animate-pulse-ring rounded-full border border-cyan-400/50" />
        )}
        {state === 'speaking' ? (
          <Volume2 size={20} className="drop-shadow-[0_0_6px_rgba(255,255,255,0.8)]" />
        ) : (
          <Mic size={20} className="drop-shadow-[0_0_6px_rgba(255,255,255,0.8)]" />
        )}
      </button>

      {/* Voice Text & Transcript Stream. Without its own opacity
          transition this content just clips in/out abruptly at whatever
          width the container happens to be mid-animation (overflow-hidden
          on the parent has no fade of its own) -- fading it in slightly
          after the container starts widening reads as one smooth reveal
          instead of a sudden pop. */}
      <div
        className={cn(
          'min-w-60 pr-2 transition-opacity duration-500 ease-in-out',
          expanded || hovered ? 'opacity-100' : 'opacity-0'
        )}
      >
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

        {state === 'idle' && error && (
          <div className="text-[11.5px] font-medium text-accent-red">{error}</div>
        )}

        {state === 'idle' && !error && (
          <div className="text-[11.5px] text-[var(--text-secondary)] font-normal">
            Click to speak with Meridian Voice &middot; Ask about risks or POs
          </div>
        )}
      </div>
    </div>
  )
}
