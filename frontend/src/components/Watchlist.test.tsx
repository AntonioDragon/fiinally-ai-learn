import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Watchlist } from './Watchlist';
import { renderWithMarket } from '@/test-utils';
import type { WatchlistEntry } from '@/types';

const entries: WatchlistEntry[] = [
  {
    ticker: 'AAPL',
    price: 190,
    previous_price: 189,
    change: 1,
    change_percent: 0.53,
    direction: 'up',
    added_at: '2026-01-01T00:00:00Z',
  },
  {
    ticker: 'TSLA',
    price: 250,
    previous_price: 255,
    change: -5,
    change_percent: -1.96,
    direction: 'down',
    added_at: '2026-01-01T00:00:00Z',
  },
];

function setup(overrides: Partial<React.ComponentProps<typeof Watchlist>> = {}) {
  const onSelect = jest.fn();
  const onAdd = jest.fn().mockResolvedValue(undefined);
  const onRemove = jest.fn().mockResolvedValue(undefined);
  renderWithMarket(
    <Watchlist
      entries={entries}
      selected="AAPL"
      onSelect={onSelect}
      onAdd={onAdd}
      onRemove={onRemove}
      {...overrides}
    />,
  );
  return { onSelect, onAdd, onRemove };
}

describe('Watchlist', () => {
  it('renders a row per entry with ticker and change', () => {
    setup();
    const rows = screen.getAllByTestId('watchlist-row');
    expect(rows).toHaveLength(2);
    expect(screen.getByTestId('change-AAPL')).toHaveTextContent('+0.53%');
    expect(screen.getByTestId('change-TSLA')).toHaveTextContent('-1.96%');
  });

  it('marks the selected row via data-selected', () => {
    setup();
    const rows = screen.getAllByTestId('watchlist-row');
    const aapl = rows.find((r) => r.getAttribute('data-ticker') === 'AAPL');
    expect(aapl).toHaveAttribute('data-selected', 'true');
  });

  it('selects a ticker on row click', async () => {
    const { onSelect } = setup();
    const rows = screen.getAllByTestId('watchlist-row');
    const tsla = rows.find((r) => r.getAttribute('data-ticker') === 'TSLA')!;
    await userEvent.click(tsla);
    expect(onSelect).toHaveBeenCalledWith('TSLA');
  });

  it('adds a ticker (uppercased) via the form', async () => {
    const { onAdd } = setup();
    await userEvent.type(screen.getByTestId('watchlist-add-input'), 'pypl');
    await userEvent.click(screen.getByTestId('watchlist-add-button'));
    await waitFor(() => expect(onAdd).toHaveBeenCalledWith('PYPL'));
  });

  it('removes a ticker without selecting the row', async () => {
    const { onRemove, onSelect } = setup();
    await userEvent.click(screen.getByTestId('watchlist-remove-TSLA'));
    expect(onRemove).toHaveBeenCalledWith('TSLA');
    expect(onSelect).not.toHaveBeenCalled();
  });

  it('shows an error when add fails', async () => {
    const onAdd = jest.fn().mockRejectedValue(new Error('already watching'));
    setup({ onAdd });
    await userEvent.type(screen.getByTestId('watchlist-add-input'), 'AAPL');
    await userEvent.click(screen.getByTestId('watchlist-add-button'));
    await waitFor(() =>
      expect(screen.getByTestId('watchlist-error')).toHaveTextContent(
        'already watching',
      ),
    );
  });
});
