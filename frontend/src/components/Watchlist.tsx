'use client';

import { useState } from 'react';
import { useMarketData } from '@/hooks/useMarketData';
import { PriceCell } from './PriceCell';
import { Sparkline } from './Sparkline';
import { IconWatchlist } from './ui/Icons';
import { fmtPercent } from '@/lib/format';
import type { WatchlistEntry } from '@/types';

interface Props {
  entries: WatchlistEntry[];
  selected: string | null;
  onSelect: (ticker: string) => void;
  onAdd: (ticker: string) => Promise<void>;
  onRemove: (ticker: string) => Promise<void>;
}

export function Watchlist({
  entries,
  selected,
  onSelect,
  onAdd,
  onRemove,
}: Props) {
  const { prices, sparklines } = useMarketData();
  const [newTicker, setNewTicker] = useState('');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  async function handleAdd(e: React.FormEvent) {
    e.preventDefault();
    const t = newTicker.trim().toUpperCase();
    if (!t) return;
    setBusy(true);
    setErr(null);
    try {
      await onAdd(t);
      setNewTicker('');
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel flex min-h-0 flex-col" data-testid="watchlist">
      <div className="panel-header">
        <IconWatchlist className="h-3.5 w-3.5 text-primary/80" />
        <span className="panel-title flex-1">Watchlist</span>
        <span className="chip tnum">{entries.length}</span>
      </div>

      <form
        onSubmit={handleAdd}
        className="flex items-center gap-1.5 border-b border-border-muted px-2 py-2"
      >
        <input
          className="input flex-1 uppercase tracking-wide"
          placeholder="Add ticker"
          value={newTicker}
          maxLength={8}
          data-testid="watchlist-add-input"
          onChange={(e) => setNewTicker(e.target.value)}
        />
        <button
          type="submit"
          className="btn btn-submit"
          disabled={busy || !newTicker.trim()}
          data-testid="watchlist-add-button"
        >
          Add
        </button>
      </form>
      {err && (
        <div
          className="border-b border-down/20 bg-down/10 px-3 py-1.5 text-xs text-down-soft"
          data-testid="watchlist-error"
        >
          {err}
        </div>
      )}

      <div className="min-h-0 flex-1 overflow-y-auto">
        <table className="w-full text-sm">
          <thead className="sticky top-0 z-10 bg-panel/95 text-[10px] uppercase tracking-[0.12em] text-text-dim backdrop-blur">
            <tr className="border-b border-border-muted">
              <th className="px-2.5 py-1.5 text-left font-semibold">Ticker</th>
              <th className="px-2 py-1.5 text-right font-semibold">Price</th>
              <th className="px-2 py-1.5 text-right font-semibold">Chg%</th>
              <th className="px-2 py-1.5 text-center font-semibold">Trend</th>
              <th className="px-1 py-1.5" />
            </tr>
          </thead>
          <tbody>
            {entries.map((entry) => {
              const tick = prices[entry.ticker];
              const price = tick?.price ?? entry.price;
              const changePct =
                tick?.change_percent ?? entry.change_percent ?? null;
              const isSel = selected === entry.ticker;
              return (
                <tr
                  key={entry.ticker}
                  data-testid="watchlist-row"
                  data-ticker={entry.ticker}
                  data-selected={isSel}
                  onClick={() => onSelect(entry.ticker)}
                  className={`group cursor-pointer border-b border-border-muted/40 transition-colors hover:bg-elevated/70 ${
                    isSel
                      ? 'bg-primary/10 shadow-[inset_2px_0_0_0_theme(colors.primary)]'
                      : ''
                  }`}
                >
                  <td className="px-2.5 py-1.5 font-semibold tracking-wide text-text-primary">
                    {entry.ticker}
                  </td>
                  <td className="px-2 py-1.5 text-right">
                    <PriceCell price={price} testId={`price-${entry.ticker}`} />
                  </td>
                  <td
                    className={`tnum px-2 py-1.5 text-right font-medium ${
                      changePct == null
                        ? 'text-text-muted'
                        : changePct >= 0
                          ? 'text-up-soft'
                          : 'text-down-soft'
                    }`}
                    data-testid={`change-${entry.ticker}`}
                  >
                    {fmtPercent(changePct)}
                  </td>
                  <td className="px-2 py-1.5">
                    <div className="flex justify-center">
                      <Sparkline data={sparklines[entry.ticker] ?? []} />
                    </div>
                  </td>
                  <td className="px-1 py-1.5 text-right">
                    <button
                      title={`Remove ${entry.ticker}`}
                      data-testid={`watchlist-remove-${entry.ticker}`}
                      className="rounded px-1.5 text-base leading-none text-text-dim opacity-40 transition hover:bg-down/15 hover:text-down-soft group-hover:opacity-100"
                      onClick={(e) => {
                        e.stopPropagation();
                        onRemove(entry.ticker);
                      }}
                    >
                      ×
                    </button>
                  </td>
                </tr>
              );
            })}
            {entries.length === 0 && (
              <tr>
                <td
                  colSpan={5}
                  className="px-2 py-8 text-center text-sm text-text-dim"
                >
                  No tickers. Add one above.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
