import { getContractReport } from '@/api/contracts'

const DEMO_CONTRACT_ID = '20000000-0000-0000-0000-000000000001'

let sectionMapPromise: Promise<Map<string, string>> | null = null

function loadSectionMap(): Promise<Map<string, string>> {
  if (!sectionMapPromise) {
    sectionMapPromise = getContractReport(DEMO_CONTRACT_ID)
      .then((report) => new Map(report.clauses.map((c) => [c.clause_id, c.section_number])))
      .catch(() => new Map())
  }
  return sectionMapPromise
}

// Every clause citation across the app (Vendor Comparison, Ghost PO, Audit
// Trail) carries a raw clause UUID, which reads as "absurd" in a URL bar
// (/contracts/...?highlight=40000000-...-0001). Every citable clause lives
// in the one demo contract, so this resolves that UUID to its human section
// number ("2.1") for display in the URL -- falls back to the UUID unchanged
// if the lookup fails, so navigation never breaks even if this is wrong.
export async function resolveHighlightRoute(route: string): Promise<string> {
  const match = route.match(/^(.*[?&]highlight=)([^&]+)(.*)$/)
  if (!match) return route
  const [, prefix, clauseId, suffix] = match
  const map = await loadSectionMap()
  const section = map.get(clauseId)
  return section ? `${prefix}${encodeURIComponent(section)}${suffix}` : route
}
