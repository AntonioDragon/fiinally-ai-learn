'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from '@/lib/api';
import type { Portfolio, HistoryPoint } from '@/types';

// Poll portfolio + history so P&L / positions stay fresh alongside the SSE
// price stream (which drives live valuation independently in the UI).
const PORTFOLIO_POLL_MS = 5000;
const HISTORY_POLL_MS = 15000;

export function usePortfolio() {
  const [portfolio, setPortfolio] = useState<Portfolio | null>(null);
  const [history, setHistory] = useState<HistoryPoint[]>([]);
  const [error, setError] = useState<string | null>(null);
  const mounted = useRef(true);

  const refreshPortfolio = useCallback(async () => {
    try {
      const p = await api.getPortfolio();
      if (mounted.current) {
        setPortfolio(p);
        setError(null);
      }
    } catch (e) {
      if (mounted.current) setError((e as Error).message);
    }
  }, []);

  const refreshHistory = useCallback(async () => {
    try {
      const h = await api.getHistory();
      if (mounted.current) setHistory(h);
    } catch {
      // history is non-critical; keep the last good value
    }
  }, []);

  useEffect(() => {
    mounted.current = true;
    refreshPortfolio();
    refreshHistory();
    const p = setInterval(refreshPortfolio, PORTFOLIO_POLL_MS);
    const h = setInterval(refreshHistory, HISTORY_POLL_MS);
    return () => {
      mounted.current = false;
      clearInterval(p);
      clearInterval(h);
    };
  }, [refreshPortfolio, refreshHistory]);

  return { portfolio, history, error, refreshPortfolio, refreshHistory };
}
