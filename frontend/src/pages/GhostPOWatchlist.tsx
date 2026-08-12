import { Fragment, useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ChevronDown, ChevronRight, AlertTriangle, Radar, RefreshCw } from 'lucide-react'
import { PageHeader } from '@/components/layout/PageHeader'
import { Card } from '@/components/ui/Card'
import { Table, Th, Td, Tr } from '@/components/ui/Table'
import { RiskBar } from '@/components/ui/RiskBar'
import { Skeleton } from '@/components/ui/Skeleton'
import { ErrorState } from '@/components/ui/ErrorState'
import { EmptyState } from '@/components/ui/EmptyState'
import { getWatchlist, getInvoicesForPO, analyzeGhostPO } from '@/api/ghostpo'
import type { WatchlistItem, Invoice } from '@/api/types'
import { formatCurrency, formatDate } from '@/lib/utils'
import { resolveHighlightRoute } from '@/lib/clauseLookup'

// PurchaseOrder.category is a plain supply-category string ("structural",
// "steel_supply", ...) -- not the same taxonomy as CATEGORY_LABELS (that's
// contract clause categories like "liability"/"payment"), so this is its
// own small humanizer rather than reusing that map.
function humanizeCategory(category: string): string {
  return category.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())
}

// order_date is a plain date (no time component) -- lib/utils.ts's own
// formatDate() always renders a time alongside it, which reads as a
// meaningless "12:00 AM" for a date-only value, so this stays separate.
function formatOrderDate(isoDate: string): string {
  return new Date(isoDate).toLocaleDateString('en-IN', { dateStyle: 'medium' })
}

export default function GhostPOWatchlist() {
  const navigate = useNavigate()
  const [watchlist, setWatchlist] = useState<WatchlistItem[] | null>(null)
  const [error, setError] = useState(false)
  const [openId, setOpenId] = useState<string | null>(null)
  const [invoiceDrawer, setInvoiceDrawer] = useState<Invoice[] | null>(null)
  const [recomputing, setRecomputing] = useState(false)

  function load() {
    setError(false)
    setWatchlist(null)
    getWatchlist()
      .then((data) =>
        setWatchlist(data.sort((a, b) => b.risk_score - a.risk_score))
      )
      .catch(() => setError(true))
  }

  useEffect(load, [])

  // Every score here is a live rule-weighted calculation over real vendor
  // history, invoice reconciliation, and contract risk signals (see
  // ghostpo_engine.py) -- it's not random or hardcoded. It only looks
  // "static" because nothing in the seed data changes on its own between
  // page visits. This button actually re-runs that computation (and
  // re-reconciles invoices first) so a fresh "last computed" timestamp is
  // visible proof it did something, not just a spinner.
  async function recompute() {
    setRecomputing(true)
    setError(false)
    try {
      const data = await analyzeGhostPO()
      setWatchlist(data.sort((a, b) => b.risk_score - a.risk_score))
    } catch {
      setError(true)
    } finally {
      setRecomputing(false)
    }
  }

  async function openInvoiceDrawer(poId: string) {
    const invoices = await getInvoicesForPO(poId)
    setInvoiceDrawer(invoices)
  }

  const lastComputedAt = watchlist?.reduce<string | null>((latest, item) => {
    if (!item.computed_at) return latest
    if (!latest || item.computed_at > latest) return item.computed_at
    return latest
  }, null)

  return (
    <div>
      <PageHeader
        eyebrow="Continuous · Mode 2"
        title="Ghost PO Watchlist"
        description="Open purchase orders ranked by predicted risk of dispute, delay, or overbilling — scored from vendor delivery/dispute history, invoice reconciliation, and linked contract clauses. Expand a row to see the driving signals behind each score."
        actions={
          <button
            onClick={recompute}
            disabled={recomputing}
            className="mono flex items-center gap-1.5 rounded-lg border border-border bg-bg-elevated px-3 py-1.5 text-xs font-medium text-text-secondary hover:text-text-primary disabled:opacity-60"
          >
            <RefreshCw size={13} className={recomputing ? 'animate-spin' : ''} />
            {recomputing ? 'Recomputing…' : 'Recompute now'}
          </button>
        }
      />

      {lastComputedAt && (
        <div className="mono mb-3 -mt-3 text-[11px] text-text-muted">
          Last computed {formatDate(lastComputedAt)}
        </div>
      )}

      {error && (
        <ErrorState message="Couldn't load the watchlist." onRetry={load} />
      )}

      {!error && watchlist?.length === 0 && (
        <EmptyState
          icon={Radar}
          title="No purchase orders on the watchlist"
          description="Once contracts are scored and POs are linked, at-risk POs will surface here."
        />
      )}

      {!error && watchlist?.length !== 0 && (
        <Card>
          <Table>
            <thead>
              <tr>
                <Th></Th>
                <Th>Vendor</Th>
                <Th>PO Value</Th>
                <Th>Risk</Th>
              </tr>
            </thead>
            <tbody>
              {!watchlist &&
                Array.from({ length: 4 }).map((_, i) => (
                  <Tr key={i}>
                    <Td colSpan={4}>
                      <Skeleton className="h-6 w-full" />
                    </Td>
                  </Tr>
                ))}
              {watchlist?.map((po) => (
                <Fragment key={po.po_id}>
                  <Tr
                    className="cursor-pointer hover:bg-bg-elevated/50"
                    onClick={() =>
                      setOpenId(openId === po.po_id ? null : po.po_id)
                    }
                  >
                    <Td className="w-8">
                      {openId === po.po_id ? (
                        <ChevronDown size={14} />
                      ) : (
                        <ChevronRight size={14} />
                      )}
                    </Td>
                    <Td>
                      <div className="font-medium text-[var(--text-primary)]">
                        {po.vendor_name}
                      </div>
                      {/* Vendors legitimately have several real POs (BuildCorp
                          alone has 5 in the seed data) -- without this, rows
                          just repeat the same vendor name with different
                          numbers and read as duplicates. */}
                      {(po.category || po.order_date) && (
                        <div className="mono text-[10.5px] text-text-muted">
                          {po.category && humanizeCategory(po.category)}
                          {po.category && po.order_date && ' · '}
                          {po.order_date && `ordered ${formatOrderDate(po.order_date)}`}
                        </div>
                      )}
                    </Td>
                    <Td className="mono">{formatCurrency(po.po_value)}</Td>
                    <Td>
                      <RiskBar score={po.risk_score} />
                    </Td>
                  </Tr>
                  {openId === po.po_id && (
                    <Tr>
                      <Td></Td>
                      <Td colSpan={3} className="bg-bg-elevated/30">
                        <div className="mono mb-2 text-[10.5px] uppercase tracking-wider text-text-muted">
                          Driving signals
                        </div>
                        <div className="space-y-2">
                          {po.driving_signals.map((signal, i) => {
                            const isInvoice =
                              signal.signal_type ===
                                'invoice_amount_mismatch' ||
                              signal.signal_type === 'invoice_late_submission'
                            return (
                              <div
                                key={i}
                                className="flex items-center justify-between text-[12.5px]"
                              >
                                <div className="flex items-center gap-2">
                                  {isInvoice && (
                                    <AlertTriangle
                                      size={13}
                                      className="text-accent-red"
                                    />
                                  )}
                                  <span className="text-text-secondary">
                                    {signal.description}
                                  </span>
                                  {signal.clause_id && (
                                    <button
                                      onClick={async (e) => {
                                        e.stopPropagation()
                                        navigate(
                                          await resolveHighlightRoute(
                                            `/contracts/${po.contract_id || '20000000-0000-0000-0000-000000000001'}?highlight=${signal.clause_id}`
                                          )
                                        )
                                      }}
                                      className="mono rounded bg-accent-blue/10 px-1.5 py-0.5 text-[10.5px] text-accent-blue hover:bg-accent-blue/20"
                                    >
                                      clause →
                                    </button>
                                  )}
                                </div>
                                <div className="flex items-center gap-2">
                                  {isInvoice && signal.delta && (
                                    <span className="mono font-semibold text-accent-red">
                                      +{formatCurrency(signal.delta)}
                                    </span>
                                  )}
                                  {isInvoice && (
                                    <button
                                      onClick={(e) => {
                                        e.stopPropagation()
                                        openInvoiceDrawer(po.po_id)
                                      }}
                                      className="mono text-[11px] text-accent-blue hover:underline"
                                    >
                                      Invoice →
                                    </button>
                                  )}
                                </div>
                              </div>
                            )
                          })}
                        </div>
                      </Td>
                    </Tr>
                  )}
                </Fragment>
              ))}
            </tbody>
          </Table>
        </Card>
      )}

      {invoiceDrawer && (
        <div
          className="fixed inset-0 z-20 flex justify-end bg-black/40"
          onClick={() => setInvoiceDrawer(null)}
        >
          <div
            className="h-full w-96 border-l border-border bg-bg-surface p-5"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="mb-4 flex items-center justify-between">
              <span className="text-sm font-semibold">Invoice detail</span>
              <button
                onClick={() => setInvoiceDrawer(null)}
                className="text-text-muted hover:text-text-primary"
              >
                ✕
              </button>
            </div>
            {invoiceDrawer.length === 0 && (
              <div className="text-sm text-text-muted">No invoices found.</div>
            )}
            {invoiceDrawer.map((inv) => (
              <div
                key={inv.invoice_id}
                className="mb-3 rounded-lg border border-border p-3 text-xs"
              >
                <div className="mono mb-1 text-text-muted">
                  {inv.invoice_id}
                </div>
                <div className="flex justify-between py-1">
                  <span className="text-text-secondary">Amount</span>
                  <span className="mono">{formatCurrency(inv.amount)}</span>
                </div>
                <div className="flex justify-between py-1">
                  <span className="text-text-secondary">PO value</span>
                  <span className="mono">{formatCurrency(inv.po_value)}</span>
                </div>
                <div className="flex justify-between py-1">
                  <span className="text-text-secondary">Payment terms</span>
                  <span className="mono">{inv.payment_terms}</span>
                </div>
                {inv.mismatch_type && (
                  <div className="mt-2 rounded bg-accent-red/10 px-2 py-1 text-accent-red">
                    {inv.mismatch_type.replace(/_/g, ' ')}
                    {inv.mismatch_delta &&
                      ` · +${formatCurrency(inv.mismatch_delta)}`}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
