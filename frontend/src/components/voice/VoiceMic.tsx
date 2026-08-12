import { useEffect, useState } from 'react'
import { Mic, Volume2, Loader2 } from 'lucide-react'
import { useVoice, type VoiceState } from '@/hooks/useVoice'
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
  idle: 'Ask Meridian Voice Assistant — click, speak, click again to stop',
  listening: 'Listening… click to stop',
  processing: 'Thinking…',
  speaking: 'Speaking response · click to stop',
}

// Deliberately minimal per explicit feedback: no hover-expand panel, no
// transcript/response text on screen, no padding/backdrop card -- just a
// plain circular icon whose color+animation communicates state, and the
// actual answer is heard, not read. Click to talk, click again to stop,
// listen to the reply.
export function VoiceMic({
  contextType,
  contextId,
  onCitation,
}: VoiceMicProps) {
  const { state, error, toggle } = useVoice({
    contextType,
    contextId,
    onCitation: (c) => onCitation?.(c.id),
  })
  const [showError, setShowError] = useState(false)

  // A transient red flash + tooltip is the whole error UI now -- there's no
  // always-present text panel left to show a persistent message in, and a
  // permanently-red icon would be indistinguishable from "still broken"
  // once the user moves on. 4s is long enough to notice, short enough to
  // not linger.
  useEffect(() => {
    if (!error) return
    setShowError(true)
    const t = setTimeout(() => setShowError(false), 4000)
    return () => clearTimeout(t)
  }, [error])

  const label = showError && error ? error : LABEL[state]

  return (
    <button
      onClick={toggle}
      aria-label={label}
      title={label}
      className={cn(
        'fixed bottom-6 right-8 z-40 flex h-14 w-14 items-center justify-center rounded-full text-white shadow-lg transition-colors duration-300',
        state === 'listening' &&
          'bg-cyan-600 shadow-[0_0_20px_rgba(6,182,212,0.7)] animate-pulse',
        state === 'processing' && 'bg-purple-600 shadow-[0_0_20px_rgba(168,85,247,0.6)]',
        state === 'speaking' &&
          'bg-emerald-600 shadow-[0_0_20px_rgba(16,185,129,0.7)] animate-pulse',
        state === 'idle' &&
          showError &&
          'bg-red-600 shadow-[0_0_20px_rgba(220,38,38,0.6)]',
        state === 'idle' &&
          !showError &&
          'bg-blue-600 hover:bg-blue-500 shadow-[0_0_16px_rgba(37,99,235,0.5)]'
      )}
    >
      {state === 'processing' ? (
        <Loader2 size={22} className="animate-spin" />
      ) : state === 'speaking' ? (
        <Volume2 size={22} />
      ) : (
        <Mic size={22} />
      )}
    </button>
  )
}
