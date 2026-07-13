'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from '@/lib/api';
import type { WatchlistEntry } from '@/types';

export function useWatchlist() {
  const [entries, setEntries] = useState<WatchlistEntry[]>([]);
  const [error, setError] = useState<string | null>(null);
  const mounted = useRef(true);

  const refresh = useCallback(async () => {
    try {
      const list = await api.getWatchlist();
      if (mounted.current) {
        setEntries(list);
        setError(null);
      }
    } catch (e) {
      if (mounted.current) setError((e as Error).message);
    }
  }, []);

  const add = useCallback(
    async (ticker: string) => {
      const clean = ticker.trim().toUpperCase();
      if (!clean) return;
      await api.addWatchlist(clean);
      await refresh();
    },
    [refresh],
  );

  const remove = useCallback(
    async (ticker: string) => {
      await api.removeWatchlist(ticker);
      await refresh();
    },
    [refresh],
  );

  useEffect(() => {
    mounted.current = true;
    refresh();
    return () => {
      mounted.current = false;
    };
  }, [refresh]);

  return { entries, error, refresh, add, remove };
}
