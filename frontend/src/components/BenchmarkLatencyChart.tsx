import type { BenchmarkStreamRow } from '../types/api';

export interface BenchmarkSeries {
  key: 'batch_mean_ms' | 'batch_p95_ms' | 'sequential_mean_ms' | 'cost_per_title_ms';
  label: string;
  color: string;
  dash?: string;
}

interface BenchmarkLatencyChartProps {
  title: string;
  rows: BenchmarkStreamRow[];
  series: BenchmarkSeries[];
  yLabel: string;
  decimals?: number;
}

const DOMAIN_SIZES = [1, 5, 10, 25, 50, 100];
const WIDTH = 560;
const HEIGHT = 250;
const PAD = { top: 18, right: 20, bottom: 38, left: 56 };
const Y_TICKS = 5;

export function BenchmarkLatencyChart({
  title,
  rows,
  series,
  yLabel,
  decimals = 2,
}: BenchmarkLatencyChartProps) {
  const plotWidth = WIDTH - PAD.left - PAD.right;
  const plotHeight = HEIGHT - PAD.top - PAD.bottom;

  const allValues = rows.flatMap((row) => series.map((s) => row[s.key]));
  const rawMax = Math.max(...allValues, 1);
  const yMin = 0;
  const yMax = rawMax * 1.12;

  const xForSize = (batchSize: number) => {
    const idx = DOMAIN_SIZES.indexOf(batchSize);
    const pos = idx >= 0 ? idx : 0;
    return PAD.left + (pos / (DOMAIN_SIZES.length - 1)) * plotWidth;
  };
  const yForVal = (val: number) => PAD.top + (1 - (val - yMin) / (yMax - yMin || 1)) * plotHeight;

  const yTicks = Array.from({ length: Y_TICKS }, (_, i) => yMin + ((yMax - yMin) * i) / (Y_TICKS - 1));
  const formatVal = (v: number) =>
    v.toLocaleString('id-ID', { minimumFractionDigits: decimals, maximumFractionDigits: decimals });

  return (
    <figure className="rounded border border-slate-300 bg-white p-3">
      <figcaption className="mb-2 flex flex-wrap items-center justify-between gap-2 text-xs">
        <span className="font-bold tracking-wide text-slate-800 uppercase">{title}</span>
        <span className="flex flex-wrap gap-3">
          {series.map((item) => (
            <span key={item.label} className="inline-flex items-center gap-1.5 text-slate-700">
              <svg width="20" height="8" aria-hidden="true">
                <line x1="0" y1="4" x2="20" y2="4" stroke={item.color} strokeWidth="2" strokeDasharray={item.dash} />
              </svg>
              {item.label}
            </span>
          ))}
        </span>
      </figcaption>
      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        className="h-auto w-full"
        role="img"
        aria-label={`${title} untuk ukuran batch N = ${rows.map((r) => r.batch_size).join(', ')}`}
      >
        {yTicks.map((tick) => (
          <g key={tick}>
            <line x1={PAD.left} x2={WIDTH - PAD.right} y1={yForVal(tick)} y2={yForVal(tick)} stroke="#E2E8F0" />
            <text x={PAD.left - 6} y={yForVal(tick) + 3} textAnchor="end" fontSize="10" fill="#475569">
              {formatVal(tick)}
            </text>
          </g>
        ))}
        {DOMAIN_SIZES.map((size) => (
          <text
            key={size}
            x={xForSize(size)}
            y={HEIGHT - PAD.bottom + 16}
            textAnchor="middle"
            fontSize="10"
            fill="#475569"
          >
            N={size}
          </text>
        ))}
        <text x={PAD.left + plotWidth / 2} y={HEIGHT - 4} textAnchor="middle" fontSize="10" fill="#334155">
          Batch Size (N)
        </text>
        <text
          transform={`translate(13 ${PAD.top + plotHeight / 2}) rotate(-90)`}
          textAnchor="middle"
          fontSize="10"
          fill="#334155"
        >
          {yLabel}
        </text>
        {series.map((item) => (
          <g key={item.label}>
            {rows.length > 1 ? (
              <polyline
                fill="none"
                stroke={item.color}
                strokeWidth="2"
                strokeDasharray={item.dash}
                strokeLinejoin="round"
                points={rows.map((r) => `${xForSize(r.batch_size)},${yForVal(r[item.key])}`).join(' ')}
              />
            ) : null}
            {rows.map((r) => (
              <circle
                key={`${item.label}-${r.batch_size}`}
                cx={xForSize(r.batch_size)}
                cy={yForVal(r[item.key])}
                r="3.5"
                fill={item.color}
                stroke="#FFFFFF"
                strokeWidth="1"
              />
            ))}
          </g>
        ))}
      </svg>
    </figure>
  );
}
