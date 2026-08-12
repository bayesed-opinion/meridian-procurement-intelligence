import type { ReactNode } from 'react'
import { useLocation } from 'react-router-dom'
import { Sidebar } from './Sidebar'
import { Header } from './Header'
import { VoiceMic } from '@/components/voice/VoiceMic'
import { VOICE_ENABLED } from '@/lib/constants'

// The single seeded tender everything in this demo revolves around --
// same literal VendorComparison.tsx and CollusionGraph.tsx already use.
const DEMO_TENDER_ID = '00000000-0000-0000-0000-000000000020'

// VoiceMic was previously mounted here with a hardcoded contextType="dashboard"
// and no contextId, regardless of which page was actually showing -- so a
// mic question asked from, say, the Ghost PO Watchlist was answered as if
// it came from the dashboard, and any intent needing a contract/tender id
// always hit the "I need to know which contract you mean" fallback (or, for
// what_needs_attention, which needs no id at all, the SAME ghost-PO answer
// every time regardless of what was actually asked -- this is why voice
// looked completely broken). Deriving context from the route instead makes
// the mic answer the screen the user is actually looking at, matching
// docs/09_voice_experience.md's own worked example (mic tapped on a
// contract report -> context_type="contract", context_id=that contract).
function voiceContextFromPath(pathname: string): {
  contextType: 'dashboard' | 'contract' | 'vendor' | 'ghostpo' | 'negotiation_sim'
  contextId?: string
} {
  const contractMatch = pathname.match(/^\/contracts\/([^/]+)/)
  if (contractMatch) return { contextType: 'contract', contextId: contractMatch[1] }
  if (pathname.startsWith('/vendors')) return { contextType: 'vendor', contextId: DEMO_TENDER_ID }
  if (pathname.startsWith('/ghost-po')) return { contextType: 'ghostpo' }
  if (pathname.startsWith('/negotiation-sim')) return { contextType: 'negotiation_sim' }
  // /upload, /audit, /collusion, /dashboard have no matching backend
  // CONTEXT_TYPES entry -- "dashboard" is the same safe default
  // route_voice_query() itself falls back to for anything unrecognized.
  return { contextType: 'dashboard' }
}

export function AppShell({ children }: { children: ReactNode }) {
  const location = useLocation()
  const voiceContext = voiceContextFromPath(location.pathname)

  return (
    <div className="relative flex h-screen w-full overflow-hidden bg-bg-primary text-text-primary">
      <div className="app-mesh" />
      <Sidebar />
      <div className="relative z-10 flex flex-1 flex-col overflow-hidden">
        <Header />
        <main className="flex-1 overflow-y-auto px-8 py-7">
          <div
            key={location.pathname}
            className="mx-auto max-w-6xl animate-fade-in-up"
          >
            {children}
          </div>
        </main>
      </div>
      {VOICE_ENABLED && (
        <VoiceMic
          key={location.pathname}
          contextType={voiceContext.contextType}
          contextId={voiceContext.contextId}
        />
      )}
    </div>
  )
}
