'use client';

import { useCallback, useEffect, useState } from 'react';
import { MarketDataProvider } from '@/hooks/useMarketData';
import { usePortfolio } from '@/hooks/usePortfolio';
import { useWatchlist } from '@/hooks/useWatchlist';
import { Header } from '@/components/Header';
import { Watchlist } from '@/components/Watchlist';
import { MainChart } from '@/components/MainChart';
import { PortfolioHeatmap } from '@/components/PortfolioHeatmap';
import { PnlChart } from '@/components/PnlChart';
import { PositionsTable } from '@/components/PositionsTable';
import { TradeBar } from '@/components/TradeBar';
import { ChatPanel } from '@/components/ChatPanel';
import type { ChatActions } from '@/types';

function Workstation() {
  const { portfolio, history, refreshPortfolio, refreshHistory } =
    usePortfolio();
  const { entries, add, remove, refresh: refreshWatchlist } = useWatchlist();
  const [selected, setSelected] = useState<string | null>(null);
  const [chatCollapsed, setChatCollapsed] = useState(false);

  // Default the selected ticker to the first watchlist entry once loaded.
  useEffect(() => {
    if (selected == null && entries.length > 0) {
      setSelected(entries[0].ticker);
    }
  }, [entries, selected]);

  const refreshAll = useCallback(() => {
    refreshPortfolio();
    refreshHistory();
    refreshWatchlist();
  }, [refreshPortfolio, refreshHistory, refreshWatchlist]);

  const handleChatActions = useCallback(
    (actions: ChatActions | null) => {
      // The assistant may have traded or changed the watchlist — resync.
      if (!actions) return;
      refreshAll();
    },
    [refreshAll],
  );

  return (
    <div className="flex h-screen flex-col overflow-hidden bg-base">
      <Header portfolio={portfolio} />

      <div className="flex min-h-0 flex-1">
        {/* Left rail: watchlist */}
        <div className="flex w-72 shrink-0 flex-col gap-2 border-r border-border p-2">
          <Watchlist
            entries={entries}
            selected={selected}
            onSelect={setSelected}
            onAdd={add}
            onRemove={remove}
          />
        </div>

        {/* Center: chart + trade bar + lower analytics grid */}
        <div className="flex min-w-0 flex-1 flex-col gap-2 p-2">
          <div className="min-h-0 flex-[3]">
            <MainChart ticker={selected} />
          </div>

          <TradeBar ticker={selected} onFilled={refreshAll} />

          <div className="grid min-h-0 flex-[4] grid-cols-1 gap-2 lg:grid-cols-3">
            <PositionsTable
              portfolio={portfolio}
              selected={selected}
              onSelect={setSelected}
            />
            <PortfolioHeatmap portfolio={portfolio} />
            <PnlChart history={history} />
          </div>
        </div>

        {/* Right rail: AI chat */}
        <ChatPanel
          onActions={handleChatActions}
          collapsed={chatCollapsed}
          onToggle={() => setChatCollapsed((c) => !c)}
        />
      </div>
    </div>
  );
}

export default function Page() {
  return (
    <MarketDataProvider>
      <Workstation />
    </MarketDataProvider>
  );
}
