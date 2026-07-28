import { Fragment, useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ChevronDown, ChevronRight, AlertTriangle, Radar } from 'lucide-react'
import { PageHeader } from '@/components/layout/PageHeader'
import { Card } from '@/components/ui/Card'
import { Table, Th, Td, Tr } from '@/components/ui/Table'
import { RiskBar } from '@/components/ui/RiskBar'
import { Skeleton } from '@/components/ui/Skeleton'
import { ErrorState } from '@/components/ui/ErrorState'
import { EmptyState } from '@/components/ui/EmptyState'
import { getWatchlist, getInvoicesForPO } from '@/api/ghostpo'
import type { WatchlistItem, Invoice } from '@/api/types'
import { formatCurrency } from '@/lib/utils'

export default function GhostPOWatchlist() {
  const navigate = useNavigate()
  const [watchlist, setWatchlist] = useState<WatchlistItem[] | null>(null)
  const [error, setError] = useState(false)
  const [openId, setOpenId] = useState<string | null>(null)
  const [invoiceDrawer, setInvoiceDrawer] = useState<Invoice[] | null>(null)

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

  async function openInvoiceDrawer(poId: string) {
    const invoices = await getInvoicesForPO(poId)
    setInvoiceDrawer(invoices)
  }

  return (
    <div>
      <PageHeader
        eyebrow="Continuous · Mode 2"
        title="Ghost PO Watchlist"
        description="Open purchase orders ranked by predicted risk of dispute, delay, or overbilling. Expand a row to see driving signals."
      />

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
                      <div className="font-medium text-text-primary">
                        {po.vendor_name}
                      </div>
                      <div className="mono text-xs text-text-muted">
                        {po.po_id}
                      </div>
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
                                      onClick={(e) => {
                                        e.stopPropagation()
                                        navigate(
                                          `/contracts/c-buildcorp-01?highlight=${signal.clause_id}`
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
