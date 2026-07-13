'use client';

import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { fmtMoney } from '@/lib/format';
import { IconPulse } from './ui/Icons';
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
  const stroke = up ? '#3ecf8e' : '#ff6b70';

  return (
    <section className="panel flex min-h-0 flex-col" data-testid="pnl-chart">
      <div className="panel-header">
        <IconPulse className="h-3.5 w-3.5 text-primary/80" />
        <span className="panel-title flex-1">Portfolio Value</span>
      </div>
      <div className="min-h-0 flex-1 p-2">
        {data.length < 2 ? (
          <div className="flex h-full flex-col items-center justify-center gap-2 text-sm text-text-dim">
            <IconPulse className="h-7 w-7 opacity-30" />
            Building history…
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart
              data={data}
              margin={{ top: 8, right: 8, bottom: 0, left: 8 }}
            >
              <defs>
                <linearGradient id="pnlFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor={stroke} stopOpacity={0.28} />
                  <stop offset="100%" stopColor={stroke} stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid
                stroke="#212836"
                strokeDasharray="2 4"
                vertical={false}
              />
              <XAxis
                dataKey="label"
                tick={{ fill: '#5c6773', fontSize: 10 }}
                minTickGap={40}
                stroke="#2a3140"
                tickLine={false}
              />
              <YAxis
                domain={['auto', 'auto']}
                tick={{ fill: '#5c6773', fontSize: 10 }}
                width={64}
                stroke="#2a3140"
                tickLine={false}
                tickFormatter={(v: number) => `$${Math.round(v)}`}
              />
              <Tooltip
                cursor={{ stroke: '#3a4356', strokeDasharray: '3 3' }}
                contentStyle={{
                  background: 'rgba(20, 26, 36, 0.92)',
                  border: '1px solid #2a3140',
                  borderRadius: 8,
                  fontSize: 12,
                  boxShadow: '0 12px 32px -12px rgba(0,0,0,0.8)',
                  backdropFilter: 'blur(6px)',
                }}
                labelStyle={{ color: '#8b949e' }}
                formatter={(v: number) => [fmtMoney(v), 'Value']}
              />
              <Area
                type="monotone"
                dataKey="value"
                stroke={stroke}
                strokeWidth={1.75}
                fill="url(#pnlFill)"
                dot={false}
                isAnimationActive={false}
              />
            </AreaChart>
          </ResponsiveContainer>
        )}
      </div>
    </section>
  );
}
