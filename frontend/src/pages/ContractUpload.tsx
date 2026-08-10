import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  UploadCloud,
  FileText,
  Play,
  Terminal,
  Layers,
  Sparkles,
  CheckCircle2,
  AlertTriangle,
  ArrowRight,
  Clock,
  Cpu,
} from 'lucide-react'
import { PageHeader } from '@/components/layout/PageHeader'
import { Button } from '@/components/ui/Button'
import { uploadContract, getContractStatus } from '@/api/contracts'
import { usePolling } from '@/hooks/usePolling'
import { cn } from '@/lib/utils'
import type { ClauseProgressItem } from '@/api/types'

interface LogEntry {
  id: string
  timestamp: string
  source: 'SYSTEM' | 'PARSER' | 'AI_ENGINE' | 'VECTOR_DB'
  message: string
  level: 'info' | 'warn' | 'success' | 'process'
}

const PIPELINE_STAGES = [
  {
    key: 'extracting',
    title: 'Text Ingestion & OCR',
    desc: 'Extracting text streams via PyMuPDF with vision OCR fallback',
    icon: FileText,
  },
  {
    key: 'segmenting',
    title: 'Clause Segmentation',
    desc: 'Detecting structural clause boundaries and page coordinates',
    icon: Layers,
  },
  {
    key: 'scoring',
    title: 'Risk Classification',
    desc: 'Evaluating risk tiers with Google Gemini 2.5 Flash',
    icon: Cpu,
  },
  {
    key: 'finalizing',
    title: 'Vector Embeddings & Rollup',
    desc: 'Generating 768-dim semantic vectors and rolling up score',
    icon: Sparkles,
  },
]

function getStageIndex(status?: string): number {
  if (!status) return 0
  switch (status) {
    case 'processing':
    case 'extracting':
      return 0
    case 'segmenting':
      return 1
    case 'scoring':
      return 2
    case 'scored':
    case 'completed':
      return 4
    case 'error':
      return -1
    default:
      return 0
  }
}

const SAMPLE_FILE_NAME = 'buildcorp_master_agreement_2026.pdf'
const SAMPLE_PROJECT_ID = 'proj-demo'
const SAMPLE_VENDOR_ID = 'v-buildcorp'

type Stage = 'idle' | 'uploading' | 'processing' | 'error'

export default function ContractUpload() {
  const navigate = useNavigate()
  const [stage, setStage] = useState<Stage>('idle')
  const [drag, setDrag] = useState(false)
  const [fileName, setFileName] = useState('')
  const [fileSize, setFileSize] = useState<number>(0)
  const [errorMsg, setErrorMsg] = useState('')
  const [contractId, setContractId] = useState<string | null>(null)
  const [logs, setLogs] = useState<LogEntry[]>([])
  const [elapsedSeconds, setElapsedSeconds] = useState(0)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const logsEndRef = useRef<HTMLDivElement>(null)

  // Timer counter for real processing duration
  useEffect(() => {
    if (stage !== 'processing') return
    const timer = setInterval(() => {
      setElapsedSeconds((s) => s + 1)
    }, 1000)
    return () => clearInterval(timer)
  }, [stage])

  // Polling backend status every 1.8s
  const { data: status } = usePolling(
    () => (contractId ? getContractStatus(contractId) : Promise.resolve(null)),
    { enabled: stage === 'processing' && !!contractId, intervalMs: 1800 }
  )

  const stageIndex = getStageIndex(status?.status)
  const totalClauses = status?.progress?.total_clauses ?? 0
  const scoredClauses = status?.progress?.scored_clauses ?? 0
  const scoredItems = status?.progress?.scored_items ?? []

  // Add system log helper
  const addLog = (
    source: LogEntry['source'],
    message: string,
    level: LogEntry['level'] = 'info'
  ) => {
    const time = new Date().toTimeString().split(' ')[0]
    setLogs((prev) => [
      ...prev,
      {
        id: `${Date.now()}-${Math.random()}`,
        timestamp: time,
        source,
        message,
        level,
      },
    ])
  }

  // Generate real-time telemetry logs based on status polling changes
  const prevStatusRef = useRef<string | null>(null)
  const prevScoredCountRef = useRef<number>(0)

  useEffect(() => {
    if (!status) return

    // Stage change logs
    if (status.status !== prevStatusRef.current) {
      prevStatusRef.current = status.status
      if (status.status === 'extracting' || status.status === 'processing') {
        addLog('PARSER', `Received document "${fileName}". Parsing PDF structure...`, 'process')
      } else if (status.status === 'segmenting') {
        addLog('PARSER', 'Text extraction complete. Running semantic segmentation...', 'info')
      } else if (status.status === 'scoring') {
        addLog('AI_ENGINE', `Found ${totalClauses} distinct clauses. Initializing Gemini 2.5 risk evaluation...`, 'process')
      } else if (status.status === 'scored' || status.status === 'completed') {
        addLog('VECTOR_DB', 'Generated 768-dim embeddings via text-embedding-004.', 'success')
        addLog('SYSTEM', 'Contract risk analysis finalized successfully.', 'success')
      }
    }

    // Clause scoring progress logs
    if (scoredClauses > prevScoredCountRef.current && scoredItems.length > 0) {
      const newlyScored = scoredItems.slice(prevScoredCountRef.current, scoredClauses)
      newlyScored.forEach((item) => {
        const sec = item.section_number ? `Section ${item.section_number}` : `Page ${item.page}`
        const cat = item.category ? `[${item.category.toUpperCase()}]` : ''
        const tier = item.risk_tier ? item.risk_tier.toUpperCase() : 'SCORED'
        const level: LogEntry['level'] =
          item.risk_tier === 'high' ? 'warn' : item.risk_tier === 'medium' ? 'info' : 'success'
        addLog('AI_ENGINE', `Scored ${sec} ${cat} -> ${tier} RISK`, level)
      })
      prevScoredCountRef.current = scoredClauses
    }
  }, [status, fileName, totalClauses, scoredClauses, scoredItems])

  // Auto-scroll logs
  useEffect(() => {
    logsEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [logs])

  // Navigate when fully done after short celebratory delay
  useEffect(() => {
    if (!contractId) return
    if (status?.status === 'scored' || status?.status === 'completed') {
      const timer = setTimeout(() => {
        navigate(`/contracts/${contractId}`)
      }, 2400)
      return () => clearTimeout(timer)
    }
    if (status?.status === 'error') {
      setErrorMsg('Contract analysis failed. Please check the document format.')
      setStage('error')
    }
  }, [status?.status, contractId, navigate])

  async function handleFile(file: File | undefined) {
    if (!file) return
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setErrorMsg('Invalid file type. Please upload a PDF.')
      setStage('error')
      return
    }
    if (file.size > 20 * 1024 * 1024) {
      setErrorMsg('File is too large. Maximum size is 20MB.')
      setStage('error')
      return
    }
    setErrorMsg('')
    setFileName(file.name)
    setFileSize(file.size)
    setStage('uploading')
    setLogs([])
    prevScoredCountRef.current = 0
    prevStatusRef.current = null
    setElapsedSeconds(0)

    try {
      addLog('SYSTEM', `Uploading ${file.name} (${(file.size / 1024).toFixed(1)} KB)...`, 'process')
      const res = await uploadContract(file, SAMPLE_PROJECT_ID, SAMPLE_VENDOR_ID)
      setContractId(res.contract_id)
      setStage('processing')
      addLog('SYSTEM', `Uploaded. Assigned Pipeline Job ID: ${res.contract_id.slice(0, 8)}...`, 'info')
    } catch {
      setErrorMsg('Upload failed. Please try again.')
      setStage('error')
    }
  }

  function useSample() {
    setFileName(SAMPLE_FILE_NAME)
    setFileSize(142 * 1024)
    setErrorMsg('')
    setStage('uploading')
    setLogs([])
    prevScoredCountRef.current = 0
    prevStatusRef.current = null
    setElapsedSeconds(0)

    addLog('SYSTEM', `Loading sample contract "${SAMPLE_FILE_NAME}"...`, 'process')
    uploadContract(
      new File(['%PDF-1.4\n'], SAMPLE_FILE_NAME, { type: 'application/pdf' }),
      SAMPLE_PROJECT_ID,
      SAMPLE_VENDOR_ID
    )
      .then((res) => {
        setContractId(res.contract_id)
        setStage('processing')
        addLog('SYSTEM', `Assigned Pipeline Job ID: ${res.contract_id.slice(0, 8)}...`, 'info')
      })
      .catch(() => {
        setErrorMsg('Sample upload failed. Please try again.')
        setStage('error')
      })
  }

  const formatTime = (secs: number) => {
    const mins = Math.floor(secs / 60)
    const rem = secs % 60
    return `${mins.toString().padStart(2, '0')}:${rem.toString().padStart(2, '0')}`
  }

  // Render processing telemetry view
  if (stage === 'processing' || stage === 'uploading') {
    const isCompleted = status?.status === 'scored' || status?.status === 'completed'
    const progressPercent =
      stageIndex >= 4
        ? 100
        : stageIndex === 2 && totalClauses > 0
        ? Math.round(50 + (scoredClauses / totalClauses) * 40)
        : stageIndex === 1
        ? 35
        : 15

    return (
      <div className="space-y-6 pb-12 animate-fade-in">
        <PageHeader
          eyebrow="Pre-Signature Risk Intelligence"
          title="Live Pipeline Telemetry"
          description={`Analyzing "${fileName}"${fileSize ? ` (${(fileSize / 1024).toFixed(1)} KB)` : ''} through Meridian's deep contract extraction & multi-tier risk engine.`}
          actions={
            <div className="flex items-center gap-3">
              <div className="glass-panel px-3.5 py-1.5 rounded-xl flex items-center gap-2 text-xs font-mono text-cyan-300">
                <Clock size={13} className="text-cyan-400 animate-spin" style={{ animationDuration: '4s' }} />
                <span>Elapsed: {formatTime(elapsedSeconds)}</span>
              </div>
              {isCompleted ? (
                <Button
                  variant="primary"
                  onClick={() => contractId && navigate(`/contracts/${contractId}`)}
                  className="animate-pulse"
                >
                  View Full Report <ArrowRight size={15} />
                </Button>
              ) : null}
            </div>
          }
        />

        {/* Global Progress Bar */}
        <div className="glass-card p-5 rounded-2xl">
          <div className="flex items-center justify-between text-xs font-mono mb-2.5">
            <span className="text-[var(--text-primary)] flex items-center gap-2">
              <span className="h-2 w-2 rounded-full bg-cyan-400 animate-ping" />
              Status: <span className="text-cyan-400 font-bold uppercase">{status?.status || 'Processing'}</span>
              {totalClauses > 0 && (
                <span className="text-[var(--text-secondary)]">
                  ({scoredClauses}/{totalClauses} clauses scored)
                </span>
              )}
            </span>
            <span className="text-cyan-300 font-bold">{progressPercent}%</span>
          </div>
          <div className="h-2 w-full rounded-full bg-[var(--bg-surface)] overflow-hidden p-0.5 border border-[var(--border)]">
            <div
              className="h-full rounded-full bg-gradient-to-r from-cyan-500 via-blue-500 to-indigo-500 transition-all duration-700 shadow-[0_0_12px_rgba(6,182,212,0.8)]"
              style={{ width: `${progressPercent}%` }}
            />
          </div>
        </div>

        {/* Main 2-Column Telemetry Dashboard */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Left Column: Stages */}
          <div className="lg:col-span-5 space-y-3">
            <div className="text-xs font-mono font-semibold uppercase tracking-wider text-[var(--text-secondary)] px-1">
              Pipeline Checkpoints
            </div>
            {PIPELINE_STAGES.map((stageItem, idx) => {
              const isDone = idx < stageIndex
              const isActive = idx === stageIndex
              const isPending = idx > stageIndex

              return (
                <div
                  key={stageItem.key}
                  className={cn(
                    'glass-card rounded-2xl p-4 transition-all duration-500 relative overflow-hidden',
                    isActive && 'border-cyan-500/50 bg-cyan-500/[0.07] shadow-[0_0_24px_rgba(6,182,212,0.2)]',
                    isDone && 'border-emerald-500/30 bg-emerald-500/[0.03]',
                    isPending && 'opacity-40'
                  )}
                >
                  {isActive && (
                    <div className="absolute top-0 left-0 bottom-0 w-1 bg-gradient-to-b from-cyan-400 to-blue-500 shadow-[0_0_10px_#22d3ee]" />
                  )}
                  <div className="flex items-start gap-3.5">
                    <div
                      className={cn(
                        'flex h-9 w-9 shrink-0 items-center justify-center rounded-xl font-mono text-xs transition-all duration-300',
                        isDone && 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40 shadow-[0_0_12px_rgba(5,223,114,0.3)]',
                        isActive && 'bg-cyan-500/20 text-cyan-300 border border-cyan-400/50 animate-pulse shadow-[0_0_16px_rgba(6,182,212,0.4)]',
                        isPending && 'bg-[var(--bg-surface)] text-[var(--text-secondary)] border border-[var(--border)]'
                      )}
                    >
                      {isDone ? <CheckCircle2 size={16} /> : idx + 1}
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center justify-between">
                        <h4
                          className={cn(
                            'text-sm font-semibold tracking-tight',
                            isActive ? 'text-cyan-300' : isDone ? 'text-emerald-300' : 'text-[var(--text-secondary)]'
                          )}
                        >
                          {stageItem.title}
                        </h4>
                        {isActive && (
                          <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-cyan-400/10 text-cyan-300 border border-cyan-400/30 animate-pulse">
                            ACTIVE
                          </span>
                        )}
                        {isDone && (
                          <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-emerald-400/10 text-emerald-300 border border-emerald-400/30">
                            DONE
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-[var(--text-secondary)] mt-1 leading-relaxed">{stageItem.desc}</p>
                    </div>
                  </div>
                </div>
              )
            })}
          </div>

          {/* Right Column: Live Terminal Stream */}
          <div className="lg:col-span-7 flex flex-col">
            <div className="text-xs font-mono font-semibold uppercase tracking-wider text-[var(--text-secondary)] px-1 mb-3 flex items-center justify-between">
              <span className="flex items-center gap-2">
                <Terminal size={14} className="text-cyan-400" />
                Live Execution Logs
              </span>
              <span className="text-[11px] text-[var(--text-secondary)]">Auto-streaming</span>
            </div>

            <div className="glass-terminal rounded-2xl flex-1 flex flex-col overflow-hidden min-h-[380px] max-h-[460px] border border-cyan-500/20 shadow-[0_0_30px_rgba(6,182,212,0.1)]">
              {/* Terminal Window Bar */}
              <div className="flex items-center justify-between border-b border-[var(--border)] px-4 py-2.5 bg-black/40">
                <div className="flex items-center gap-2">
                  <span className="h-2.5 w-2.5 rounded-full bg-rose-500/80" />
                  <span className="h-2.5 w-2.5 rounded-full bg-amber-500/80" />
                  <span className="h-2.5 w-2.5 rounded-full bg-emerald-500/80" />
                  <span className="ml-2 font-mono text-[11px] text-[var(--text-secondary)]">meridian-pipeline-worker</span>
                </div>
                <div className="text-[10px] font-mono text-cyan-400/80 uppercase">Gemini 2.5 Flash</div>
              </div>

              {/* Log Stream Output */}
              <div className="flex-1 overflow-y-auto p-4 space-y-2 font-mono text-xs leading-relaxed selection:bg-cyan-500/30">
                {logs.map((log) => (
                  <div key={log.id} className="flex items-start gap-2.5">
                    <span className="text-[var(--text-secondary)] text-[11px] shrink-0">[{log.timestamp}]</span>
                    <span
                      className={cn(
                        'px-1.5 py-0.2 rounded text-[10px] font-bold shrink-0',
                        log.source === 'AI_ENGINE' && 'bg-purple-500/20 text-purple-300 border border-purple-500/30',
                        log.source === 'PARSER' && 'bg-blue-500/20 text-blue-300 border border-blue-500/30',
                        log.source === 'VECTOR_DB' && 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/30',
                        log.source === 'SYSTEM' && 'bg-slate-500/20 text-[var(--text-primary)] border border-slate-500/30'
                      )}
                    >
                      {log.source}
                    </span>
                    <span
                      className={cn(
                        'flex-1',
                        log.level === 'warn' && 'text-rose-300 font-semibold',
                        log.level === 'success' && 'text-emerald-300 font-medium',
                        log.level === 'process' && 'text-cyan-300',
                        log.level === 'info' && 'text-[var(--text-primary)]'
                      )}
                    >
                      {log.message}
                    </span>
                  </div>
                ))}
                {!isCompleted && (
                  <div className="flex items-center gap-2 pt-1 text-cyan-400 font-mono text-xs">
                    <span className="text-[var(--text-secondary)]">&gt;</span>
                    <span>Processing live payload</span>
                    <span className="terminal-cursor" />
                  </div>
                )}
                <div ref={logsEndRef} />
              </div>
            </div>
          </div>
        </div>

        {/* Live Scored Clauses Feed */}
        {scoredItems.length > 0 && (
          <div className="space-y-3 pt-4 animate-fade-in-up">
            <div className="flex items-center justify-between px-1">
              <h3 className="text-sm font-semibold tracking-tight text-[var(--text-primary)] flex items-center gap-2">
                <Sparkles size={16} className="text-cyan-400" />
                Live Extracted & Scored Clauses ({scoredItems.length})
              </h3>
              <span className="text-xs font-mono text-[var(--text-secondary)]">Streamed from risk engine</span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
              {scoredItems.map((item: ClauseProgressItem) => {
                const tierColor =
                  item.risk_tier === 'high'
                    ? 'glow-pill-red'
                    : item.risk_tier === 'medium'
                    ? 'glow-pill-amber'
                    : 'glow-pill-green'

                return (
                  <div
                    key={item.id}
                    className="glass-card p-3.5 rounded-xl border border-[var(--border)] hover:border-cyan-500/30 transition-all text-xs space-y-2"
                  >
                    <div className="flex items-center justify-between font-mono">
                      <span className="text-[var(--text-secondary)]">
                        Page {item.page} {item.section_number ? `· Sec ${item.section_number}` : ''}
                      </span>
                      <span className={cn('px-2 py-0.5 rounded-full text-[10px] font-bold uppercase', tierColor)}>
                        {item.risk_tier} risk
                      </span>
                    </div>
                    {item.category && (
                      <div className="text-cyan-300 font-medium tracking-wide">{item.category}</div>
                    )}
                    {item.preview && (
                      <p className="text-[var(--text-secondary)] line-clamp-2 leading-relaxed italic text-[11.5px]">
                        "{item.preview}"
                      </p>
                    )}
                  </div>
                )
              })}
            </div>
          </div>
        )}
      </div>
    )
  }

  // Idle Dropzone Screen
  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        eyebrow="Pre-Signature Analysis · Mode 1"
        title="Upload Contract"
        description="Upload a supplier agreement, sub-contract, or master framework to extract clauses, score hidden liabilities, and surface negotiation leverage points."
      />

      <div
        onDragOver={(e) => {
          e.preventDefault()
          setDrag(true)
        }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => {
          e.preventDefault()
          setDrag(false)
          handleFile(e.dataTransfer.files?.[0])
        }}
        onClick={() => fileInputRef.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') fileInputRef.current?.click()
        }}
        className={cn(
          'relative flex cursor-pointer flex-col items-center justify-center rounded-3xl border-2 border-dashed p-16 text-center transition-all duration-500 backdrop-blur-2xl overflow-hidden',
          drag
            ? 'scale-[1.01] border-cyan-400 bg-cyan-500/10 shadow-[0_0_40px_rgba(6,182,212,0.3)]'
            : 'border-[var(--border)] bg-[var(--card-bg)] hover:border-cyan-400/50 hover:bg-[var(--bg-surface)] shadow-[0_8px_32px_rgba(0,0,0,0.4)]'
        )}
      >
        {/* Subtle background glow orb */}
        <div className="pointer-events-none absolute h-64 w-64 rounded-full bg-cyan-500/15 blur-3xl" />

        <div className="relative mb-5 flex h-20 w-20 items-center justify-center rounded-2xl bg-gradient-to-tr from-cyan-500/20 via-blue-500/20 to-indigo-500/20 border border-cyan-400/30 shadow-[0_0_24px_rgba(6,182,212,0.25)]">
          <UploadCloud
            size={36}
            className={cn(
              'text-cyan-300 transition-all duration-300',
              drag && 'scale-125 text-cyan-200 drop-shadow-[0_0_12px_#22d3ee]'
            )}
          />
        </div>

        <div className="relative text-lg font-bold text-[var(--text-primary)] tracking-tight">
          Drop your PDF contract here, or <span className="text-cyan-400 underline decoration-cyan-400/40 underline-offset-4">browse files</span>
        </div>
        <div className="relative mt-2 text-xs font-medium text-[var(--text-secondary)]">
          Supports multi-page Master Services Agreements, Framework Contracts, &amp; Amendments &middot; max 20MB
        </div>

        {stage === 'error' && (
          <div className="mt-4 flex items-center gap-2 rounded-xl bg-rose-500/10 border border-rose-500/30 px-4 py-2 text-xs font-semibold text-rose-300 shadow-[0_0_15px_rgba(244,63,94,0.2)]">
            <AlertTriangle size={14} />
            {errorMsg}
          </div>
        )}

        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf"
          className="hidden"
          onChange={(e) => handleFile(e.target.files?.[0])}
        />
      </div>

      <div className="flex flex-wrap items-center justify-between gap-4 pt-2">
        <div className="flex items-center gap-3">
          <Button variant="secondary" onClick={useSample}>
            <Play size={14} className="text-cyan-400" />
            Try with Sample Master Agreement
          </Button>
          <span className="mono flex items-center gap-1.5 text-xs text-[var(--text-secondary)]">
            <FileText size={13} className="text-[var(--text-secondary)]" />
            {SAMPLE_FILE_NAME}
          </span>
        </div>

        <div className="text-xs font-mono text-[var(--text-secondary)]">
          Powered by PyMuPDF + Gemini 2.5 Flash + pgvector
        </div>
      </div>
    </div>
  )
}
