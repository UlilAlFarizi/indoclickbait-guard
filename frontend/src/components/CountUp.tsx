import { useEffect, useRef, useState } from 'react';

interface CountUpProps {
  to: number;
  from?: number;
  durationMs?: number;
  decimals?: number;
  locale?: 'id-ID' | 'dot';
  prefix?: string;
  suffix?: string;
  className?: string;
}

function prefersReducedMotion(): boolean {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
    return false;
  }
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

function formatNumber(value: number, decimals: number, locale: 'id-ID' | 'dot'): string {
  const safeValue = Number.isFinite(value) ? value : 0;
  if (locale === 'dot') {
    return safeValue.toFixed(decimals);
  }
  return safeValue.toLocaleString('id-ID', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
}

export function CountUp({
  to,
  from = 0,
  durationMs = 650,
  decimals = 0,
  locale = 'id-ID',
  prefix = '',
  suffix = '',
  className = '',
}: CountUpProps) {
  const [displayValue, setDisplayValue] = useState<number>(() =>
    prefersReducedMotion() ? to : from,
  );
  const currentRef = useRef<number>(prefersReducedMotion() ? to : from);

  useEffect(() => {
    if (prefersReducedMotion() || durationMs <= 0) {
      currentRef.current = to;
      setDisplayValue(to);
      return;
    }

    const startValue = currentRef.current;
    const delta = to - startValue;
    if (Math.abs(delta) < 1e-9) {
      setDisplayValue(to);
      return;
    }

    let frameId = 0;
    let startTime: number | null = null;

    const step = (timestamp: number) => {
      if (startTime === null) {
        startTime = timestamp;
      }
      const elapsed = timestamp - startTime;
      const progress = Math.min(1, elapsed / durationMs);
      const eased = 1 - Math.pow(1 - progress, 3);
      const nextVal = startValue + delta * eased;

      currentRef.current = nextVal;
      setDisplayValue(nextVal);

      if (progress < 1) {
        frameId = window.requestAnimationFrame(step);
      } else {
        currentRef.current = to;
        setDisplayValue(to);
      }
    };

    frameId = window.requestAnimationFrame(step);
    return () => window.cancelAnimationFrame(frameId);
  }, [to, durationMs]);

  return (
    <span className={`tabular-nums ${className}`.trim()}>
      {prefix}
      {formatNumber(displayValue, decimals, locale)}
      {suffix}
    </span>
  );
}
