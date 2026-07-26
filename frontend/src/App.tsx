import { Route, Routes } from 'react-router-dom'
import { AppShell } from '@/components/layout/AppShell'
import Dashboard from '@/pages/Dashboard'
import ContractUpload from '@/pages/ContractUpload'
import ContractReport from '@/pages/ContractReport'
import GhostPOWatchlist from '@/pages/GhostPOWatchlist'
import VendorComparison from '@/pages/VendorComparison'
import NegotiationSim from '@/pages/NegotiationSim'
import CollusionGraph from '@/pages/CollusionGraph'
import AuditTrail from '@/pages/AuditTrail'

function App() {
  return (
    <AppShell>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/upload" element={<ContractUpload />} />
        <Route path="/contracts/:contractId" element={<ContractReport />} />
        <Route path="/ghost-po" element={<GhostPOWatchlist />} />
        <Route path="/vendors" element={<VendorComparison />} />
        <Route path="/negotiation-sim" element={<NegotiationSim />} />
        <Route path="/collusion" element={<CollusionGraph />} />
        <Route path="/audit" element={<AuditTrail />} />
      </Routes>
    </AppShell>
  )
}

export default App
