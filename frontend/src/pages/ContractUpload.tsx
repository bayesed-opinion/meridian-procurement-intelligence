import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { FileText, Play, UploadCloud } from 'lucide-react'
import { PageHeader } from '@/components/layout/PageHeader'
import { Card } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { uploadContract, getContractStatus } from '@/api/contracts'
import { usePolling } from '@/hooks/usePolling'
import { cn } from '@/lib/utils'

const PIPELINE = [
  'Extracting text (PyMuPDF · OCR fallback)',
  'Segmenting clauses with page references',
  'Scoring risk per clause',
  'Generating clause embeddings',
]

const SAMPLE_FILE_NAME = 'buildcorp_master_agreement_2026.pdf'
const SAMPLE_PROJECT_ID = 'proj-demo'
const SAMPLE_VENDOR_ID = 'v-buildcorp'

type Stage = 'idle' | 'uploading' | 'processing' | 'error'

export default function ContractUpload() {
  const navigate = useNavigate()
  const [stage, setStage] = useState<Stage>('idle')
  const [drag, setDrag] = useState(false)
  const [fileName, setFileName] = useState('')
  const [errorMsg, setErrorMsg] = useState('')
  const [contractId, setContractId] = useState<string | null>(null)
  const [stepIndex, setStepIndex] = useState(0)
  const fileInputRef = useRef<HTMLInputElement>(null)

  const { data: status } = usePolling(
    () => (contractId ? getContractStatus(contractId) : Promise.resolve(null)),
    { enabled: stage === 'processing' && !!contractId, intervalMs: 1200 }
  )

  useEffect(() => {
    if (stage !== 'processing') return
    const iv = setInterval(
      () => setStepIndex((i) => Math.min(i + 1, PIPELINE.length)),
      650
    )
    return () => clearInterval(iv)
  }, [stage])

  useEffect(() => {
    const done = status?.status === 'scored' || status?.status === 'completed'
    if (done && stepIndex >= PIPELINE.length && contractId) {
      navigate(`/contracts/${contractId}`)
    }
  }, [status, stepIndex, contractId, navigate])

  async function handleFile(file: File | undefined) {
    if (!file) return
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setErrorMsg('Invalid file type. Please upload a PDF.')
      setStage('error')
      return
    }
    setErrorMsg('')
    setFileName(file.name)
    setStage('uploading')
    setStepIndex(0)
    try {
      const res = await uploadContract(
        file,
        SAMPLE_PROJECT_ID,
        SAMPLE_VENDOR_ID
      )
      setContractId(res.contract_id)
      setStage('processing')
    } catch {
      setErrorMsg('Upload failed. Please try again.')
      setStage('error')
    }
  }

  function useSample() {
    setFileName(SAMPLE_FILE_NAME)
    setErrorMsg('')
    setStage('uploading')
    setStepIndex(0)
    uploadContract(
      new File([], SAMPLE_FILE_NAME),
      SAMPLE_PROJECT_ID,
      SAMPLE_VENDOR_ID
    ).then((res) => {
      setContractId(res.contract_id)
      setStage('processing')
    })
  }

  if (stage === 'processing' || stage === 'uploading') {
    return (
      <div>
        <PageHeader
          eyebrow="Pre-signature · Mode 1"
          title="Analyzing contract"
          description={fileName}
        />
        <Card className="max-w-xl p-5">
          {PIPELINE.map((step, i) => (
            <div
              key={step}
              className="flex items-center gap-3 py-2 transition-opacity"
              style={{ opacity: i <= stepIndex ? 1 : 0.35 }}
            >
              <span
                className={cn(
                  'mono flex h-5 w-5 items-center justify-center rounded-full border text-[11px] transition-all duration-300',
                  i < stepIndex &&
                    'border-transparent bg-accent-green text-black shadow-glow-green',
                  i === stepIndex &&
                    'animate-glow-pulse border-accent-blue text-accent-blue',
                  i > stepIndex && 'border-border text-text-muted'
                )}
              >
                {i < stepIndex ? '✓' : i + 1}
              </span>
              <span
                className={cn('text-sm', i === stepIndex && 'font-semibold')}
              >
                {step}
              </span>
            </div>
          ))}
        </Card>
      </div>
    )
  }

  return (
    <div>
      <PageHeader
        eyebrow="Pre-signature · Mode 1"
        title="Upload Contract"
        description="Upload a draft contract to see its risk score and riskiest clauses before you sign."
      />

      <Card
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
          'flex cursor-pointer flex-col items-center border-dashed p-14 text-center transition-all duration-300',
          drag
            ? 'scale-[1.01] border-accent-blue bg-accent-blue/5 shadow-glow-blue'
            : 'border-border'
        )}
        style={{ borderWidth: 1.5 }}
      >
        <UploadCloud
          size={30}
          className={cn(
            'mb-3 text-accent-blue transition-transform duration-300',
            drag && 'animate-float scale-110'
          )}
        />
        <div className="text-base font-semibold text-text-primary">
          Drop a contract here, or click to browse
        </div>
        <div className="mt-1 text-xs text-text-secondary">
          PDF only &middot; max 20MB
        </div>
        {stage === 'error' && (
          <div className="mt-3 text-sm font-medium text-accent-red">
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
      </Card>

      <div className="mt-4 flex items-center gap-3">
        <Button variant="secondary" onClick={useSample}>
          <Play size={14} />
          Use sample contract
        </Button>
        <span className="mono flex items-center gap-1.5 text-xs text-text-muted">
          <FileText size={12} />
          {SAMPLE_FILE_NAME}
        </span>
      </div>
    </div>
  )
}
