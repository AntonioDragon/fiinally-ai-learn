'use client';

import { useId, useMemo } from 'react';
import type { SparkPoint } from '@/types';

interface Props {
  data: SparkPoint[];
  width?: number;
  height?: number;
  color?: string;
}

// Lightweight inline SVG sparkline — cheap enough to render one per watchlist
// row on every tick without a charting lib. Colored by net direction over the
// accumulated window, with a soft gradient area fill for depth.
export function Sparkline({ data, width = 88, height = 26, color }: Props) {
  const gid = useId().replace(/:/g, '');
  const { line, area, stroke } = useMemo(() => {
    if (!data || data.length < 2) {
      return { line: '', area: '', stroke: color ?? '#8b949e' };
    }
    const prices = data.map((d) => d.price);
    const min = Math.min(...prices);
    const max = Math.max(...prices);
    const span = max - min || 1;
    const stepX = width / (data.length - 1);
    const pad = 3;
    const usableH = height - pad * 2;

    const pts = data.map((d, i) => {
      const x = i * stepX;
      const y = pad + usableH - ((d.price - min) / span) * usableH;
      return [x, y] as const;
    });

    const first = prices[0];
    const last = prices[prices.length - 1];
    const auto = last >= first ? '#3ecf8e' : '#ff6b70';
    const linePath = `M ${pts.map(([x, y]) => `${x.toFixed(2)},${y.toFixed(2)}`).join(' L ')}`;
    const areaPath = `${linePath} L ${(width).toFixed(2)},${height} L 0,${height} Z`;

    return { line: linePath, area: areaPath, stroke: color ?? auto };
  }, [data, width, height, color]);

  return (
    <svg
      width={width}
      height={height}
      viewBox={`0 0 ${width} ${height}`}
      role="img"
      aria-label="price sparkline"
      data-testid="sparkline"
    >
      {line ? (
        <>
          <defs>
            <linearGradient id={`spark-${gid}`} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={stroke} stopOpacity={0.28} />
              <stop offset="100%" stopColor={stroke} stopOpacity={0} />
            </linearGradient>
          </defs>
          <path d={area} fill={`url(#spark-${gid})`} stroke="none" />
          <path
            d={line}
            fill="none"
            stroke={stroke}
            strokeWidth={1.4}
            strokeLinejoin="round"
            strokeLinecap="round"
          />
        </>
      ) : (
        <line
          x1={0}
          y1={height / 2}
          x2={width}
          y2={height / 2}
          stroke="#2a3140"
          strokeWidth={1}
          strokeDasharray="2 3"
        />
      )}
    </svg>
  );
}
