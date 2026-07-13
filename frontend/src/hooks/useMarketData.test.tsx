import { act } from 'react';
import { render, screen } from '@testing-library/react';
import { MarketDataProvider, useMarketData } from './useMarketData';
import { FakeEventSource } from '@/test-utils';
import type { PriceMap } from '@/types';

function Probe() {
  const { prices, sparklines, status } = useMarketData();
  const aapl = prices.AAPL;
  return (
    <div>
      <span data-testid="status">{status}</span>
      <span data-testid="price">{aapl ? aapl.price : 'none'}</span>
      <span data-testid="spark-len">{sparklines.AAPL?.length ?? 0}</span>
    </div>
  );
}

const tick = (price: number): PriceMap => ({
  AAPL: {
    ticker: 'AAPL',
    price,
    previous_price: price - 1,
    timestamp: Date.now(),
    change: 1,
    change_percent: 0.5,
    direction: 'up',
  },
});

function setup() {
  const factory = (url: string) =>
    new FakeEventSource(url) as unknown as EventSource;
  render(
    <MarketDataProvider eventSourceFactory={factory}>
      <Probe />
    </MarketDataProvider>,
  );
  return FakeEventSource.last!;
}

describe('MarketDataProvider / useMarketData', () => {
  it('starts in a reconnecting state before the stream opens', () => {
    setup();
    expect(screen.getByTestId('status')).toHaveTextContent('reconnecting');
  });

  it('reflects connected status and updates prices on a message', () => {
    const src = setup();
    act(() => {
      src.open();
      src.message(tick(190.5));
    });
    expect(screen.getByTestId('status')).toHaveTextContent('connected');
    expect(screen.getByTestId('price')).toHaveTextContent('190.5');
  });

  it('accumulates a sparkline series across ticks', () => {
    const src = setup();
    act(() => {
      src.open();
      src.message(tick(100));
      src.message(tick(101));
      src.message(tick(102));
    });
    expect(screen.getByTestId('spark-len')).toHaveTextContent('3');
  });

  it('marks disconnected when the browser gives up (CLOSED)', () => {
    const src = setup();
    act(() => src.error(true));
    expect(screen.getByTestId('status')).toHaveTextContent('disconnected');
  });

  it('marks reconnecting on a transient error', () => {
    const src = setup();
    act(() => {
      src.open();
      src.message(tick(100));
      src.error(false);
    });
    expect(screen.getByTestId('status')).toHaveTextContent('reconnecting');
  });
});
