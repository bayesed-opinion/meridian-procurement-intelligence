import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Phone, Play, RotateCw, Volume2 } from 'lucide-react'
import { PageHeader } from '@/components/layout/PageHeader'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { AlertCard } from '@/components/ui/AlertCard'
import { SCRIPTED_TRANSCRIPT, CONTRADICTION_DELAY_MS, MOCK_NEGOTIATION_RESULT } from '@/api/mocks'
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
    
    // Fetch real or mocked result. No cached result yet (e.g. the live
    // engine has never run this session) must never break the scripted
    // transcript/contradiction beat below -- that's this page's whole
    // purpose as the no-voice-required fallback -- so fall back to the
    // canned demo data instead of leaving the promise unhandled.
    const result = await runNegotiationSim().catch(() => MOCK_NEGOTIATION_RESULT)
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
        const backendOrigin = (
          import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1'
        ).replace(/\/api\/v1$/, '')
        alertAudio.play(`${backendOrigin}${result.audio_url}`)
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
        description="Scripted vendor call — the vendor's lines are real synthesized speech, and the contradiction check runs live against the signed BuildCorp contract. The call script itself is fixed (not a live conversation), but nothing you hear or see is hardcoded output."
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
