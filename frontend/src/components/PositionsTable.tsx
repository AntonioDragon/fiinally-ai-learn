'use client';

import { useMarketData } from '@/hooks/useMarketData';
import { PriceCell } from './PriceCell';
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
    <section className="panel flex min-h-0 flex-col" data-testid="positions-table">
      <div className="panel-header">Positions</div>
      <div className="min-h-0 flex-1 overflow-y-auto">
        <table className="w-full text-sm">
          <thead className="sticky top-0 bg-panel text-[10px] uppercase tracking-wider text-text-dim">
            <tr className="border-b border-border-muted">
              <th className="px-2 py-1 text-left">Ticker</th>
              <th className="px-2 py-1 text-right">Qty</th>
              <th className="px-2 py-1 text-right">Avg Cost</th>
              <th className="px-2 py-1 text-right">Price</th>
              <th className="px-2 py-1 text-right">Unreal. P&amp;L</th>
              <th className="px-2 py-1 text-right">%</th>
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
                  className={`cursor-pointer border-b border-border-muted/50 transition-colors hover:bg-elevated ${
                    isSel ? 'bg-elevated' : ''
                  }`}
                >
                  <td className="px-2 py-1 font-semibold text-text-primary">
                    {pos.ticker}
                  </td>
                  <td className="tnum px-2 py-1 text-right text-text-muted">
                    {fmtQty(pos.quantity)}
                  </td>
                  <td className="tnum px-2 py-1 text-right text-text-muted">
                    {fmtMoney(pos.avg_cost)}
                  </td>
                  <td className="px-2 py-1 text-right">
                    <PriceCell price={live} testId={`position-price-${pos.ticker}`} />
                  </td>
                  <td
                    className={`tnum px-2 py-1 text-right ${pnlClass(pnl)}`}
                    data-testid={`position-pnl-${pos.ticker}`}
                  >
                    {fmtSignedMoney(pnl)}
                  </td>
                  <td className={`tnum px-2 py-1 text-right ${pnlClass(pnlPct)}`}>
                    {fmtPercent(pnlPct)}
                  </td>
                </tr>
              );
            })}
            {positions.length === 0 && (
              <tr>
                <td colSpan={6} className="px-2 py-6 text-center text-text-dim">
                  No positions. Use the trade bar or chat to buy.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
