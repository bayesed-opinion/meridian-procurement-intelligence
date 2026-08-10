import { useRef, useState } from 'react'
import { queryVoice } from '@/api/voice'
import type { VoiceQueryResult } from '@/api/types'
import { useAudio } from './useAudio'

export type VoiceState = 'idle' | 'listening' | 'processing' | 'speaking'

interface UseVoiceOptions {
  contextType:
    'dashboard' | 'contract' | 'vendor' | 'ghostpo' | 'negotiation_sim'
  contextId?: string
  onCitation?: (citation: VoiceQueryResult['citations'][number]) => void
}

// Wires MediaRecorder -> POST /voice/query -> TTS playback. Kept as an isolated
// hook (not mounted anywhere by default) until the July 25 voice cut-line is
// confirmed alive — see docs/08_agent_instructions.md T-213.
export function useVoice({
  contextType,
  contextId,
  onCitation,
}: UseVoiceOptions) {
  const [state, setState] = useState<VoiceState>('idle')
  const [result, setResult] = useState<VoiceQueryResult | null>(null)
  const recorderRef = useRef<MediaRecorder | null>(null)
  const chunksRef = useRef<Blob[]>([])
  const audio = useAudio()

  async function startListening() {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const recorder = new MediaRecorder(stream)
      chunksRef.current = []
      recorder.ondataavailable = (e) => chunksRef.current.push(e.data)
      recorder.onstop = () => {
        stream.getTracks().forEach((t) => t.stop())
        handleRecordingComplete()
      }
      recorder.start()
      recorderRef.current = recorder
      setState('listening')
    } catch {
      setState('idle')
    }
  }

  function stopListening() {
    recorderRef.current?.stop()
  }

  async function handleRecordingComplete() {
    setState('processing')
    const blob = new Blob(chunksRef.current, { type: 'audio/webm' })
    try {
      const res = await queryVoice(blob, contextType, contextId)
      setResult(res)
      res.citations.forEach((c) => onCitation?.(c))
      setState('speaking')
      if (res.audio_url) {
        // audio_url is a relative path like /api/v1/voice/audio/xxx
        // Prepend the backend origin so the browser can fetch it
        const backendOrigin = (import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1').replace(/\/api\/v1$/, '')
        const fullUrl = `${backendOrigin}${res.audio_url}`
        audio.play(fullUrl, () => setState('idle'))
      } else {
        const estMs = Math.max(1200, res.response_text.split(' ').length * 220)
        setTimeout(() => setState('idle'), estMs)
      }
    } catch {
      setState('idle')
    }
  }

  function interrupt() {
    audio.stop()
    setState('idle')
  }

  function toggle() {
    if (state === 'idle') startListening()
    else if (state === 'listening') stopListening()
    else if (state === 'speaking') interrupt()
  }

  return { state, result, toggle }
}
