'use client';

import { useMarketData } from '@/hooks/useMarketData';
import { PriceCell } from './PriceCell';
import { IconGrid } from './ui/Icons';
import {
  fmtMoney,
  fmtPercent,
  fmtQty,
  fmtSignedMoney,
  pnlClass,
} from '@/lib/format';
import type { Portfolio } from '@/types';

interface Props {
  portfolio: Portfolio | null;
  selected: string | null;
  onSelect: (ticker: string) => void;
}

// Tabular view of holdings. P&L is recomputed live from the SSE price so the row
// stays in sync with the stream between portfolio polls; falls back to the
// server-computed figures when there's no live quote yet.
export function PositionsTable({ portfolio, selected, onSelect }: Props) {
  const { prices } = useMarketData();
  const positions = portfolio?.positions ?? [];

  return (
    <section
      className="panel flex min-h-0 flex-col"
      data-testid="positions-table"
    >
      <div className="panel-header">
        <IconGrid className="h-3.5 w-3.5 text-primary/80" />
        <span className="panel-title flex-1">Positions</span>
        {positions.length > 0 && (
          <span className="chip tnum">{positions.length}</span>
        )}
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto">
        <table className="w-full text-sm">
          <thead className="sticky top-0 z-10 bg-panel/95 text-[10px] uppercase tracking-[0.12em] text-text-dim backdrop-blur">
            <tr className="border-b border-border-muted">
              <th className="px-2.5 py-1.5 text-left font-semibold">Ticker</th>
              <th className="px-2 py-1.5 text-right font-semibold">Qty</th>
              <th className="px-2 py-1.5 text-right font-semibold">Avg Cost</th>
              <th className="px-2 py-1.5 text-right font-semibold">Price</th>
              <th className="px-2 py-1.5 text-right font-semibold">
                Unreal. P&amp;L
              </th>
              <th className="px-2 py-1.5 text-right font-semibold">%</th>
            </tr>
          </thead>
          <tbody>
            {positions.map((pos) => {
              const live = prices[pos.ticker]?.price ?? pos.current_price ?? null;
              const marketValue = live != null ? live * pos.quantity : null;
              const pnl =
                marketValue != null
                  ? marketValue - pos.avg_cost * pos.quantity
                  : pos.unrealized_pnl;
              const pnlPct =
                live != null && pos.avg_cost > 0
                  ? ((live - pos.avg_cost) / pos.avg_cost) * 100
                  : pos.unrealized_pnl_percent;
              const isSel = selected === pos.ticker;
              return (
                <tr
                  key={pos.ticker}
                  data-testid="position-row"
                  data-ticker={pos.ticker}
                  onClick={() => onSelect(pos.ticker)}
                  className={`cursor-pointer border-b border-border-muted/40 transition-colors even:bg-white/[0.015] hover:bg-elevated/70 ${
                    isSel
                      ? 'bg-primary/10 shadow-[inset_2px_0_0_0_theme(colors.primary)]'
                      : ''
                  }`}
                >
                  <td className="px-2.5 py-1.5 font-semibold tracking-wide text-text-primary">
                    {pos.ticker}
                  </td>
                  <td className="tnum px-2 py-1.5 text-right text-text-muted">
                    {fmtQty(pos.quantity)}
                  </td>
                  <td className="tnum px-2 py-1.5 text-right text-text-muted">
                    {fmtMoney(pos.avg_cost)}
                  </td>
                  <td className="px-2 py-1.5 text-right">
                    <PriceCell
                      price={live}
                      testId={`position-price-${pos.ticker}`}
                    />
                  </td>
                  <td
                    className={`tnum px-2 py-1.5 text-right font-medium ${pnlClass(pnl)}`}
                    data-testid={`position-pnl-${pos.ticker}`}
                  >
                    {fmtSignedMoney(pnl)}
                  </td>
                  <td
                    className={`tnum px-2 py-1.5 text-right font-medium ${pnlClass(pnlPct)}`}
                  >
                    {fmtPercent(pnlPct)}
                  </td>
                </tr>
              );
            })}
            {positions.length === 0 && (
              <tr>
                <td colSpan={6} className="px-2 py-8 text-center">
                  <div className="flex flex-col items-center gap-2 text-text-dim">
                    <IconGrid className="h-6 w-6 opacity-40" />
                    <span className="text-sm">
                      No positions yet. Use the trade bar or chat to buy.
                    </span>
                  </div>
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
