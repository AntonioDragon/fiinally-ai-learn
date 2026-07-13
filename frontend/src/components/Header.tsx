'use client';

import { useMarketData } from '@/hooks/useMarketData';
import { fmtMoney, fmtPercent, pnlClass } from '@/lib/format';
import type { ConnectionStatus, Portfolio } from '@/types';

const STATUS_META: Record<
  ConnectionStatus,
  { color: string; label: string }
> = {
  connected: { color: 'bg-up', label: 'Connected' },
  reconnecting: { color: 'bg-accent', label: 'Reconnecting' },
  disconnected: { color: 'bg-down', label: 'Disconnected' },
};

interface Props {
  portfolio: Portfolio | null;
}

export function Header({ portfolio }: Props) {
  const { status } = useMarketData();
  const meta = STATUS_META[status];

  return (
    <header
      className="flex items-center justify-between border-b border-border bg-panel-alt px-4 py-2"
      data-testid="header"
    >
      <div className="flex items-center gap-3">
        <span className="text-lg font-bold tracking-tight text-accent">
          Fin<span className="text-primary">Ally</span>
        </span>
        <span className="hidden text-xs uppercase tracking-widest text-text-dim sm:inline">
          AI Trading Workstation
        </span>
      </div>

      <div className="flex items-center gap-6">
        <Stat
          label="Total Value"
          testId="header-total-value"
          value={fmtMoney(portfolio?.total_value)}
          sub={
            portfolio ? (
              <span
                className={pnlClass(portfolio.total_unrealized_pnl)}
                data-testid="header-total-pnl"
              >
                {fmtPercent(portfolio.total_unrealized_pnl_percent)}
              </span>
            ) : null
          }
        />
        <Stat
          label="Cash"
          testId="header-cash-balance"
          value={fmtMoney(portfolio?.cash_balance)}
        />

        <div className="flex items-center gap-2" title={meta.label}>
          <span
            data-testid="connection-dot"
            data-status={status}
            className={`inline-block h-2.5 w-2.5 rounded-full ${meta.color} ${
              status !== 'connected' ? 'animate-pulse' : ''
            }`}
          />
          <span className="hidden text-xs text-text-muted md:inline">
            {meta.label}
          </span>
        </div>
      </div>
    </header>
  );
}

function Stat({
  label,
  value,
  sub,
  testId,
}: {
  label: string;
  value: string;
  sub?: React.ReactNode;
  testId?: string;
}) {
  return (
    <div className="text-right leading-tight">
      <div className="text-[10px] uppercase tracking-wider text-text-dim">
        {label}
      </div>
      <div className="tnum text-sm font-semibold" data-testid={testId}>
        {value} {sub}
      </div>
    </div>
  );
}
