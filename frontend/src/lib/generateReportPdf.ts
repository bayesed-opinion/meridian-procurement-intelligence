import { jsPDF } from 'jspdf'
import type { ContractReportData } from '@/api/types'
import { CATEGORY_LABELS } from './constants'

const PAGE_WIDTH = 210 // A4 mm
const MARGIN = 18
const CONTENT_WIDTH = PAGE_WIDTH - MARGIN * 2

function tierColor(tier: string): [number, number, number] {
  if (tier === 'high') return [220, 38, 38]
  if (tier === 'medium') return [217, 119, 6]
  if (tier === 'low') return [22, 163, 74]
  return [100, 116, 139]
}

// Real PDF content generated client-side from the report's own structured
// data -- not window.print()'s screenshot-of-the-DOM (which brought along
// the sidebar/scrollbars/dark background and needed print-specific CSS
// hacks to even look presentable, and still ended with a save-dialog most
// people don't expect from a "Download" button). This is an actual
// multi-page document: a title page with the score and top drivers, then
// every flagged clause in order.
export function generateReportPdf(report: ContractReportData): void {
  const doc = new jsPDF({ unit: 'mm', format: 'a4' })
  let y = MARGIN

  function ensureSpace(needed: number) {
    if (y + needed > 297 - MARGIN) {
      doc.addPage()
      y = MARGIN
    }
  }

  doc.setFont('helvetica', 'bold')
  doc.setFontSize(18)
  doc.text('Meridian — Contract Risk Report', MARGIN, y)
  y += 8
  doc.setFont('helvetica', 'normal')
  doc.setFontSize(10)
  doc.setTextColor(100)
  doc.text(report.filename, MARGIN, y)
  y += 5
  doc.text(`Scored ${new Date(report.scored_at).toLocaleString()}`, MARGIN, y)
  y += 10

  doc.setDrawColor(220)
  doc.line(MARGIN, y, PAGE_WIDTH - MARGIN, y)
  y += 10

  doc.setTextColor(0)
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(28)
  const [r, g, b] = tierColor(
    report.overall_risk_score >= 60 ? 'high' : report.overall_risk_score >= 30 ? 'medium' : 'low'
  )
  doc.setTextColor(r, g, b)
  doc.text(`${report.overall_risk_score.toFixed(1)} / 100`, MARGIN, y)
  doc.setTextColor(100)
  doc.setFont('helvetica', 'normal')
  doc.setFontSize(10)
  doc.text('Overall risk score', MARGIN, y + 6)
  y += 16

  doc.setTextColor(0)
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(13)
  doc.text('Top Risk Drivers', MARGIN, y)
  y += 7

  report.top_drivers.forEach((driver, i) => {
    ensureSpace(20)
    doc.setFont('helvetica', 'bold')
    doc.setFontSize(11)
    const [dr, dg, db] = tierColor(driver.risk_tier)
    doc.setTextColor(dr, dg, db)
    const label = `${i + 1}. ${CATEGORY_LABELS[driver.category] ?? driver.category}${
      driver.section_number ? ` (Clause ${driver.section_number})` : ''
    }`
    doc.text(label, MARGIN, y)
    y += 5.5
    doc.setFont('helvetica', 'normal')
    doc.setFontSize(9.5)
    doc.setTextColor(60)
    const lines = doc.splitTextToSize(driver.summary, CONTENT_WIDTH)
    doc.text(lines, MARGIN, y)
    y += lines.length * 4.2 + 4
  })

  y += 4
  ensureSpace(15)
  doc.setDrawColor(220)
  doc.line(MARGIN, y, PAGE_WIDTH - MARGIN, y)
  y += 10

  doc.setTextColor(0)
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(13)
  doc.text(`Flagged Clauses (${report.clauses.length})`, MARGIN, y)
  y += 8

  report.clauses.forEach((clause) => {
    ensureSpace(24)
    doc.setFont('helvetica', 'bold')
    doc.setFontSize(10.5)
    const [cr, cg, cb] = tierColor(clause.risk_tier)
    doc.setTextColor(cr, cg, cb)
    doc.text(
      `${clause.section_number} — ${CATEGORY_LABELS[clause.category] ?? clause.category} [${clause.risk_tier.toUpperCase()}]`,
      MARGIN,
      y
    )
    y += 5.5
    doc.setFont('helvetica', 'normal')
    doc.setFontSize(9)
    doc.setTextColor(60)
    const explanationLines = doc.splitTextToSize(clause.explanation, CONTENT_WIDTH)
    doc.text(explanationLines, MARGIN, y)
    y += explanationLines.length * 4 + 2
    doc.setTextColor(140)
    doc.setFontSize(8)
    const textLines = doc.splitTextToSize(`"${clause.text}"`, CONTENT_WIDTH)
    doc.text(textLines, MARGIN, y)
    y += textLines.length * 3.6 + 6
  })

  const safeName = report.filename.replace(/\.pdf$/i, '').replace(/[^a-z0-9_-]+/gi, '_')
  doc.save(`${safeName}_risk_report.pdf`)
}
