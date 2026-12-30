import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Phone, Play, RotateCw, Volume2 } from 'lucide-react'
import { PageHeader } from '@/components/layout/PageHeader'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { DemoBadge } from '@/components/ui/DemoBadge'
import { AlertCard } from '@/components/ui/AlertCard'
import { SCRIPTED_TRANSCRIPT, CONTRADICTION_DELAY_MS, MOCK_NEGOTIATION_RESULT } from '@/api/mocks'
import { loadAudio } from '@/api/audio'
import { USE_MOCK } from '@/api/client'
import { runNegotiationSim } from '@/api/negotiationSim'
import type { NegotiationSimResult } from '@/api/types'
import { useAudio } from '@/hooks/useAudio'
import { cn } from '@/lib/utils'

const WORD_INTERVAL_MS = 110
const LINE_PAUSE_MS = 350

// Pre-synthesized (real Google Cloud TTS, same voice pipeline as the live
// voice assistant) audio for the two scripted vendor lines -- SCRIPTED_
// TRANSCRIPT itself is fixed data, so generating this once ahead of time
// and serving it as a static asset is simpler and more reliable than a
// backend round-trip for a script that never changes. Index-matched to
// SCRIPTED_TRANSCRIPT.
const LINE_AUDIO_URLS = ['/negotiation_sim/line1.mp3', '/negotiation_sim/line2.mp3']

type RunState = 'idle' | 'playing' | 'contradiction'

export default function NegotiationSim() {
  const navigate = useNavigate()
  const [state, setState] = useState<RunState>('idle')
  const [visibleLines, setVisibleLines] = useState<
    { speaker: string; words: string[] }[]
  >([])
  const [simResult, setSimResult] = useState<NegotiationSimResult | null>(null)
  const [isExample, setIsExample] = useState(USE_MOCK)
  const timers = useRef<ReturnType<typeof setTimeout>[]>([])
  const lineAudio = useAudio()
  const alertAudio = useAudio()

  function clearTimers() {
    timers.current.forEach(clearTimeout)
    timers.current = []
  }

  useEffect(
    () => () => {
      clearTimers()
      lineAudio.stop()
      alertAudio.stop()
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    []
  )

  async function run() {
    clearTimers()
    setVisibleLines([])
    setState('playing')
    setSimResult(null)
    
    // The backend keeps the last contradiction check for a day. Without one,
    // the page shows an example and labels it as demo data.
    let result: NegotiationSimResult
    try {
      result = await runNegotiationSim()
      setIsExample(USE_MOCK)
    } catch {
      result = MOCK_NEGOTIATION_RESULT
      setIsExample(true)
    }
    setSimResult(result)

    let cumulativeDelay = 0
    SCRIPTED_TRANSCRIPT.forEach((line, lineIdx) => {
      const words = line.text.split(' ')
      words.forEach((_, wordIdx) => {
        const t = setTimeout(
          () => {
            // Real TTS audio for this line starts exactly when its first
            // word appears -- not perfectly lip-synced to each word (the
            // reveal speed is a fixed per-word timer, actual speech isn't),
            // but the vendor's line is now genuinely heard, not just typed.
            if (wordIdx === 0) lineAudio.play(LINE_AUDIO_URLS[lineIdx])
            setVisibleLines((prev) => {
              const next = [...prev]
              if (!next[lineIdx])
                next[lineIdx] = { speaker: line.speaker, words: [] }
              next[lineIdx] = {
                speaker: line.speaker,
                words: words.slice(0, wordIdx + 1),
              }
              return next
            })
          },
          cumulativeDelay + wordIdx * WORD_INTERVAL_MS
        )
        timers.current.push(t)
      })
      cumulativeDelay += words.length * WORD_INTERVAL_MS + LINE_PAUSE_MS
    })

    const contradictionTimer = setTimeout(() => {
      setState('contradiction')
      // The alert's audio is real synthesized speech from the backend's
      // own contradiction-check pipeline (negotiation_engine.py's
      // synthesize_speech(alert_text)) -- when it's missing (mock fallback,
      // or a run where TTS itself failed), the card still renders from
      // alert text alone, same graceful degradation as everywhere else.
      if (result.audio_url) {
        loadAudio(result.audio_url)
          .then((url) => alertAudio.play(url))
          .catch(() => {})
      }
    }, CONTRADICTION_DELAY_MS)
    timers.current.push(contradictionTimer)
  }

  const contradiction = simResult?.contradictions?.[0]

  return (
    <div>
      <PageHeader
        eyebrow="Continuous · Mode 2"
        title="Negotiation Simulator"
        description="A scripted vendor call. The result shown is the last check of a vendor claim against the BuildCorp contract."
        actions={
          <Button
            variant="primary"
            onClick={run}
            disabled={state === 'playing'}
          >
            {state === 'idle' ? <Play size={14} /> : <RotateCw size={14} />}
            {state === 'idle' ? 'Run simulation' : 'Replay'}
          </Button>
        }
      />

      <div className="grid grid-cols-[1.15fr_0.85fr] gap-4">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Phone size={14} />
              Vendor call — BuildCorp
              {state === 'playing' && (
                <Volume2 size={13} className="animate-pulse text-accent-blue" />
              )}
            </CardTitle>
          </CardHeader>
          <div className="min-h-[220px] p-5">
            {visibleLines.length === 0 && (
              <div className="text-sm text-text-muted">
                Press &ldquo;Run simulation&rdquo; to start the scripted call.
              </div>
            )}
            {visibleLines.map((line, i) => (
              <div key={i} className="flex gap-3 py-2">
                <span className="mono min-w-16 text-[10.5px] text-accent-amber">
                  {line.speaker}
                </span>
                <span className="text-sm leading-relaxed text-text-primary">
                  {line.words.join(' ')}
                </span>
              </div>
            ))}
          </div>
        </Card>

        <div
          className={cn(
            'flex flex-col gap-4',
            state !== 'contradiction' && 'items-center justify-center'
          )}
        >
          {state === 'contradiction' && isExample && !USE_MOCK && <DemoBadge />}
          {state === 'contradiction' && contradiction ? (
            <AlertCard
              title="CONTRADICTION DETECTED"
              actionLabel="View Clause"
              onAction={() =>
                navigate(
                  `/contracts/20000000-0000-0000-0000-000000000001?highlight=${contradiction.actual_clause.clause_id}`
                )
              }
            >
              <div>
                Vendor said:{' '}
                <span className="mono font-semibold">
                  &ldquo;{contradiction.claim}&rdquo;
                </span>
              </div>
              <div className="mt-1">
                Contract states:{' '}
                <span className="mono font-semibold">
                  &ldquo;{contradiction.actual_clause.text}&rdquo;
                </span>{' '}
                — Clause {contradiction.actual_clause.section}
              </div>
            </AlertCard>
          ) : (
            <Card className="p-6 text-center text-xs text-text-muted">
              Contradictions are checked against clause citations, not raw text
              — this card fills in automatically.
            </Card>
          )}
        </div>
      </div>
    </div>
  )
}
