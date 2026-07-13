'use client';

import { ResponsiveContainer, Treemap } from 'recharts';
import { useMarketData } from '@/hooks/useMarketData';
import { fmtPercent } from '@/lib/format';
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
      const live = prices[pos.ticker]?.price ?? pos.current_price ?? pos.avg_cost;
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
      <div className="panel-header">Portfolio Heatmap</div>
      <div className="min-h-0 flex-1 p-1">
        {nodes.length === 0 ? (
          <div className="flex h-full items-center justify-center text-sm text-text-dim">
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

  const color = pnlToColor(pnlPercent);
  const showLabel = width > 44 && height > 24;

  return (
    <g data-testid={name ? `heatmap-cell-${name}` : undefined}>
      <rect
        x={x}
        y={y}
        width={width}
        height={height}
        style={{ fill: color, stroke: '#0d1117', strokeWidth: 2 }}
      />
      {showLabel && name && (
        <>
          <text
            x={x + 6}
            y={y + 16}
            fill="#ffffff"
            fontSize={12}
            fontWeight={700}
          >
            {name}
          </text>
          <text x={x + 6} y={y + 31} fill="#e6edf3" fontSize={10}>
            {fmtPercent(pnlPercent)}
          </text>
        </>
      )}
    </g>
  );
}

// Map P&L% to a green/red shade; intensity scales with magnitude (capped ±10%).
function pnlToColor(pnl: number): string {
  const mag = Math.min(Math.abs(pnl) / 10, 1);
  const alpha = 0.25 + mag * 0.6;
  if (pnl >= 0) return `rgba(38, 162, 105, ${alpha.toFixed(2)})`;
  return `rgba(229, 72, 77, ${alpha.toFixed(2)})`;
}
