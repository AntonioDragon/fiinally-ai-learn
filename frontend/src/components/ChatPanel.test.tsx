import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { render } from '@testing-library/react';
import { ChatPanel } from './ChatPanel';
import { api } from '@/lib/api';
import type { ChatResponse } from '@/types';

jest.mock('@/lib/api', () => ({
  api: { chat: jest.fn() },
  ApiError: class ApiError extends Error {},
}));

const chatMock = api.chat as jest.MockedFunction<typeof api.chat>;

function renderPanel(props: Partial<React.ComponentProps<typeof ChatPanel>> = {}) {
  const onActions = jest.fn();
  const onToggle = jest.fn();
  render(
    <ChatPanel
      onActions={onActions}
      collapsed={false}
      onToggle={onToggle}
      {...props}
    />,
  );
  return { onActions, onToggle };
}

describe('ChatPanel', () => {
  it('renders the greeting message', () => {
    renderPanel();
    expect(screen.getByTestId('chat-messages')).toHaveTextContent(/FinAlly/);
  });

  it('collapses to a toggle button when collapsed', () => {
    renderPanel({ collapsed: true });
    expect(screen.queryByTestId('chat-panel')).toBeNull();
    expect(screen.getByTestId('chat-toggle')).toBeInTheDocument();
  });

  it('sends a message and renders the assistant reply', async () => {
    const response: ChatResponse = { message: 'Looks balanced.', actions: null };
    chatMock.mockResolvedValueOnce(response);

    const { onActions } = renderPanel();
    await userEvent.type(screen.getByTestId('chat-input'), 'How am I doing?');
    await userEvent.click(screen.getByTestId('chat-send'));

    await waitFor(() =>
      expect(screen.getByTestId('chat-messages')).toHaveTextContent(
        'Looks balanced.',
      ),
    );
    expect(chatMock).toHaveBeenCalledWith('How am I doing?');
    expect(onActions).toHaveBeenCalledWith(null);
  });

  it('shows the loading indicator while awaiting the reply', async () => {
    let resolve!: (v: ChatResponse) => void;
    chatMock.mockReturnValueOnce(
      new Promise<ChatResponse>((r) => {
        resolve = r;
      }),
    );

    renderPanel();
    await userEvent.type(screen.getByTestId('chat-input'), 'hello');
    await userEvent.click(screen.getByTestId('chat-send'));

    expect(await screen.findByTestId('chat-loading')).toBeInTheDocument();

    resolve({ message: 'done', actions: null });
    await waitFor(() =>
      expect(screen.queryByTestId('chat-loading')).toBeNull(),
    );
  });

  it('renders inline trade confirmations from actions', async () => {
    const response: ChatResponse = {
      message: 'Bought AAPL.',
      actions: {
        trades: [
          {
            ticker: 'AAPL',
            side: 'buy',
            quantity: 10,
            status: 'executed',
            price: 190,
          },
        ],
        watchlist_changes: [],
      },
    };
    chatMock.mockResolvedValueOnce(response);

    renderPanel();
    await userEvent.type(screen.getByTestId('chat-input'), 'buy 10 AAPL');
    await userEvent.click(screen.getByTestId('chat-send'));

    const action = await screen.findByTestId('chat-trade-action');
    expect(action).toHaveAttribute('data-status', 'executed');
    expect(action).toHaveTextContent('BUY 10 AAPL');
  });
});
