import { render, type RenderOptions } from '@testing-library/react';
import { act } from 'react';
import type { ReactElement, ReactNode } from 'react';
import { MarketDataProvider } from '@/hooks/useMarketData';
import type { PriceMap } from '@/types';

// A controllable fake EventSource so tests can drive SSE ticks deterministically
// without a real network connection.
export class FakeEventSource {
  static readonly CONNECTING = 0;
  static readonly OPEN = 1;
  static readonly CLOSED = 2;
  static last: FakeEventSource | null = null;

  url: string;
  readyState = FakeEventSource.CONNECTING;
  private listeners: Record<string, ((e: Event | MessageEvent) => void)[]> = {};

  constructor(url: string) {
    this.url = url;
    FakeEventSource.last = this;
  }

  addEventListener(type: string, cb: (e: Event | MessageEvent) => void) {
    (this.listeners[type] ??= []).push(cb);
  }

  removeEventListener(type: string, cb: (e: Event | MessageEvent) => void) {
    this.listeners[type] = (this.listeners[type] ?? []).filter((f) => f !== cb);
  }

  close() {
    this.readyState = FakeEventSource.CLOSED;
  }

  private emit(type: string, event: Event | MessageEvent) {
    (this.listeners[type] ?? []).forEach((cb) => cb(event));
  }

  open() {
    this.readyState = FakeEventSource.OPEN;
    this.emit('open', new Event('open'));
  }

  message(prices: PriceMap) {
    this.readyState = FakeEventSource.OPEN;
    this.emit('message', { data: JSON.stringify(prices) } as MessageEvent);
  }

  error(closed = false) {
    if (closed) this.readyState = FakeEventSource.CLOSED;
    this.emit('error', new Event('error'));
  }
}

interface WrapperOptions extends Omit<RenderOptions, 'wrapper'> {
  initialPrices?: PriceMap;
}

// Render a component inside a MarketDataProvider backed by a FakeEventSource.
// Returns the fake source so tests can push ticks. Any initialPrices are
// delivered as one synchronous message before assertions run.
export function renderWithMarket(
  ui: ReactElement,
  { initialPrices, ...options }: WrapperOptions = {},
) {
  const factory = (url: string) => new FakeEventSource(url) as unknown as EventSource;

  function Wrapper({ children }: { children: ReactNode }) {
    return (
      <MarketDataProvider eventSourceFactory={factory}>
        {children}
      </MarketDataProvider>
    );
  }

  const result = render(ui, { wrapper: Wrapper, ...options });

  const source = FakeEventSource.last!;
  if (initialPrices) {
    act(() => {
      source.open();
      source.message(initialPrices);
    });
  }

  return { ...result, source };
}
