import type { ReactNode } from 'react'
import { useLocation } from 'react-router-dom'
import { Sidebar } from './Sidebar'
import { VoiceMic } from '@/components/voice/VoiceMic'
import { VOICE_ENABLED } from '@/lib/constants'

export function AppShell({ children }: { children: ReactNode }) {
  const location = useLocation()

  return (
    <div className="relative flex h-screen w-full overflow-hidden bg-bg-primary text-text-primary">
      <div className="app-mesh" />
      <Sidebar />
      <main className="relative z-10 flex-1 overflow-y-auto px-8 py-7">
        <div
          key={location.pathname}
          className="mx-auto max-w-6xl animate-fade-in-up"
        >
          {children}
        </div>
      </main>
      {VOICE_ENABLED && <VoiceMic contextType="dashboard" />}
    </div>
  )
}
