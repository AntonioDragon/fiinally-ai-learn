'use client';

import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from 'react';
import type {
  ConnectionStatus,
  PriceMap,
  PriceTick,
  SparkPoint,
} from '@/types';

// Max samples retained per ticker for the watchlist sparkline.
const MAX_SPARK_POINTS = 120;

interface MarketDataValue {
  prices: PriceMap;
  sparklines: Record<string, SparkPoint[]>;
  status: ConnectionStatus;
  getTick: (ticker: string) => PriceTick | undefined;
}

const MarketDataContext = createContext<MarketDataValue | null>(null);

interface ProviderProps {
  children: ReactNode;
  // Injectable for tests; defaults to the browser EventSource.
  eventSourceFactory?: (url: string) => EventSource;
  url?: string;
}

export function MarketDataProvider({
  children,
  eventSourceFactory,
  url = '/api/stream/prices',
}: ProviderProps) {
  const [prices, setPrices] = useState<PriceMap>({});
  const [sparklines, setSparklines] = useState<Record<string, SparkPoint[]>>(
    {},
  );
  const [status, setStatus] = useState<ConnectionStatus>('reconnecting');
  // Live ref so getTick reflects the newest map without re-subscribing.
  const pricesRef = useRef<PriceMap>({});

  useEffect(() => {
    const factory =
      eventSourceFactory ??
      ((u: string) => new EventSource(u));

    let es: EventSource;
    try {
      es = factory(url);
    } catch {
      setStatus('disconnected');
      return;
    }

    const handleOpen = () => setStatus('connected');

    const handleMessage = (evt: MessageEvent) => {
      setStatus('connected');
      let map: PriceMap;
      try {
        map = JSON.parse(evt.data);
      } catch {
        return;
      }
      if (!map || typeof map !== 'object') return;

      const now = Date.now();
      pricesRef.current = { ...pricesRef.current, ...map };
      setPrices((prev) => ({ ...prev, ...map }));

      setSparklines((prev) => {
        const next = { ...prev };
        for (const ticker of Object.keys(map)) {
          const tick = map[ticker];
          if (tick == null || typeof tick.price !== 'number') continue;
          const series = next[ticker] ? [...next[ticker]] : [];
          series.push({ t: tick.timestamp ?? now, price: tick.price });
          if (series.length > MAX_SPARK_POINTS) {
            series.splice(0, series.length - MAX_SPARK_POINTS);
          }
          next[ticker] = series;
        }
        return next;
      });
    };

    const handleError = () => {
      // EventSource auto-reconnects; reflect the transient state.
      // readyState CLOSED === 2 means the browser gave up (or endpoint 404).
      // Use the numeric literal rather than the global EventSource.CLOSED so
      // this is safe in environments (tests/SSR) where the global is absent.
      if (es.readyState === 2) {
        setStatus('disconnected');
      } else {
        setStatus('reconnecting');
      }
    };

    es.addEventListener('open', handleOpen);
    es.addEventListener('message', handleMessage);
    es.addEventListener('error', handleError);

    return () => {
      es.removeEventListener('open', handleOpen);
      es.removeEventListener('message', handleMessage);
      es.removeEventListener('error', handleError);
      es.close();
    };
  }, [eventSourceFactory, url]);

  const value = useMemo<MarketDataValue>(
    () => ({
      prices,
      sparklines,
      status,
      getTick: (ticker: string) => pricesRef.current[ticker],
    }),
    [prices, sparklines, status],
  );

  return (
    <MarketDataContext.Provider value={value}>
      {children}
    </MarketDataContext.Provider>
  );
}

export function useMarketData(): MarketDataValue {
  const ctx = useContext(MarketDataContext);
  if (!ctx) {
    throw new Error('useMarketData must be used within a MarketDataProvider');
  }
  return ctx;
}
