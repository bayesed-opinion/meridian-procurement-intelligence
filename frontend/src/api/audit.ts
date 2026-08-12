import { apiClient, mockDelay, USE_MOCK } from './client'
import type { AuditEvent } from './types'

const MOCK_AUDIT: AuditEvent[] = [
  {
    id: 'a-1',
    entity_type: 'contract',
    action: 'clause_classified',
    actor: 'ai',
    reasoning: 'Classified as HIGH risk due to zero-cap liability language.',
    citations: [{ type: 'clause', id: 'cl-2-1', section: '2.1' }],
    timestamp: '2026-07-25T09:00:12Z',
  },
  {
    id: 'a-2',
    entity_type: 'contract',
    action: 'contract_scored',
    actor: 'ai',
    reasoning:
      'Contract overall risk score computed: 78/100 (drivers 2.1, 6.3, 3.4).',
    citations: [{ type: 'contract', id: '20000000-0000-0000-0000-000000000001' }],
    timestamp: '2026-07-25T09:00:40Z',
  },
  {
    id: 'a-3',
    entity_type: 'purchase_order',
    action: 'ghostpo_computed',
    actor: 'ai',
    reasoning:
      'PO-1042 risk 87 — driven by late delivery rate and invoice overage.',
    citations: [{ type: 'purchase_order', id: 'po-1042' }],
    timestamp: '2026-07-25T09:05:44Z',
  },
  {
    id: 'a-4',
    entity_type: 'vendor',
    action: 'vendor_scored',
    actor: 'ai',
    reasoning:
      'Vendor comparison run for tender T-2091 — BuildCorp trails TechVentures on contract_terms.',
    citations: [{ criterion: 'contract_terms', score: 1.2, confidence: 'high', cited_clause_id: 'cl-2-1' }],
    timestamp: '2026-07-25T10:12:03Z',
  },
  {
    id: 'a-5',
    entity_type: 'tender',
    action: 'collusion_flagged',
    actor: 'ai',
    reasoning:
      'Shared submission IP 192.168.10.14 across 3 bidders on the same tender.',
    citations: [{ type: 'cluster', id: 'cluster-a' }],
    timestamp: '2026-07-24T16:48:33Z',
  },
]

export async function getAuditEvents(
  entityType?: string,
  entityId?: string
): Promise<AuditEvent[]> {
  if (USE_MOCK) return mockDelay(MOCK_AUDIT)
  const { data } = await apiClient.get(
    `/audit/${entityType ?? 'all'}/${entityId ?? ''}`
  )
  return data.events
}
