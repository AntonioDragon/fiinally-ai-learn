import { screen } from '@testing-library/react';
import { PositionsTable } from './PositionsTable';
import { renderWithMarket } from '@/test-utils';
import type { PriceMap, Portfolio } from '@/types';

const portfolio: Portfolio = {
  cash_balance: 5000,
  holdings_value: 3800,
  total_value: 8800,
  total_cost_basis: 3500,
  total_unrealized_pnl: 300,
  total_unrealized_pnl_percent: 8.57,
  positions: [
    {
      ticker: 'AAPL',
      quantity: 10,
      avg_cost: 180,
      current_price: 190,
      market_value: 1900,
      cost_basis: 1800,
      unrealized_pnl: 100,
      unrealized_pnl_percent: 5.56,
    },
  ],
};

const livePrices: PriceMap = {
  AAPL: {
    ticker: 'AAPL',
    price: 200, // live price above avg_cost 180 -> +20/share, +11.11%
    previous_price: 190,
    timestamp: Date.now(),
    change: 10,
    change_percent: 5.26,
    direction: 'up',
  },
};

describe('PositionsTable', () => {
  it('renders a row per position', () => {
    renderWithMarket(
      <PositionsTable portfolio={portfolio} selected={null} onSelect={() => {}} />,
    );
    expect(screen.getAllByTestId('position-row')).toHaveLength(1);
  });

  it('recomputes P&L live from the SSE price', () => {
    renderWithMarket(
      <PositionsTable portfolio={portfolio} selected={null} onSelect={() => {}} />,
      { initialPrices: livePrices },
    );
    // (200 - 180) * 10 = +$200.00 unrealized P&L
    expect(screen.getByTestId('position-pnl-AAPL')).toHaveTextContent('+$200.00');
  });

  it('shows an empty state with no positions', () => {
    renderWithMarket(
      <PositionsTable
        portfolio={{ ...portfolio, positions: [] }}
        selected={null}
        onSelect={() => {}}
      />,
    );
    expect(screen.queryByTestId('position-row')).toBeNull();
    expect(screen.getByText(/No positions/i)).toBeInTheDocument();
  });
});
