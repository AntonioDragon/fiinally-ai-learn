'use client';

import { ResponsiveContainer, Treemap } from 'recharts';
import { useMarketData } from '@/hooks/useMarketData';
import { fmtPercent } from '@/lib/format';
import { IconGrid } from './ui/Icons';
import type { Portfolio } from '@/types';

interface Props {
  portfolio: Portfolio | null;
}

interface Node {
  name: string;
  size: number;
  pnlPercent: number;
}

// Treemap of positions: rectangle area = portfolio weight (live market value),
// color intensity = unrealized P&L % (green profit / red loss). Uses live SSE
// prices so the heatmap breathes with the market.
export function PortfolioHeatmap({ portfolio }: Props) {
  const { prices } = useMarketData();

  const nodes: Node[] = (portfolio?.positions ?? [])
    .map((pos) => {
      const live =
        prices[pos.ticker]?.price ?? pos.current_price ?? pos.avg_cost;
      const marketValue = live * pos.quantity;
      const pnlPercent =
        pos.avg_cost > 0 ? ((live - pos.avg_cost) / pos.avg_cost) * 100 : 0;
      return { name: pos.ticker, size: Math.max(marketValue, 0.01), pnlPercent };
    })
    .filter((n) => n.size > 0);

  return (
    <section
      className="panel flex min-h-0 flex-col"
      data-testid="portfolio-heatmap"
    >
      <div className="panel-header">
        <IconGrid className="h-3.5 w-3.5 text-secondary-soft" />
        <span className="panel-title flex-1">Portfolio Heatmap</span>
      </div>
      <div className="min-h-0 flex-1 p-1.5">
        {nodes.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center gap-2 text-sm text-text-dim">
            <IconGrid className="h-7 w-7 opacity-30" />
            No positions yet.
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <Treemap
              data={nodes}
              dataKey="size"
              nameKey="name"
              isAnimationActive={false}
              content={<HeatCell />}
            />
          </ResponsiveContainer>
        )}
      </div>
    </section>
  );
}

// Custom cell so we can color by P&L and label with ticker + %.
function HeatCell(props: Record<string, unknown>) {
  const x = props.x as number;
  const y = props.y as number;
  const width = props.width as number;
  const height = props.height as number;
  const name = props.name as string | undefined;
  const pnlPercent = (props.pnlPercent as number) ?? 0;

  const { fill, stroke, glow } = pnlToColor(pnlPercent);
  const showLabel = width > 44 && height > 24;
  const inset = 1.5;

  return (
    <g data-testid={name ? `heatmap-cell-${name}` : undefined}>
      <rect
        x={x + inset}
        y={y + inset}
        width={Math.max(width - inset * 2, 0)}
        height={Math.max(height - inset * 2, 0)}
        rx={4}
        style={{ fill, stroke, strokeWidth: 1 }}
      />
      {showLabel && name && (
        <>
          <text
            x={x + 8}
            y={y + 17}
            fill="#ffffff"
            fontSize={12}
            fontWeight={700}
            style={{ letterSpacing: '0.02em' }}
          >
            {name}
          </text>
          <text
            x={x + 8}
            y={y + 32}
            fill={glow}
            fontSize={10}
            fontWeight={600}
          >
            {fmtPercent(pnlPercent)}
          </text>
        </>
      )}
    </g>
  );
}

// Map P&L% to a green/red shade; intensity scales with magnitude (capped ±10%).
function pnlToColor(pnl: number): {
  fill: string;
  stroke: string;
  glow: string;
} {
  const mag = Math.min(Math.abs(pnl) / 10, 1);
  const alpha = 0.22 + mag * 0.55;
  if (pnl >= 0) {
    return {
      fill: `rgba(38, 162, 105, ${alpha.toFixed(2)})`,
      stroke: 'rgba(62, 207, 142, 0.5)',
      glow: '#8ff0c2',
    };
  }
  return {
    fill: `rgba(229, 72, 77, ${alpha.toFixed(2)})`,
    stroke: 'rgba(255, 107, 112, 0.5)',
    glow: '#ffb3b5',
  };
}
