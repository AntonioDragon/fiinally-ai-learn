'use client';

import {
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { fmtMoney } from '@/lib/format';
import type { HistoryPoint } from '@/types';

interface Props {
  history: HistoryPoint[];
}

// Total portfolio value over time from /api/portfolio/history (oldest-first).
export function PnlChart({ history }: Props) {
  const data = history.map((h) => ({
    value: h.total_value,
    label: new Date(h.recorded_at).toLocaleTimeString('en-US', {
      hour12: false,
      hour: '2-digit',
      minute: '2-digit',
    }),
  }));

  const first = data[0]?.value ?? 0;
  const last = data[data.length - 1]?.value ?? 0;
  const up = last >= first;
  const stroke = up ? '#26a269' : '#e5484d';

  return (
    <section className="panel flex min-h-0 flex-col" data-testid="pnl-chart">
      <div className="panel-header">Portfolio Value</div>
      <div className="min-h-0 flex-1 p-2">
        {data.length < 2 ? (
          <div className="flex h-full items-center justify-center text-sm text-text-dim">
            Building history…
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <LineChart
              data={data}
              margin={{ top: 8, right: 8, bottom: 0, left: 8 }}
            >
              <XAxis
                dataKey="label"
                tick={{ fill: '#5c6773', fontSize: 10 }}
                minTickGap={40}
                stroke="#2a3140"
              />
              <YAxis
                domain={['auto', 'auto']}
                tick={{ fill: '#5c6773', fontSize: 10 }}
                width={64}
                stroke="#2a3140"
                tickFormatter={(v: number) => `$${Math.round(v)}`}
              />
              <Tooltip
                contentStyle={{
                  background: '#161b26',
                  border: '1px solid #2a3140',
                  borderRadius: 6,
                  fontSize: 12,
                }}
                labelStyle={{ color: '#8b949e' }}
                formatter={(v: number) => [fmtMoney(v), 'Value']}
              />
              <Line
                type="monotone"
                dataKey="value"
                stroke={stroke}
                strokeWidth={1.5}
                dot={false}
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>
    </section>
  );
}
