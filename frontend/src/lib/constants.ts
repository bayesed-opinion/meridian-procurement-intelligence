import type { LucideIcon } from 'lucide-react'
import {
  LayoutDashboard,
  Upload,
  FileText,
  Radar,
  Scale,
  PhoneCall,
  Share2,
  ScrollText,
} from 'lucide-react'

export interface NavItem {
  label: string
  path: string
  icon: LucideIcon
}

// Flip once Antareep confirms the voice track survived the July 25 cut-line
// (T-210/T-211/T-212 done). VoiceMic is fully wired but stays dormant until then.
export const VOICE_ENABLED = false

export const NAV_ITEMS: NavItem[] = [
  { label: 'Dashboard', path: '/', icon: LayoutDashboard },
  { label: 'Upload Contract', path: '/upload', icon: Upload },
  {
    label: 'Contract Report',
    path: '/contracts/c-buildcorp-01',
    icon: FileText,
  },
  { label: 'Ghost PO Watchlist', path: '/ghost-po', icon: Radar },
  { label: 'Vendor Comparison', path: '/vendors', icon: Scale },
  { label: 'Negotiation Sim', path: '/negotiation-sim', icon: PhoneCall },
  { label: 'Collusion Graph', path: '/collusion', icon: Share2 },
  { label: 'Audit Trail', path: '/audit', icon: ScrollText },
]

export const CATEGORY_LABELS: Record<string, string> = {
  liability: 'Liability',
  termination: 'Termination',
  payment: 'Payment',
  force_majeure: 'Force Majeure',
  delivery: 'Delivery',
  ip_confidentiality: 'IP & Confidentiality',
  scope: 'Scope',
}

export const CRITERION_LABELS: Record<string, string> = {
  past_performance: 'Past Performance',
  price_competitiveness: 'Price',
  contract_terms: 'Contract Terms',
  financial_stability: 'Financial Stability',
  local_preference: 'Local Preference',
}
