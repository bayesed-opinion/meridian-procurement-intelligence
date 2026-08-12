import { apiClient, mockDelay, USE_MOCK } from './client'
import { MOCK_CONTRACT } from './mocks'
import type { ContractReportData, ContractStatus, ContractSummary } from './types'

export async function listContracts(): Promise<ContractSummary[]> {
  if (USE_MOCK) {
    return mockDelay([
      {
        contract_id: MOCK_CONTRACT.contract_id,
        filename: MOCK_CONTRACT.filename,
        status: MOCK_CONTRACT.status,
        overall_risk_score: MOCK_CONTRACT.overall_risk_score,
        vendor_name: 'BuildCorp Industries',
        uploaded_at: new Date().toISOString(),
      },
    ])
  }
  const { data } = await apiClient.get('/contracts')
  return data
}

export async function uploadContract(
  file: File,
  projectId: string,
  vendorId: string
) {
  if (USE_MOCK)
    return mockDelay({
      contract_id: MOCK_CONTRACT.contract_id,
      status: 'processing' as const,
    })
  const form = new FormData()
  form.append('file', file)
  form.append('project_id', projectId)
  form.append('vendor_id', vendorId)
  const { data } = await apiClient.post('/contracts/upload', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

export async function getContractStatus(
  contractId: string
): Promise<ContractStatus> {
  if (USE_MOCK) {
    return mockDelay({
      contract_id: contractId,
      filename: MOCK_CONTRACT.filename,
      status: 'scored',
      stage: 'completed',
      progress: { total_clauses: 8, scored_clauses: 8, current_stage: 'Done' },
    })
  }
  const { data } = await apiClient.get(`/contracts/${contractId}/status`)
  return data
}

export async function getContractReport(
  contractId: string
): Promise<ContractReportData> {
  if (USE_MOCK) return mockDelay({ ...MOCK_CONTRACT, contract_id: contractId })
  const { data } = await apiClient.get(`/contracts/${contractId}`)
  return data
}

export async function cancelContract(contractId: string): Promise<void> {
  if (USE_MOCK) return mockDelay(undefined)
  await apiClient.post(`/contracts/${contractId}/cancel`)
}
