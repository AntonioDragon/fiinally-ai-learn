'use client';

import { useState } from 'react';
import { api, ApiError } from '@/lib/api';
import { useMarketData } from '@/hooks/useMarketData';
import { fmtMoney } from '@/lib/format';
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
      className="panel flex flex-wrap items-center gap-2 px-3 py-2"
      data-testid="trade-bar"
    >
      <span className="text-xs font-semibold uppercase tracking-wider text-text-muted">
        Trade
      </span>

      <input
        className="input w-28 uppercase"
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
        className="btn btn-buy"
        disabled={busy}
        data-testid="trade-buy-button"
        onClick={() => submit('buy')}
      >
        Buy
      </button>
      <button
        className="btn btn-sell"
        disabled={busy}
        data-testid="trade-sell-button"
        onClick={() => submit('sell')}
      >
        Sell
      </button>

      {estimate != null && (
        <span className="tnum text-xs text-text-dim" data-testid="trade-estimate">
          ≈ {fmtMoney(estimate)}
        </span>
      )}

      {msg && (
        <span
          className={`text-xs ${msg.kind === 'ok' ? 'text-up' : 'text-down'}`}
          data-testid="trade-message"
        >
          {msg.text}
        </span>
      )}
    </section>
  );
}
