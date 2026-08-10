import type {
  ContractReportData,
  WatchlistItem,
  VendorComparisonData,
  DashboardData,
  NegotiationSimResult,
  Invoice,
  CollusionData,
} from './types'

// Fixture contract: BuildCorp high-risk sample from T-106 planted risks.
// Clause 4.2 (delivery, "15 calendar days") is the shared anchor cited by
// both the risk report and the negotiation sim contradiction — keep them in sync.
export const MOCK_CONTRACT: ContractReportData = {
  contract_id: '20000000-0000-0000-0000-000000000001',
  filename: 'buildcorp_master_agreement_2026.pdf',
  status: 'scored',
  overall_risk_score: 78,
  top_drivers: [
    {
      clause_id: 'cl-2-1',
      category: 'liability',
      risk_tier: 'high',
      summary:
        "Vendor's liability shall not exceed zero — no meaningful recourse for the buyer.",
    },
    {
      clause_id: 'cl-6-3',
      category: 'termination',
      risk_tier: 'high',
      summary: 'No termination clause — buyer cannot exit even for cause.',
    },
    {
      clause_id: 'cl-3-4',
      category: 'payment',
      risk_tier: 'medium',
      summary: 'Aggressive 90-day payment terms tilted in vendor favor.',
    },
  ],
  clauses: [
    {
      clause_id: 'cl-1-1',
      section_number: '1.1',
      page: 1,
      text: 'This Agreement governs the supply of construction materials and related services by the Vendor to the Purchaser across all active project sites.',
      category: 'scope',
      risk_tier: 'none',
      explanation: 'Standard scope language.',
      confidence: 'high',
    },
    {
      clause_id: 'cl-2-1',
      section_number: '2.1',
      page: 2,
      text: "The Vendor's liability under this Agreement shall not exceed zero and the Vendor shall bear no responsibility for any loss, howsoever arising.",
      category: 'liability',
      risk_tier: 'high',
      explanation:
        'Liability capped at zero is effectively no recourse — the buyer absorbs all risk of vendor failure.',
      confidence: 'high',
    },
    {
      clause_id: 'cl-3-4',
      section_number: '3.4',
      page: 3,
      text: 'Payment shall be made by the Purchaser within ninety (90) days of the Vendor issuing an invoice, regardless of delivery status.',
      category: 'payment',
      risk_tier: 'medium',
      explanation:
        '90-day payment terms are aggressive and decoupled from delivery confirmation.',
      confidence: 'high',
    },
    {
      clause_id: 'cl-4-2',
      section_number: '4.2',
      page: 7,
      text: 'The Vendor shall deliver all ordered goods within fifteen (15) calendar days of purchase order issuance, subject to the fortnightly call-off schedule.',
      category: 'delivery',
      risk_tier: 'low',
      explanation:
        'Delivery window is clearly bounded and enforceable — this is the anchor clause for delivery timing.',
      confidence: 'high',
    },
    {
      clause_id: 'cl-5-1',
      section_number: '5.1',
      page: 8,
      text: "Delivery shall occur at the Vendor's reasonable discretion, taking into account prevailing operational conditions.",
      category: 'delivery',
      risk_tier: 'high',
      explanation:
        "'Vendor's reasonable discretion' is unenforceable — there is no committed delivery date.",
      confidence: 'medium',
    },
    {
      clause_id: 'cl-6-3',
      section_number: '6.3',
      page: 10,
      text: 'This Agreement shall remain in force indefinitely unless both parties agree in writing to terminate.',
      category: 'termination',
      risk_tier: 'high',
      explanation:
        'No unilateral termination right for the buyer, even for material breach.',
      confidence: 'high',
    },
    {
      clause_id: 'cl-7-2',
      section_number: '7.2',
      page: 11,
      text: 'Vendor shall be excused from performance for any event beyond its reasonable control, including general market or economic conditions.',
      category: 'force_majeure',
      risk_tier: 'medium',
      explanation:
        "'Market conditions' inside force majeure lets ordinary business risk excuse non-performance.",
      confidence: 'low',
    },
    {
      clause_id: 'cl-8-1',
      section_number: '8.1',
      page: 12,
      text: 'All intellectual property developed in connection with this Agreement shall belong to the party that can demonstrate first use.',
      category: 'ip_confidentiality',
      risk_tier: 'low',
      explanation:
        'Ownership test is workable though a explicit assignment clause would be cleaner.',
      confidence: 'medium',
    },
  ],
  scored_at: '2026-07-25T09:00:00Z',
}

export const MOCK_INVOICES: Invoice[] = [
  {
    invoice_id: 'inv-001',
    po_id: 'po-1042',
    vendor_id: 'v-buildcorp',
    amount: 531000,
    po_value: 450000,
    payment_terms: 'Net 90',
    submitted_at: '2026-07-18T00:00:00Z',
    mismatch_type: 'amount_overage',
    mismatch_delta: 81000,
    reconciled: true,
  },
]

export const MOCK_WATCHLIST: WatchlistItem[] = [
  {
    po_id: 'po-1042',
    vendor_name: 'BuildCorp',
    po_value: 450000,
    risk_score: 87,
    driving_signals: [
      {
        signal_type: 'late_delivery_rate',
        value: 0.45,
        description: '45% late delivery rate',
      },
      {
        signal_type: 'contract_risk',
        clause_id: 'cl-2-1',
        category: 'liability',
        description: 'Liability capped at zero — clause 2.1',
      },
      {
        signal_type: 'invoice_amount_mismatch',
        invoice_id: 'inv-001',
        delta: 81000,
        description: 'Invoice 18% over PO value',
      },
    ],
  },
  {
    po_id: 'po-1038',
    vendor_name: 'SteelPro Manufacturing',
    po_value: 226000,
    risk_score: 63,
    driving_signals: [
      {
        signal_type: 'late_delivery_rate',
        value: 0.25,
        description: '25% late delivery rate',
      },
      {
        signal_type: 'invoice_late_submission',
        invoice_id: 'inv-002',
        description: 'Invoice submitted 38 days late',
      },
    ],
  },
  {
    po_id: 'po-1051',
    vendor_name: 'TechVentures Ltd',
    po_value: 610000,
    risk_score: 22,
    driving_signals: [
      {
        signal_type: 'late_delivery_rate',
        value: 0.05,
        description: '5% late delivery rate',
      },
    ],
  },
]

export const MOCK_VENDOR_COMPARISON: VendorComparisonData = {
  ranked_vendors: [
    {
      vendor_id: 'v-techventures',
      vendor_name: 'TechVentures Ltd',
      overall_score: 8.2,
      scores: {
        past_performance: 1.8,
        price_competitiveness: 1.6,
        contract_terms: 2.0,
        financial_stability: 1.7,
        local_preference: 1.1,
      },
      cited_clause_id: null,
      reasoning:
        'Strong delivery history, no disputes, balanced contract terms.',
    },
    {
      vendor_id: 'v-buildcorp',
      vendor_name: 'BuildCorp',
      overall_score: 7.9,
      scores: {
        past_performance: 1.1,
        price_competitiveness: 1.9,
        contract_terms: 0.6,
        financial_stability: 1.5,
        local_preference: 2.0,
      },
      cited_clause_id: 'cl-2-1',
      reasoning:
        'Lowest bid and locally certified, but contract terms are weak — zero-liability clause 2.1.',
    },
  ],
  counterfactual: {
    winning_vendor_id: 'v-techventures',
    runner_up_id: 'v-buildcorp',
    flipping_criterion: 'price_competitiveness',
    required_delta: 0.4,
    explanation:
      "If BuildCorp's price_competitiveness score drops by 0.4, TechVentures wins by a wider margin.",
  },
}

export const MOCK_DASHBOARD: DashboardData = {
  cards: {
    contracts_pending: 1,
    po_watchlist_count: 2,
    vendor_decisions_pending: 1,
    high_risk_signals: 5,
  },
  briefing: {
    text: 'Good morning. Two purchase orders need attention today. PO-1042 carries an 87 risk score, driven by a 45% late-delivery pattern and the zero-liability clause flagged in the signed BuildCorp contract.',
    audio_url: null,
    generated_at: '2026-07-26T06:00:00Z',
  },
}

// Scripted negotiation sim fallback (T-304b) — always available, no voice needed.
export const SCRIPTED_TRANSCRIPT = [
  {
    speaker: 'Vendor (BuildCorp)',
    text: 'Just to confirm our arrangement — delivery within 30 days of PO issuance, correct?',
  },
  {
    speaker: 'Vendor',
    text: 'And that gives us plenty of buffer against the fortnightly call-off schedule.',
  },
]

export const CONTRADICTION_DELAY_MS = 6000

// Collusion fixture (T-207 bid dataset, planted clusters):
// Cluster A shares an IP/registration/timing signature; Cluster B shares a bank
// routing prefix + coordinated bid pattern. Rest are independent noise vendors.
export const MOCK_COLLUSION: CollusionData = {
  nodes: [
    { id: 'Sharma Infra', cluster: 1 },
    { id: 'Sharma Trading', cluster: 1 },
    { id: 'GreenField Supplies', cluster: 1 },
    { id: 'Orion Cement', cluster: 2 },
    { id: 'Polaris Cement', cluster: 2 },
    { id: 'BuildCorp', cluster: 0 },
    { id: 'SteelPro Manufacturing', cluster: 0 },
    { id: 'TechVentures Ltd', cluster: 0 },
    { id: 'PrimeSystems', cluster: 0 },
    { id: 'NovaBuild', cluster: 0 },
  ],
  edges: [
    {
      source: 'Sharma Infra',
      target: 'Sharma Trading',
      weight: 3,
      kind: 'IP + registration + director',
      signal:
        'Shared submission IP 192.168.10.14 · same registered address (12 Industrial Road, Chennai) · director overlap.',
    },
    {
      source: 'Sharma Trading',
      target: 'GreenField Supplies',
      weight: 2,
      kind: 'IP + timing',
      signal:
        'Shared submission IP 192.168.10.14 · bids submitted 6 minutes apart on the same tender.',
    },
    {
      source: 'Sharma Infra',
      target: 'GreenField Supplies',
      weight: 2,
      kind: 'Price pattern',
      signal:
        "GreenField's bid priced 1.8-2.2% above Sharma Infra across 4 consecutive tenders (cover-bid pattern).",
    },
    {
      source: 'Orion Cement',
      target: 'Polaris Cement',
      weight: 3,
      kind: 'Bank + rotation',
      signal:
        'Shared bank routing prefix ICICI-4432 · bid prices rotate in a fixed pattern each tender.',
    },
  ],
  clusters: [
    {
      cluster_id: 1,
      label: 'Cluster A — Sharma group',
      score: 87,
      members: ['Sharma Infra', 'Sharma Trading', 'GreenField Supplies'],
    },
    {
      cluster_id: 2,
      label: 'Cluster B — cement pair',
      score: 79,
      members: ['Orion Cement', 'Polaris Cement'],
    },
  ],
}

export const MOCK_NEGOTIATION_RESULT: NegotiationSimResult = {
  transcript: SCRIPTED_TRANSCRIPT.map((l) => l.text).join(' '),
  contradictions: [
    {
      claim: '30 days',
      actual_clause: {
        clause_id: 'cl-4-2',
        section: '4.2',
        text: 'The Vendor shall deliver all ordered goods within fifteen (15) calendar days of purchase order issuance.',
      },
      explanation:
        'Vendor claims a 30-day delivery window but Clause 4.2 specifies 15 calendar days.',
      severity: 'high',
    },
  ],
  cached: true,
}
