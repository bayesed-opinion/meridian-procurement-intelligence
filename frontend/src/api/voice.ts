import { apiClient, mockDelay, USE_MOCK } from './client'
import type { VoiceQueryResult } from './types'

// Voice track status was undecided as of the July 25 cut-line. This module is wired
// but unused until a page actually calls it — safe to leave in place either way.
export async function queryVoice(
  audioBlob: Blob,
  contextType:
    'dashboard' | 'contract' | 'vendor' | 'ghostpo' | 'negotiation_sim',
  contextId?: string
): Promise<VoiceQueryResult> {
  if (USE_MOCK) {
    return mockDelay(
      {
        transcript: 'Any risky clauses in this contract?',
        intent: 'find-risk',
        response_text:
          'This contract has 3 high-risk clauses. The most critical is clause 2.1 — liability capped at zero.',
        audio_url: null,
        citations: [
          { type: 'clause', id: 'cl-2-1', label: 'Clause 2.1', page: 2 },
        ],
        confidence: 'high',
      },
      900
    )
  }
  const form = new FormData()
  form.append('audio', audioBlob, 'recording.webm')
  form.append('context_type', contextType)
  if (contextId) form.append('context_id', contextId)
  const token = localStorage.getItem('meridian_token')
  const baseURL = apiClient.defaults.baseURL || '/api/v1'
  
  let res: Response
  try {
    res = await fetch(`${baseURL}/voice/query`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: form,
    })
  } catch {
    // The browser's own "Failed to fetch" TypeError -- the request never
    // even reached the server (backend down, wrong port, network drop).
    // That raw message means nothing to anyone who isn't reading source,
    // so say what's actually true instead.
    throw new Error("Couldn't reach the Meridian backend. Is the server running?")
  }

  if (res.status === 401) throw new Error('Your session has ended. Sign in again.')
  if (!res.ok) {
    // Preserve whatever the backend actually said (e.g. "No speech detected
    // in audio", or an FFmpeg/decode failure) instead of a generic message
    // -- a silently-swallowed error here is exactly what made past voice
    // failures look like the mic doing "nothing" with zero feedback.
    const detail = await res.json().catch(() => null)
    throw new Error(detail?.detail ?? `Voice query failed (${res.status})`)
  }

  return res.json()
}
