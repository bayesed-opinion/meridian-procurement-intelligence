import type { LucideIcon } from 'lucide-react'
import {
  LayoutDashboard,
  Upload,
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
export const VOICE_ENABLED = true

export const NAV_ITEMS: NavItem[] = [
  { label: 'Dashboard', path: '/dashboard', icon: LayoutDashboard },
  { label: 'Upload Contract', path: '/upload', icon: Upload },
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

// Matches the 6 signal keys collusion_engine.py's WEIGHTS dict scores pairs
// on. The raw slug (e.g. "shared_ip_subnet") is what the backend sends and
// is fine as a technical label, but reads as meaningless jargon in a detail
// panel meant to explain *why* two vendors were flagged -- this pairs each
// slug with the actual plain-English claim it represents.
export const SIGNAL_LABELS: Record<string, { label: string; description: string }> = {
  shared_ip_subnet: {
    label: 'Shared IP subnet',
    description: 'Bids were submitted from the same /24 network block.',
  },
  shared_address: {
    label: 'Shared registration address',
    description: 'Both vendors are registered at the exact same address.',
  },
  shared_bank_prefix: {
    label: 'Shared bank account prefix',
    description: 'Both vendors settle through the same bank branch/account prefix.',
  },
  bid_timing: {
    label: 'Synchronized bid timing',
    description: 'Bids on shared tenders were submitted within seconds of each other.',
  },
  price_clustering: {
    label: 'Price clustering',
    description: 'Bid prices on shared tenders were suspiciously close together.',
  },
  price_rotation: {
    label: 'Price rotation',
    description: 'The two vendors alternate who bids lower across shared tenders — a classic bid-rotation pattern.',
  },
}
