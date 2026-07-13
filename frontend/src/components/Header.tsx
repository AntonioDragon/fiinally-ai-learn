'use client';

import { useMarketData } from '@/hooks/useMarketData';
import { fmtMoney, fmtPercent, pnlClass } from '@/lib/format';
import { IconBolt } from './ui/Icons';
import type { ConnectionStatus, Portfolio } from '@/types';

const STATUS_META: Record<
  ConnectionStatus,
  { dot: string; ring: string; label: string }
> = {
  connected: { dot: 'bg-up', ring: 'animate-pulse-ring', label: 'Live' },
  reconnecting: { dot: 'bg-accent', ring: 'animate-pulse', label: 'Reconnecting' },
  disconnected: { dot: 'bg-down', ring: 'animate-pulse', label: 'Offline' },
};

interface Props {
  portfolio: Portfolio | null;
}

export function Header({ portfolio }: Props) {
  const { status } = useMarketData();
  const meta = STATUS_META[status];

  return (
    <header
      className="glass z-20 flex items-center justify-between rounded-none border-x-0 border-t-0 px-4 py-2.5"
      data-testid="header"
    >
      <div className="flex items-center gap-3">
        <span className="grid h-8 w-8 place-items-center rounded-md bg-brand-gradient text-base shadow-glow-accent">
          <IconBolt className="h-4 w-4 text-black/85" />
        </span>
        <div className="leading-none">
          <span className="text-lg font-bold tracking-tight text-gradient">
            FinAlly
          </span>
          <span className="ml-2 hidden align-middle text-2xs font-medium uppercase tracking-[0.22em] text-text-dim sm:inline">
            AI Trading Workstation
          </span>
        </div>
      </div>

      <div className="flex items-center gap-4 md:gap-6">
        <Stat
          label="Total Value"
          testId="header-total-value"
          value={fmtMoney(portfolio?.total_value)}
          sub={
            portfolio ? (
              <span
                className={`ml-1.5 rounded px-1.5 py-0.5 text-2xs ${pnlClass(
                  portfolio.total_unrealized_pnl,
                )} ${
                  portfolio.total_unrealized_pnl >= 0
                    ? 'bg-up/10'
                    : 'bg-down/10'
                }`}
                data-testid="header-total-pnl"
              >
                {fmtPercent(portfolio.total_unrealized_pnl_percent)}
              </span>
            ) : null
          }
        />
        <span className="hidden h-8 w-px bg-border-muted md:block" />
        <Stat
          label="Cash"
          testId="header-cash-balance"
          value={fmtMoney(portfolio?.cash_balance)}
        />

        <div
          className="flex items-center gap-2 rounded-full border border-border-muted bg-base-alt/60 px-2.5 py-1"
          title={meta.label}
        >
          <span className="relative flex h-2.5 w-2.5 items-center justify-center">
            <span
              data-testid="connection-dot"
              data-status={status}
              className={`inline-block h-2.5 w-2.5 rounded-full ${meta.dot} ${meta.ring}`}
            />
          </span>
          <span className="hidden text-2xs font-medium uppercase tracking-wider text-text-muted md:inline">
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
      <div className="text-[10px] font-medium uppercase tracking-[0.16em] text-text-dim">
        {label}
      </div>
      <div
        className="tnum text-sm font-semibold text-text-primary"
        data-testid={testId}
      >
        {value} {sub}
      </div>
    </div>
  );
}
