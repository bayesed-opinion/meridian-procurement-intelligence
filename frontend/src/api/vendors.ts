import { apiClient, mockDelay, USE_MOCK } from './client'
import { MOCK_VENDOR_COMPARISON } from './mocks'
import type { VendorComparisonData } from './types'

export async function listVendors(): Promise<{ id: string; name: string }[]> {
  if (USE_MOCK) {
    return mockDelay(
      MOCK_VENDOR_COMPARISON.ranked_vendors.map((v) => ({
        id: v.vendor_id,
        name: v.vendor_name,
      }))
    )
  }
  const { data } = await apiClient.get('/vendors')
  return data
}

export async function compareVendors(
  tenderId: string,
  vendorIds: string[]
): Promise<VendorComparisonData> {
  if (USE_MOCK) return mockDelay(MOCK_VENDOR_COMPARISON, 700)
  const { data } = await apiClient.post('/vendors/compare', {
    tender_id: tenderId,
    vendor_ids: vendorIds,
  })
  return { ranked_vendors: data.ranked_vendors, counterfactual: data.counterfactual }
}

export async function getCounterfactual(tenderId: string) {
  if (USE_MOCK) return mockDelay(MOCK_VENDOR_COMPARISON.counterfactual)
  const { data } = await apiClient.get('/vendors/counterfactual', {
    params: { tender_id: tenderId },
  })
  return data
}
