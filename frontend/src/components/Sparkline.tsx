'use client';

import { useMemo } from 'react';
import type { SparkPoint } from '@/types';

interface Props {
  data: SparkPoint[];
  width?: number;
  height?: number;
  color?: string;
}

// Lightweight inline SVG sparkline — cheap enough to render one per watchlist
// row on every tick without a charting lib. Colored by net direction over the
// accumulated window.
export function Sparkline({ data, width = 84, height = 24, color }: Props) {
  const { path, stroke } = useMemo(() => {
    if (!data || data.length < 2) {
      return { path: '', stroke: color ?? '#8b949e' };
    }
    const prices = data.map((d) => d.price);
    const min = Math.min(...prices);
    const max = Math.max(...prices);
    const span = max - min || 1;
    const stepX = width / (data.length - 1);
    const pad = 2;
    const usableH = height - pad * 2;

    const points = data.map((d, i) => {
      const x = i * stepX;
      const y = pad + usableH - ((d.price - min) / span) * usableH;
      return `${x.toFixed(2)},${y.toFixed(2)}`;
    });

    const first = prices[0];
    const last = prices[prices.length - 1];
    const auto = last >= first ? '#26a269' : '#e5484d';

    return {
      path: `M ${points.join(' L ')}`,
      stroke: color ?? auto,
    };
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
      {path ? (
        <path
          d={path}
          fill="none"
          stroke={stroke}
          strokeWidth={1.25}
          strokeLinejoin="round"
          strokeLinecap="round"
        />
      ) : (
        <line
          x1={0}
          y1={height / 2}
          x2={width}
          y2={height / 2}
          stroke="#2a3140"
          strokeWidth={1}
          strokeDasharray="2 2"
        />
      )}
    </svg>
  );
}
