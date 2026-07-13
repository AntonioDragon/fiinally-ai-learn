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
import { useMarketData } from '@/hooks/useMarketData';
import { PriceCell } from './PriceCell';
import { IconChart } from './ui/Icons';
import { fmtPercent } from '@/lib/format';

interface Props {
  ticker: string | null;
}

// Larger chart for the selected ticker, built from the frontend-accumulated
// SSE series (same source as the sparklines). No historical fetch needed.
export function MainChart({ ticker }: Props) {
  const { prices, sparklines } = useMarketData();

  const tick = ticker ? prices[ticker] : undefined;
  const series = (ticker ? sparklines[ticker] : []) ?? [];
  const data = series.map((p) => ({
    t: p.t,
    price: p.price,
    label: new Date(p.t).toLocaleTimeString('en-US', {
      hour12: false,
      minute: '2-digit',
      second: '2-digit',
    }),
  }));

  const up = (tick?.change ?? 0) >= 0;
  const stroke = up ? '#3ecf8e' : '#ff6b70';

  return (
    <section
      className="panel flex min-h-0 flex-col"
      data-testid="main-chart"
      data-ticker={ticker ?? ''}
    >
      <div className="panel-header">
        <IconChart className="h-3.5 w-3.5 text-accent/80" />
        <div className="flex flex-1 items-center gap-3">
          <span className="text-sm font-bold tracking-wide text-text-primary">
            {ticker ?? 'Select a ticker'}
          </span>
          {tick && (
            <>
              <PriceCell
                price={tick.price}
                testId="main-chart-price"
                className="text-base font-semibold"
              />
              <span
                className={`tnum rounded px-1.5 py-0.5 text-2xs font-medium ${
                  up ? 'bg-up/10 text-up-soft' : 'bg-down/10 text-down-soft'
                }`}
              >
                {fmtPercent(tick.change_percent)}
              </span>
            </>
          )}
        </div>
        <span className="chip normal-case tracking-normal">
          Live · since page load
        </span>
      </div>

      <div className="min-h-0 flex-1 p-2">
        {data.length < 2 ? (
          <div className="flex h-full flex-col items-center justify-center gap-2 text-sm text-text-dim">
            <IconChart className="h-7 w-7 opacity-30" />
            {ticker
              ? 'Accumulating price data…'
              : 'Click a watchlist row to view its chart.'}
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart
              data={data}
              margin={{ top: 8, right: 8, bottom: 0, left: 8 }}
            >
              <defs>
                <linearGradient id="chartFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor={stroke} stopOpacity={0.32} />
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
                width={54}
                stroke="#2a3140"
                tickLine={false}
                tickFormatter={(v: number) => v.toFixed(2)}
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
                formatter={(v: number) => [`$${v.toFixed(2)}`, 'Price']}
              />
              <Area
                type="monotone"
                dataKey="price"
                stroke={stroke}
                strokeWidth={1.75}
                fill="url(#chartFill)"
                isAnimationActive={false}
                dot={false}
              />
            </AreaChart>
          </ResponsiveContainer>
        )}
      </div>
    </section>
  );
}
