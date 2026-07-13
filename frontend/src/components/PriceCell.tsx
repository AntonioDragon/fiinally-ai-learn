'use client';

import { useEffect, useRef, useState } from 'react';
import { fmtPrice } from '@/lib/format';

interface Props {
  price: number | null | undefined;
  testId?: string;
  className?: string;
}

// Renders a price that briefly flashes green (up) / red (down) when it changes,
// fading over ~500ms via a Tailwind keyframe animation.
export function PriceCell({ price, testId, className = '' }: Props) {
  const prev = useRef<number | null | undefined>(price);
  const [flash, setFlash] = useState<'up' | 'down' | null>(null);

  useEffect(() => {
    const before = prev.current;
    if (
      typeof price === 'number' &&
      typeof before === 'number' &&
      price !== before
    ) {
      setFlash(price > before ? 'up' : 'down');
      const id = setTimeout(() => setFlash(null), 500);
      prev.current = price;
      return () => clearTimeout(id);
    }
    prev.current = price;
  }, [price]);

  const flashClass =
    flash === 'up'
      ? 'animate-flash-up text-up-soft'
      : flash === 'down'
        ? 'animate-flash-down text-down-soft'
        : '';

  return (
    <span
      data-testid={testId}
      data-flash={flash ?? 'none'}
      className={`tnum inline-block rounded px-1 transition-colors duration-500 ${flashClass} ${className}`}
    >
      {fmtPrice(price)}
    </span>
  );
}
