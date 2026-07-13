// Shared types mirroring the backend REST/SSE contracts
// (planning/API_READY.md and planning/LLM_READY.md).

export type Direction = 'up' | 'down' | 'flat';
export type Side = 'buy' | 'sell';

// --- SSE price tick (/api/stream/prices) ---
export interface PriceTick {
  ticker: string;
  price: number;
  previous_price: number;
  timestamp: number;
  change: number;
  change_percent: number;
  direction: Direction;
}

// The SSE event data is an object keyed by ticker.
export type PriceMap = Record<string, PriceTick>;

// --- Watchlist (/api/watchlist) ---
export interface WatchlistEntry {
  ticker: string;
  price: number | null;
  previous_price: number | null;
  change: number | null;
  change_percent: number | null;
  direction: Direction | null;
  added_at: string;
}

// --- Portfolio (/api/portfolio) ---
export interface Position {
  ticker: string;
  quantity: number;
  avg_cost: number;
  current_price: number | null;
  market_value: number | null;
  cost_basis: number;
  unrealized_pnl: number | null;
  unrealized_pnl_percent: number | null;
}

export interface Portfolio {
  cash_balance: number;
  positions: Position[];
  holdings_value: number;
  total_value: number;
  total_cost_basis: number;
  total_unrealized_pnl: number;
  total_unrealized_pnl_percent: number;
}

// --- Trade (/api/portfolio/trade) ---
export interface TradeRequest {
  ticker: string;
  quantity: number;
  side: Side;
}

export interface TradeResponse {
  trade: {
    id: string;
    ticker: string;
    side: Side;
    quantity: number;
    price: number;
    executed_at: string;
  };
  position: { ticker: string; quantity: number; avg_cost: number } | null;
  cash_balance: number;
  total_value: number;
}

// --- History (/api/portfolio/history) ---
export interface HistoryPoint {
  total_value: number;
  recorded_at: string;
}

// --- Chat (/api/chat) ---
export interface ChatTradeAction {
  ticker: string;
  side: Side;
  quantity: number;
  status: 'executed' | 'failed';
  price?: number;
  cash_balance?: number;
  total_value?: number;
  error?: string;
}

export interface ChatWatchlistAction {
  ticker: string;
  action: 'add' | 'remove';
  status: 'executed' | 'noop' | 'failed';
  error?: string;
}

export interface ChatActions {
  trades: ChatTradeAction[];
  watchlist_changes: ChatWatchlistAction[];
}

export interface ChatResponse {
  message: string;
  actions: ChatActions | null;
}

export type ChatRole = 'user' | 'assistant';

export interface ChatMessage {
  id: string;
  role: ChatRole;
  content: string;
  actions?: ChatActions | null;
  pending?: boolean;
}

// Connection status for the SSE stream (header dot).
export type ConnectionStatus = 'connected' | 'reconnecting' | 'disconnected';

// A single accumulated sparkline sample.
export interface SparkPoint {
  t: number;
  price: number;
}
