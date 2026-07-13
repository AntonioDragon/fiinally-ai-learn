'use client';

import { useState } from 'react';
import { useMarketData } from '@/hooks/useMarketData';
import { PriceCell } from './PriceCell';
import { Sparkline } from './Sparkline';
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
      <div className="panel-header flex items-center justify-between">
        <span>Watchlist</span>
        <span className="text-text-dim">{entries.length}</span>
      </div>

      <form
        onSubmit={handleAdd}
        className="flex items-center gap-1.5 border-b border-border-muted px-2 py-1.5"
      >
        <input
          className="input flex-1 uppercase"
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
        <div className="px-2 py-1 text-xs text-down" data-testid="watchlist-error">
          {err}
        </div>
      )}

      <div className="min-h-0 flex-1 overflow-y-auto">
        <table className="w-full text-sm">
          <thead className="sticky top-0 bg-panel text-[10px] uppercase tracking-wider text-text-dim">
            <tr className="border-b border-border-muted">
              <th className="px-2 py-1 text-left">Ticker</th>
              <th className="px-2 py-1 text-right">Price</th>
              <th className="px-2 py-1 text-right">Chg%</th>
              <th className="px-2 py-1 text-center">Trend</th>
              <th className="px-1 py-1" />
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
                  className={`cursor-pointer border-b border-border-muted/50 transition-colors hover:bg-elevated ${
                    isSel ? 'bg-elevated ring-1 ring-inset ring-primary/50' : ''
                  }`}
                >
                  <td className="px-2 py-1 font-semibold text-text-primary">
                    {entry.ticker}
                  </td>
                  <td className="px-2 py-1 text-right">
                    <PriceCell
                      price={price}
                      testId={`price-${entry.ticker}`}
                    />
                  </td>
                  <td
                    className={`tnum px-2 py-1 text-right ${
                      changePct == null
                        ? 'text-text-muted'
                        : changePct >= 0
                          ? 'text-up'
                          : 'text-down'
                    }`}
                    data-testid={`change-${entry.ticker}`}
                  >
                    {fmtPercent(changePct)}
                  </td>
                  <td className="px-2 py-1">
                    <div className="flex justify-center">
                      <Sparkline data={sparklines[entry.ticker] ?? []} />
                    </div>
                  </td>
                  <td className="px-1 py-1 text-right">
                    <button
                      title={`Remove ${entry.ticker}`}
                      data-testid={`watchlist-remove-${entry.ticker}`}
                      className="px-1 text-text-dim hover:text-down"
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
                  className="px-2 py-6 text-center text-text-dim"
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
