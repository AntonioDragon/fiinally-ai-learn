import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { TradeBar } from './TradeBar';
import { renderWithMarket } from '@/test-utils';
import { api } from '@/lib/api';
import type { TradeResponse } from '@/types';

jest.mock('@/lib/api', () => ({
  api: { trade: jest.fn() },
  ApiError: class ApiError extends Error {},
}));

const tradeMock = api.trade as jest.MockedFunction<typeof api.trade>;

const okResponse: TradeResponse = {
  trade: {
    id: 't1',
    ticker: 'AAPL',
    side: 'buy',
    quantity: 5,
    price: 190,
    executed_at: '2026-01-01T00:00:00Z',
  },
  position: { ticker: 'AAPL', quantity: 5, avg_cost: 190 },
  cash_balance: 9050,
  total_value: 10000,
};

describe('TradeBar', () => {
  it('submits a buy with the selected ticker and quantity', async () => {
    tradeMock.mockResolvedValueOnce(okResponse);
    const onFilled = jest.fn();
    renderWithMarket(<TradeBar ticker="AAPL" onFilled={onFilled} />);

    await userEvent.type(screen.getByTestId('trade-qty-input'), '5');
    await userEvent.click(screen.getByTestId('trade-buy-button'));

    await waitFor(() =>
      expect(tradeMock).toHaveBeenCalledWith({
        ticker: 'AAPL',
        quantity: 5,
        side: 'buy',
      }),
    );
    expect(onFilled).toHaveBeenCalled();
    expect(screen.getByTestId('trade-message')).toHaveTextContent('BUY 5 AAPL');
  });

  it('validates quantity before calling the API', async () => {
    const onFilled = jest.fn();
    renderWithMarket(<TradeBar ticker="AAPL" onFilled={onFilled} />);
    await userEvent.click(screen.getByTestId('trade-sell-button'));
    expect(tradeMock).not.toHaveBeenCalled();
    expect(screen.getByTestId('trade-message')).toHaveTextContent(
      /greater than 0/i,
    );
  });

  it('requires a ticker when none is selected', async () => {
    renderWithMarket(<TradeBar ticker={null} onFilled={() => {}} />);
    await userEvent.type(screen.getByTestId('trade-qty-input'), '3');
    await userEvent.click(screen.getByTestId('trade-buy-button'));
    expect(tradeMock).not.toHaveBeenCalled();
    expect(screen.getByTestId('trade-message')).toHaveTextContent(/Enter a ticker/i);
  });

  it('surfaces a server error message', async () => {
    tradeMock.mockRejectedValueOnce(new Error('Insufficient cash'));
    renderWithMarket(<TradeBar ticker="AAPL" onFilled={() => {}} />);
    await userEvent.type(screen.getByTestId('trade-qty-input'), '100');
    await userEvent.click(screen.getByTestId('trade-buy-button'));
    await waitFor(() =>
      expect(screen.getByTestId('trade-message')).toHaveTextContent(
        'Insufficient cash',
      ),
    );
  });
});
