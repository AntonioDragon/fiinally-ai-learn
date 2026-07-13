'use client';

import { useState } from 'react';
import { api, ApiError } from '@/lib/api';
import { useMarketData } from '@/hooks/useMarketData';
import { fmtMoney } from '@/lib/format';
import { IconTrade } from './ui/Icons';
import type { Side } from '@/types';

interface Props {
  // Prefill ticker (e.g. the currently selected watchlist row).
  ticker: string | null;
  // Called after a successful fill so parent can refresh portfolio/history.
  onFilled: () => void;
}

// Market-order entry: ticker + quantity, Buy / Sell. Instant fill, no confirm.
export function TradeBar({ ticker, onFilled }: Props) {
  const { prices } = useMarketData();
  const [tickerInput, setTickerInput] = useState('');
  const [qty, setQty] = useState('');
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ kind: 'ok' | 'err'; text: string } | null>(
    null,
  );

  // Use explicit input if typed, otherwise the selected ticker.
  const effectiveTicker = (tickerInput.trim() || ticker || '').toUpperCase();
  const livePrice = effectiveTicker ? prices[effectiveTicker]?.price : undefined;
  const quantity = Number(qty);
  const estimate =
    livePrice != null && quantity > 0 ? livePrice * quantity : null;

  async function submit(side: Side) {
    setMsg(null);
    if (!effectiveTicker) {
      setMsg({ kind: 'err', text: 'Enter a ticker.' });
      return;
    }
    if (!(quantity > 0)) {
      setMsg({ kind: 'err', text: 'Quantity must be greater than 0.' });
      return;
    }
    setBusy(true);
    try {
      const res = await api.trade({
        ticker: effectiveTicker,
        quantity,
        side,
      });
      setMsg({
        kind: 'ok',
        text: `${side.toUpperCase()} ${quantity} ${effectiveTicker} @ ${fmtMoney(
          res.trade.price,
        )}`,
      });
      setQty('');
      onFilled();
    } catch (e) {
      const text =
        e instanceof ApiError ? e.message : (e as Error).message ?? 'Trade failed';
      setMsg({ kind: 'err', text });
    } finally {
      setBusy(false);
    }
  }

  return (
    <section
      className="panel flex flex-wrap items-center gap-2.5 px-3 py-2.5"
      data-testid="trade-bar"
    >
      <span className="flex items-center gap-1.5 text-2xs font-semibold uppercase tracking-[0.14em] text-text-muted">
        <IconTrade className="h-3.5 w-3.5 text-accent/80" />
        Trade
      </span>

      <input
        className="input w-28 uppercase tracking-wide"
        placeholder={ticker ?? 'Ticker'}
        value={tickerInput}
        maxLength={8}
        data-testid="trade-ticker-input"
        onChange={(e) => setTickerInput(e.target.value)}
      />
      <input
        className="input w-24"
        placeholder="Qty"
        type="number"
        min="0"
        step="any"
        value={qty}
        data-testid="trade-qty-input"
        onChange={(e) => setQty(e.target.value)}
      />

      <button
        className="btn btn-buy min-w-[64px]"
        disabled={busy}
        data-testid="trade-buy-button"
        onClick={() => submit('buy')}
      >
        Buy
      </button>
      <button
        className="btn btn-sell min-w-[64px]"
        disabled={busy}
        data-testid="trade-sell-button"
        onClick={() => submit('sell')}
      >
        Sell
      </button>

      {estimate != null && (
        <span
          className="tnum chip text-text-muted"
          data-testid="trade-estimate"
        >
          ≈ {fmtMoney(estimate)}
        </span>
      )}

      {msg && (
        <span
          className={`rounded-md px-2 py-1 text-xs font-medium ${
            msg.kind === 'ok'
              ? 'bg-up/10 text-up-soft'
              : 'bg-down/10 text-down-soft'
          }`}
          data-testid="trade-message"
        >
          {msg.text}
        </span>
      )}
    </section>
  );
}
