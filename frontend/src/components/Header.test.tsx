import { screen } from '@testing-library/react';
import { act } from 'react';
import { Header } from './Header';
import { renderWithMarket } from '@/test-utils';
import type { Portfolio } from '@/types';

const portfolio: Portfolio = {
  cash_balance: 5000,
  holdings_value: 5000,
  total_value: 10000,
  total_cost_basis: 4800,
  total_unrealized_pnl: 200,
  total_unrealized_pnl_percent: 4.17,
  positions: [],
};

describe('Header', () => {
  it('renders live total value and cash balance', () => {
    renderWithMarket(<Header portfolio={portfolio} />);
    expect(screen.getByTestId('header-total-value')).toHaveTextContent('$10,000.00');
    expect(screen.getByTestId('header-cash-balance')).toHaveTextContent('$5,000.00');
  });

  it('shows dashes before the portfolio loads', () => {
    renderWithMarket(<Header portfolio={null} />);
    expect(screen.getByTestId('header-total-value')).toHaveTextContent('—');
  });

  it('starts reconnecting and turns connected on a tick', () => {
    const { source } = renderWithMarket(<Header portfolio={portfolio} />);
    expect(screen.getByTestId('connection-dot')).toHaveAttribute(
      'data-status',
      'reconnecting',
    );
    act(() => {
      source.open();
      source.message({});
    });
    expect(screen.getByTestId('connection-dot')).toHaveAttribute(
      'data-status',
      'connected',
    );
  });
});
