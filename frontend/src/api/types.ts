export type RiskTier = 'high' | 'medium' | 'low' | 'none' | 'unscored'

export interface Clause {
  clause_id: string
  section_number: string
  page: number
  text: string
  category: string
  risk_tier: RiskTier
  explanation: string
  confidence: 'high' | 'medium' | 'low'
}

export interface TopDriver {
  clause_id: string
  category: string
  risk_tier: RiskTier
  summary: string
  section_number?: string | null
}

export interface ContractReportData {
  contract_id: string
  filename: string
  status: 'processing' | 'scored' | 'failed'
  overall_risk_score: number
  top_drivers: TopDriver[]
  clauses: Clause[]
  scored_at: string
}

export interface ContractSummary {
  contract_id: string
  filename: string
  status: string
  overall_risk_score: number | null
  vendor_name: string | null
  uploaded_at: string
}

export interface ClauseProgressItem {
  id: string
  section_number?: string
  page: number
  category?: string
  risk_tier?: RiskTier
  preview?: string
}

export interface ContractStatus {
  contract_id: string
  filename: string
  status: string
  stage: string
  progress?: {
    total_clauses: number
    scored_clauses: number
    current_stage: string
    current_clause_title?: string
    scored_items?: ClauseProgressItem[]
    activities?: string[]
  }
}

export interface DrivingSignal {
  signal_type: string
  value?: number
  description: string
  clause_id?: string
  category?: string
  invoice_id?: string
  delta?: number
}

export interface WatchlistItem {
  po_id: string
  contract_id?: string
  vendor_name: string
  po_value: number
  risk_score: number
  driving_signals: DrivingSignal[]
  category?: string | null
  order_date?: string | null
  computed_at?: string | null
}

export interface Invoice {
  invoice_id: string
  po_id: string
  vendor_id: string
  amount: number
  po_value: number
  payment_terms: string
  submitted_at: string
  mismatch_type: string | null
  mismatch_delta: number | null
  reconciled: boolean
}

export interface CriterionScore {
  criterion: string
  score: number
  reasoning: string
  cited_clause_id: string | null
}

export interface RankedVendor {
  vendor_id: string
  vendor_name: string
  overall_score: number
  scores: Record<string, number>
  criteria_scores?: CriterionScore[]
  cited_clause_id: string | null
  reasoning: string
}

export interface Counterfactual {
  winning_vendor_id: string
  runner_up_id: string
  flipping_criterion: string
  required_delta: number
  explanation: string
}

export interface VendorComparisonData {
  ranked_vendors: RankedVendor[]
  counterfactual: Counterfactual | null
}

// Every engine that calls log_action() writes its own citations shape --
// ghostpo/invoice use {type, id}, counterfactual adds {role}, vendor
// scoring uses {criterion, cited_clause_id}, negotiation uses
// {section, clause_id}, voice uses {entity_id}. Genuinely heterogeneous,
// not a bug to type away -- see normalizeCitation() in AuditTrail.tsx,
// which is what actually makes sense of each shape.
export type AuditCitation = Record<string, string | number | null | undefined>

export interface AuditEvent {
  id: string
  entity_type: string
  action: string
  actor: string
  reasoning: string
  citations: AuditCitation[]
  timestamp: string
}

export interface DashboardData {
  cards: {
    contracts_pending: number
    po_watchlist_count: number
    vendor_decisions_pending: number
    high_risk_signals: number
  }
  briefing: {
    text: string
    audio_url: string | null
    generated_at: string
  }
}

export interface Contradiction {
  claim: string
  actual_clause: { clause_id: string; section: string; text: string }
  explanation: string
  severity: 'high' | 'medium' | 'low'
}

export interface NegotiationSimResult {
  transcript: string
  contradictions: Contradiction[]
  cached: boolean
  audio_url?: string | null
}

export interface CollusionNode {
  id: string
  name: string
  cluster: number
  city?: string
  address?: string
  lat?: number
  lng?: number
}

export interface CollusionEdge {
  source: string
  target: string
  sourceName: string
  targetName: string
  weight: number
  signal: string
  kind: string
  signals: string[]
}

export interface CollusionCluster {
  cluster_id: number
  label: string
  score: number
  members: string[]
  memberNames: string[]
}

export interface CollusionData {
  nodes: CollusionNode[]
  edges: CollusionEdge[]
  clusters: CollusionCluster[]
}

export interface VoiceQueryResult {
  transcript: string
  intent: string
  response_text: string
  audio_url: string | null
  citations: { type: string; id: string; label: string; page?: number }[]
  confidence: 'high' | 'medium' | 'low'
}
