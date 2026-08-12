import { apiClient, mockDelay, USE_MOCK } from './client'
import { MOCK_INVOICES, MOCK_WATCHLIST } from './mocks'
import type { Invoice, WatchlistItem } from './types'

export async function getWatchlist(): Promise<WatchlistItem[]> {
  if (USE_MOCK) return mockDelay(MOCK_WATCHLIST)
  const { data } = await apiClient.get('/ghostpo/watchlist')
  return data.watchlist
}

export async function analyzeGhostPO(
  projectId?: string
): Promise<WatchlistItem[]> {
  if (USE_MOCK) return mockDelay(MOCK_WATCHLIST, 800)
  const { data } = await apiClient.post('/ghostpo/analyze', {
    project_id: projectId ?? null,
  })
  return data.watchlist
}

export async function getInvoicesForPO(poId: string): Promise<Invoice[]> {
  if (USE_MOCK) return mockDelay(MOCK_INVOICES.filter((i) => i.po_id === poId))
  const { data } = await apiClient.get(`/invoices`, { params: { po_id: poId } })
  return data
}
