'use client';

import {
  Area,
  AreaChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { useMarketData } from '@/hooks/useMarketData';
import { PriceCell } from './PriceCell';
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
  const stroke = up ? '#26a269' : '#e5484d';

  return (
    <section
      className="panel flex min-h-0 flex-col"
      data-testid="main-chart"
      data-ticker={ticker ?? ''}
    >
      <div className="panel-header flex items-center justify-between">
        <div className="flex items-center gap-3">
          <span className="text-sm font-bold text-text-primary">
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
                className={`tnum text-xs ${up ? 'text-up' : 'text-down'}`}
              >
                {fmtPercent(tick.change_percent)}
              </span>
            </>
          )}
        </div>
        <span className="text-[10px] uppercase tracking-wider text-text-dim">
          Live · since page load
        </span>
      </div>

      <div className="min-h-0 flex-1 p-2">
        {data.length < 2 ? (
          <div className="flex h-full items-center justify-center text-sm text-text-dim">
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
                  <stop offset="0%" stopColor={stroke} stopOpacity={0.35} />
                  <stop offset="100%" stopColor={stroke} stopOpacity={0} />
                </linearGradient>
              </defs>
              <XAxis
                dataKey="label"
                tick={{ fill: '#5c6773', fontSize: 10 }}
                minTickGap={40}
                stroke="#2a3140"
              />
              <YAxis
                domain={['auto', 'auto']}
                tick={{ fill: '#5c6773', fontSize: 10 }}
                width={54}
                stroke="#2a3140"
                tickFormatter={(v: number) => v.toFixed(2)}
              />
              <Tooltip
                contentStyle={{
                  background: '#161b26',
                  border: '1px solid #2a3140',
                  borderRadius: 6,
                  fontSize: 12,
                }}
                labelStyle={{ color: '#8b949e' }}
                formatter={(v: number) => [`$${v.toFixed(2)}`, 'Price']}
              />
              <Area
                type="monotone"
                dataKey="price"
                stroke={stroke}
                strokeWidth={1.5}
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
