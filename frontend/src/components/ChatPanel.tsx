'use client';

import { useEffect, useRef, useState } from 'react';
import { api, ApiError } from '@/lib/api';
import { fmtMoney } from '@/lib/format';
import { IconSparkles, IconSend, IconChevron } from './ui/Icons';
import type { ChatActions, ChatMessage } from '@/types';

interface Props {
  // Called after each assistant turn (trades/watchlist may have changed).
  onActions: (actions: ChatActions | null) => void;
  collapsed: boolean;
  onToggle: () => void;
}

let idSeq = 0;
const nextId = () => `m${++idSeq}-${Date.now()}`;

// Docked, collapsible AI chat sidebar. Renders scrolling history, a loading
// indicator while awaiting the LLM, and inline confirmations for any trades /
// watchlist changes the assistant executed.
export function ChatPanel({ onActions, collapsed, onToggle }: Props) {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: nextId(),
      role: 'assistant',
      content:
        "Hi, I'm FinAlly. Ask me to analyze your portfolio, or tell me to buy, sell, or update your watchlist.",
    },
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = scrollRef.current;
    if (!el) return;
    // Feature-detect scrollTo (jsdom / older engines lack it) and fall back.
    if (typeof el.scrollTo === 'function') {
      el.scrollTo({ top: el.scrollHeight });
    } else {
      el.scrollTop = el.scrollHeight;
    }
  }, [messages, loading]);

  async function send(e: React.FormEvent) {
    e.preventDefault();
    const text = input.trim();
    if (!text || loading) return;

    const userMsg: ChatMessage = { id: nextId(), role: 'user', content: text };
    setMessages((m) => [...m, userMsg]);
    setInput('');
    setLoading(true);

    try {
      const res = await api.chat(text);
      setMessages((m) => [
        ...m,
        {
          id: nextId(),
          role: 'assistant',
          content: res.message,
          actions: res.actions,
        },
      ]);
      onActions(res.actions);
    } catch (err) {
      const text =
        err instanceof ApiError
          ? err.message
          : (err as Error).message ?? 'Chat request failed';
      setMessages((m) => [
        ...m,
        {
          id: nextId(),
          role: 'assistant',
          content: `⚠ ${text}`,
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  if (collapsed) {
    return (
      <button
        onClick={onToggle}
        data-testid="chat-toggle"
        className="btn btn-submit h-full w-11 shrink-0 flex-col gap-2 rounded-lg [writing-mode:vertical-rl]"
        title="Open AI assistant"
      >
        <IconSparkles className="h-4 w-4 rotate-90" />
        AI Chat
      </button>
    );
  }

  return (
    <section
      className="glass flex w-80 shrink-0 flex-col rounded-lg"
      data-testid="chat-panel"
    >
      <div className="panel-header">
        <span className="grid h-5 w-5 place-items-center rounded bg-secondary/25 text-secondary-soft">
          <IconSparkles className="h-3.5 w-3.5" />
        </span>
        <span className="panel-title flex-1 text-transparent [background:linear-gradient(90deg,#f5c542,#4fbdf0)] bg-clip-text">
          FinAlly Assistant
        </span>
        <button
          onClick={onToggle}
          data-testid="chat-toggle"
          className="btn-ghost rounded p-1"
          title="Collapse"
        >
          <IconChevron className="h-4 w-4" />
        </button>
      </div>

      <div
        ref={scrollRef}
        className="min-h-0 flex-1 space-y-3 overflow-y-auto p-3"
        data-testid="chat-messages"
      >
        {messages.map((m) => (
          <div
            key={m.id}
            data-testid="chat-message"
            data-role={m.role}
            className={`animate-msg-in ${
              m.role === 'user' ? 'text-right' : 'text-left'
            }`}
          >
            <div
              className={`inline-block max-w-[92%] whitespace-pre-wrap rounded-2xl px-3 py-2 text-sm leading-relaxed shadow-panel ${
                m.role === 'user'
                  ? 'rounded-br-sm bg-primary/20 text-text-primary ring-1 ring-inset ring-primary/25'
                  : 'rounded-bl-sm bg-elevated/90 text-text-primary ring-1 ring-inset ring-border-muted'
              }`}
            >
              {m.content}
            </div>
            {m.actions && <ActionConfirmations actions={m.actions} />}
          </div>
        ))}

        {loading && (
          <div className="animate-msg-in text-left" data-testid="chat-loading">
            <div className="inline-flex items-center gap-1 rounded-2xl rounded-bl-sm bg-elevated/90 px-3 py-2.5 ring-1 ring-inset ring-border-muted">
              <Dot delay="0ms" />
              <Dot delay="150ms" />
              <Dot delay="300ms" />
            </div>
          </div>
        )}
      </div>

      <form
        onSubmit={send}
        className="flex items-center gap-2 border-t border-border-muted p-2.5"
      >
        <input
          className="input flex-1"
          placeholder="Ask FinAlly…"
          value={input}
          disabled={loading}
          data-testid="chat-input"
          onChange={(e) => setInput(e.target.value)}
        />
        <button
          type="submit"
          className="btn btn-submit px-3"
          disabled={loading || !input.trim()}
          data-testid="chat-send"
          title="Send"
        >
          <IconSend className="h-4 w-4" />
        </button>
      </form>
    </section>
  );
}

function ActionConfirmations({ actions }: { actions: ChatActions }) {
  const trades = actions.trades ?? [];
  const changes = actions.watchlist_changes ?? [];
  if (trades.length === 0 && changes.length === 0) return null;

  return (
    <div
      className="mt-1.5 space-y-1 text-left text-xs"
      data-testid="chat-actions"
    >
      {trades.map((t, i) => {
        const ok = t.status === 'executed';
        return (
          <div
            key={`t${i}`}
            data-testid="chat-trade-action"
            data-status={t.status}
            className={`flex items-center gap-1.5 rounded-lg border px-2 py-1.5 font-medium ${
              ok
                ? 'border-up/40 bg-up/10 text-up-soft'
                : 'border-down/40 bg-down/10 text-down-soft'
            }`}
          >
            <span aria-hidden>{ok ? '✓' : '✗'}</span>
            <span className="tnum">
              {t.side.toUpperCase()} {t.quantity} {t.ticker}
              {ok && t.price != null ? ` @ ${fmtMoney(t.price)}` : ''}
              {!ok && t.error ? ` — ${t.error}` : ''}
            </span>
          </div>
        );
      })}
      {changes.map((c, i) => {
        const ok = c.status === 'executed';
        return (
          <div
            key={`w${i}`}
            data-testid="chat-watchlist-action"
            data-status={c.status}
            className={`flex items-center gap-1.5 rounded-lg border px-2 py-1.5 font-medium ${
              ok
                ? 'border-primary/40 bg-primary/10 text-primary-soft'
                : 'border-text-dim/40 bg-elevated text-text-muted'
            }`}
          >
            <span aria-hidden>{ok ? '✓' : '•'}</span>
            <span>
              watchlist {c.action} {c.ticker}
              {!ok && c.error ? ` — ${c.error}` : ''}
            </span>
          </div>
        );
      })}
    </div>
  );
}

function Dot({ delay }: { delay: string }) {
  return (
    <span
      className="inline-block h-1.5 w-1.5 animate-bounce rounded-full bg-secondary-soft"
      style={{ animationDelay: delay }}
    />
  );
}
