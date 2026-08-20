import { useEffect, useState, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  ScrollText,
  Volume2,
  FileCheck,
  AlertOctagon,
  Users,
  ArrowRight,
  Play,
  Pause,
  TrendingUp,
  Activity,
  Zap,
  ChevronRight,
} from 'lucide-react'
import { PageHeader } from '@/components/layout/PageHeader'
import { Button } from '@/components/ui/Button'
import { Skeleton } from '@/components/ui/Skeleton'
import { ErrorState } from '@/components/ui/ErrorState'
import { getDashboard } from '@/api/dashboard'
import { getAuditEvents } from '@/api/audit'
import type { AuditEvent, DashboardData } from '@/api/types'
import { formatDate, cn } from '@/lib/utils'

const ACTION_CONFIG: Record<string, { label: string; dot: string; badgeClass: string }> = {
  clause_classified: {
    label: 'Risk Flag',
    dot: 'bg-red-500',
    badgeClass: 'bg-red-500/10 text-red-500 dark:text-red-400 border border-red-500/20',
  },
  contract_scored: {
    label: 'Contract Eval',
    dot: 'bg-sky-500',
    badgeClass: 'bg-sky-500/10 text-sky-600 dark:text-sky-400 border border-sky-500/20',
  },
  ghostpo_computed: {
    label: 'PO Watchlist',
    dot: 'bg-amber-500',
    badgeClass: 'bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/20',
  },
  vendor_scored: {
    label: 'Vendor Score',
    dot: 'bg-purple-500',
    badgeClass: 'bg-purple-500/10 text-purple-600 dark:text-purple-400 border border-purple-500/20',
  },
  collusion_flagged: {
    label: 'Collusion',
    dot: 'bg-red-500',
    badgeClass: 'bg-red-500/10 text-red-500 dark:text-red-400 border border-red-500/20',
  },
}

interface StatCardProps {
  value: number | string
  label: string
  sub: string
  icon: React.ReactNode
  accent: string
  onClick?: () => void
  loading?: boolean
}

function StatCard({ value, label, sub, icon, accent, onClick, loading }: StatCardProps) {
  if (loading) {
    return <Skeleton className="h-36 w-full rounded-2xl" />
  }
  return (
    <button
      onClick={onClick}
      className="group relative w-full text-left rounded-2xl border border-[var(--border)] bg-[var(--bg-surface)] p-5 transition-all duration-300 hover:scale-[1.02] hover:shadow-lg overflow-hidden"
    >
      {/* Accent bar */}
      <div className={`absolute left-0 top-0 h-full w-1 rounded-l-2xl ${accent}`} />

      <div className="flex items-start justify-between">
        <div className={`flex h-10 w-10 items-center justify-center rounded-xl ${accent.replace('bg-', 'bg-').replace('-500', '-500/15')} text-${accent.includes('sky') ? 'sky' : accent.includes('amber') ? 'amber' : accent.includes('purple') ? 'purple' : 'red'}-500`}>
          {icon}
        </div>
        <ChevronRight size={15} className="text-[var(--text-muted)] group-hover:translate-x-0.5 transition-transform" />
      </div>

      <div className="mt-4">
        <div className="text-3xl font-bold tabular-nums text-[var(--text-primary)] tracking-tight">
          {value ?? '—'}
        </div>
        <div className="mt-1 text-sm font-semibold text-[var(--text-primary)]">{label}</div>
        <div className="mt-0.5 text-xs text-[var(--text-muted)]">{sub}</div>
      </div>
    </button>
  )
}

export default function Dashboard() {
  const navigate = useNavigate()
  const [dashboard, setDashboard] = useState<DashboardData | null>(null)
  const [error, setError] = useState(false)
  const [events, setEvents] = useState<AuditEvent[] | null>(null)

  const [isPlayingAudio, setIsPlayingAudio] = useState(false)
  const [audioLoading, setAudioLoading] = useState(false)
  const [audioError, setAudioError] = useState(false)
  // Separate from welcomeAudioRef below -- these two used to share one ref,
  // which meant that as soon as the welcome greeting played once, every
  // later "Play Morning Briefing" click just re-toggled that same (already
  // finished) greeting instead of ever loading the real briefing audio_url.
  const audioRef = useRef<HTMLAudioElement | null>(null)
  const audioUrlRef = useRef<string | null>(null)
  const welcomeAudioRef = useRef<HTMLAudioElement | null>(null)

  function load() {
    setError(false)
    setDashboard(null)
    getDashboard()
      .then((data) => {
        setDashboard(data)
        if (data.briefing?.audio_url) {
          audioUrlRef.current = data.briefing.audio_url
        }
      })
      .catch(() => setError(true))
    getAuditEvents()
      .then(setEvents)
      .catch(() => setEvents([]))
  }

  useEffect(() => {
    load()
    // Welcome audio on first session load. Browser autoplay policy can
    // silently block audio.play() until the user has interacted with the
    // page at all -- the click-listener below is the standard fallback for
    // that. The "already played" flag is set only once audio.onplay
    // actually fires, not unconditionally up front, so a visit where
    // autoplay was blocked and the user navigated away before ever
    // clicking anything gets a genuine retry on the next dashboard visit
    // instead of being silently marked "played" and never trying again.
    const hasPlayed = sessionStorage.getItem('meridian_welcome_played')
    if (!hasPlayed) {
      fetch('/api/v1/voice/welcome')
        .then((r) => r.json())
        .then((data) => {
          if (data.audio_url) {
            const audio = new Audio(data.audio_url)
            welcomeAudioRef.current = audio
            audio.onplay = () => {
              setIsPlayingAudio(true)
              sessionStorage.setItem('meridian_welcome_played', 'true')
            }
            audio.onended = () => setIsPlayingAudio(false)
            audio.onpause = () => setIsPlayingAudio(false)
            // Previously unhandled -- a 404/decode failure here (e.g. the
            // welcome-audio file not existing yet) failed completely
            // silently, indistinguishable from autoplay just being blocked.
            // See docs/15_change_log.md, 2026-08-20 entry.
            audio.onerror = () => {
              setIsPlayingAudio(false)
              console.error('Welcome audio failed to load or play.')
            }
            audio.play().catch(() => {
              window.addEventListener('click', () => audio.play().catch(() => {}), { once: true })
            })
          }
        })
        .catch(() => {})
    }
    return () => {
      welcomeAudioRef.current?.pause()
      welcomeAudioRef.current = null
    }
  }, [])

  const toggleBriefingAudio = async () => {
    // If already have an audio element loaded
    if (audioRef.current) {
      if (isPlayingAudio) {
        audioRef.current.pause()
      } else {
        audioRef.current.play().catch(() => {})
      }
      return
    }

    const url = audioUrlRef.current ?? dashboard?.briefing?.audio_url
    if (!url) {
      setAudioError(true)
      return
    }

    setAudioLoading(true)
    setAudioError(false)
    const audio = new Audio(url)
    audioRef.current = audio

    audio.oncanplaythrough = () => {
      setAudioLoading(false)
      audio.play().catch(() => setAudioError(true))
    }
    audio.onplay = () => setIsPlayingAudio(true)
    audio.onended = () => { setIsPlayingAudio(false); audioRef.current = null }
    audio.onpause = () => setIsPlayingAudio(false)
    audio.onerror = () => {
      setAudioLoading(false)
      setAudioError(true)
      audioRef.current = null
    }
    audio.load()
  }

  const hasBriefingAudio = !!(audioUrlRef.current ?? dashboard?.briefing?.audio_url)

  return (
    <div className="space-y-8 pb-12 animate-fade-in">
      <PageHeader
        eyebrow="Autonomous Governance"
        title="Command Dashboard"
        description="Live intelligence across pre-signature contracts, post-award PO anomalies, and tender collusion graphs."
        actions={
          <Button variant="primary" onClick={() => navigate('/upload')}>
            Upload Contract <ArrowRight size={14} />
          </Button>
        }
      />

      {error && <ErrorState message="Couldn't load the dashboard intelligence feed." onRetry={load} />}

      {!error && (
        <>
          {/* ── Metric Row ───────────────────────────────────── */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <StatCard
              loading={!dashboard}
              value={dashboard?.cards.contracts_pending ?? 0}
              label="Contracts Pending"
              sub="Pre-signature queue"
              icon={<FileCheck size={18} />}
              accent="bg-sky-500"
              onClick={() => navigate('/upload')}
            />
            <StatCard
              loading={!dashboard}
              value={dashboard?.cards.po_watchlist_count ?? 0}
              label="Ghost PO Alerts"
              sub="Price drift & anomalies"
              icon={<AlertOctagon size={18} />}
              accent="bg-red-500"
              onClick={() => navigate('/ghost-po')}
            />
            <StatCard
              loading={!dashboard}
              value={dashboard?.cards.vendor_decisions_pending ?? 0}
              label="Vendor Awards Pending"
              sub="Tender T-2091 · Steel"
              icon={<Users size={18} />}
              accent="bg-purple-500"
              onClick={() => navigate('/vendors')}
            />
          </div>

          {/* ── Executive Briefing ───────────────────────────── */}
          <div className="rounded-2xl border border-[var(--border)] bg-[var(--bg-surface)] overflow-hidden">
            {/* Header */}
            <div className="flex items-center justify-between px-6 py-4 border-b border-[var(--border)]">
              <div className="flex items-center gap-3">
                <div className={cn(
                  'flex h-8 w-8 items-center justify-center rounded-lg transition-all duration-300',
                  isPlayingAudio
                    ? 'bg-cyan-500/20 text-cyan-500 shadow-[0_0_14px_rgba(6,182,212,0.4)]'
                    : 'bg-[var(--bg-elevated)] text-[var(--text-secondary)]'
                )}>
                  <Volume2 size={16} />
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-[var(--text-primary)]">Executive Briefing</h3>
                  <p className="text-xs text-[var(--text-muted)]">AI-synthesized daily audio report</p>
                </div>
              </div>

              {/* Play button */}
              <button
                onClick={toggleBriefingAudio}
                disabled={!dashboard || audioLoading}
                className={cn(
                  'flex items-center gap-2 rounded-lg px-3.5 py-1.5 text-xs font-semibold transition-all duration-200 border',
                  !dashboard || audioLoading
                    ? 'opacity-40 cursor-not-allowed border-[var(--border)] text-[var(--text-muted)] bg-[var(--bg-elevated)]'
                    : isPlayingAudio
                    ? 'bg-cyan-500/15 border-cyan-500/40 text-cyan-500 shadow-[0_0_12px_rgba(6,182,212,0.25)]'
                    : hasBriefingAudio
                    ? 'bg-[var(--bg-elevated)] border-[var(--border)] text-[var(--text-primary)] hover:border-cyan-500/40 hover:text-cyan-500'
                    : 'bg-[var(--bg-elevated)] border-[var(--border)] text-[var(--text-muted)] cursor-not-allowed opacity-50'
                )}
              >
                {audioLoading ? (
                  <><Activity size={13} className="animate-spin" /><span>Loading…</span></>
                ) : isPlayingAudio ? (
                  <>
                    <Pause size={13} />
                    <span>Pause</span>
                    <span className="flex items-end gap-0.5 h-3 ml-0.5">
                      <span className="w-0.5 h-2.5 bg-cyan-500 animate-pulse rounded-full" />
                      <span className="w-0.5 h-1.5 bg-cyan-500 animate-pulse [animation-delay:0.15s] rounded-full" />
                      <span className="w-0.5 h-2 bg-cyan-500 animate-pulse [animation-delay:0.3s] rounded-full" />
                    </span>
                  </>
                ) : (
                  <>
                    <Play size={13} className={hasBriefingAudio ? 'fill-current' : ''} />
                    <span>{hasBriefingAudio ? 'Listen Briefing' : 'No Audio Yet'}</span>
                  </>
                )}
              </button>
            </div>

            {/* Body */}
            <div className="px-6 py-5">
              {dashboard ? (
                <div className="space-y-4">
                  {audioError && (
                    <div className="flex items-center gap-2 rounded-lg bg-red-500/10 border border-red-500/20 px-4 py-2.5 text-xs text-red-500">
                      <Zap size={13} />
                      Audio playback failed. The briefing may still be generating — try again in a moment.
                    </div>
                  )}
                  <p className="text-sm leading-relaxed text-[var(--text-primary)] font-medium">
                    "{dashboard.briefing.text}"
                  </p>
                  <div className="flex flex-wrap gap-2 pt-1">
                    <span className="text-[11px] text-[var(--text-muted)] flex items-center gap-1 mr-1">
                      <TrendingUp size={11} /> Quick nav:
                    </span>
                    {[
                      { label: 'PO Watchlist', path: '/ghost-po', color: 'amber' },
                      { label: 'Contract Risk', path: '/upload', color: 'sky' },
                      { label: 'Vendor Comparison', path: '/vendors', color: 'purple' },
                    ].map((item) => (
                      <button
                        key={item.path}
                        onClick={() => navigate(item.path)}
                        className={`rounded-lg px-3 py-1 text-xs font-medium transition-all
                          bg-${item.color}-500/10 text-${item.color}-600 dark:text-${item.color}-400
                          border border-${item.color}-500/20 hover:bg-${item.color}-500/20`}
                      >
                        {item.label} →
                      </button>
                    ))}
                  </div>
                </div>
              ) : (
                <div className="space-y-3">
                  <Skeleton className="h-4 w-full rounded" />
                  <Skeleton className="h-4 w-4/5 rounded" />
                  <Skeleton className="h-4 w-3/5 rounded" />
                  <div className="flex gap-2 pt-2">
                    <Skeleton className="h-7 w-24 rounded-lg" />
                    <Skeleton className="h-7 w-28 rounded-lg" />
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* ── Audit Feed ───────────────────────────────────── */}
          <div className="rounded-2xl border border-[var(--border)] bg-[var(--bg-surface)] overflow-hidden">
            <div className="flex items-center justify-between px-6 py-4 border-b border-[var(--border)]">
              <div className="flex items-center gap-3">
                <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[var(--bg-elevated)] text-[var(--text-secondary)]">
                  <ScrollText size={16} />
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-[var(--text-primary)]">Governance Activity</h3>
                  <p className="text-xs text-[var(--text-muted)]">Immutable audit ledger</p>
                </div>
              </div>
              <Button variant="ghost" onClick={() => navigate('/audit')}>
                Full Log <ArrowRight size={13} />
              </Button>
            </div>

            <div className="divide-y divide-[var(--border)]">
              {!events &&
                Array.from({ length: 4 }).map((_, i) => (
                  <div key={i} className="px-6 py-3.5">
                    <Skeleton className="h-4 w-full rounded" />
                  </div>
                ))}

              {events?.slice(0, 6).map((e) => {
                const conf = ACTION_CONFIG[e.action] || {
                  label: e.action.replace(/_/g, ' '),
                  dot: 'bg-sky-500',
                  badgeClass: 'bg-sky-500/10 text-sky-600 dark:text-sky-400 border border-sky-500/20',
                }
                return (
                  <div
                    key={e.id}
                    className="flex items-center gap-4 px-6 py-3.5 hover:bg-[var(--bg-elevated)] transition-colors text-xs"
                  >
                    <span className={`shrink-0 h-1.5 w-1.5 rounded-full ${conf.dot}`} />
                    <span className="mono text-[11px] text-[var(--text-muted)] shrink-0 w-28">
                      {formatDate(e.timestamp)}
                    </span>
                    <span className={cn('px-2 py-0.5 rounded-md text-[10px] font-bold uppercase tracking-wide shrink-0', conf.badgeClass)}>
                      {conf.label}
                    </span>
                    <span className="text-[var(--text-primary)] leading-relaxed truncate">{e.reasoning}</span>
                  </div>
                )
              })}

              {events?.length === 0 && (
                <div className="px-6 py-10 text-center text-sm text-[var(--text-muted)]">
                  No governance activity logged yet. Upload a contract to populate the ledger.
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  )
}
