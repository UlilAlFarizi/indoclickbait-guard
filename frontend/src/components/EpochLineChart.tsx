import type { EpochMetrics } from '../types/api';

export interface EpochSeries {
  key: keyof EpochMetrics;
  label: string;
  color: string;
  dash?: string;
}

interface EpochLineChartProps {
  title: string;
  history: EpochMetrics[];
  series: EpochSeries[];
  bestEpoch: number;
  domainMaxEpoch?: number;
  yLabel: string;
  formatTick: (value: number) => string;
}

const WIDTH = 560;
const HEIGHT = 260;
const PAD = { top: 16, right: 16, bottom: 36, left: 52 };
const Y_TICKS = 5;

export function EpochLineChart({
  title,
  history,
  series,
  bestEpoch,
  domainMaxEpoch,
  yLabel,
  formatTick,
}: EpochLineChartProps) {
  const epochs = history.map((row) => row.epoch);
  const minEpoch = Math.min(...epochs);
  const maxEpoch = Math.max(...epochs, domainMaxEpoch ?? 0);
  const values = history.flatMap((row) => series.map((item) => row[item.key] as number));
  const rawMin = Math.min(...values);
  const rawMax = Math.max(...values);
  const margin = (rawMax - rawMin || Math.abs(rawMax) || 1) * 0.1;
  const yMin = rawMin - margin;
  const yMax = rawMax + margin;

  const plotWidth = WIDTH - PAD.left - PAD.right;
  const plotHeight = HEIGHT - PAD.top - PAD.bottom;
  const x = (epoch: number) =>
    PAD.left + (maxEpoch === minEpoch ? 0 : ((epoch - minEpoch) / (maxEpoch - minEpoch)) * plotWidth);
  const y = (value: number) => PAD.top + (1 - (value - yMin) / (yMax - yMin)) * plotHeight;

  const yTicks = Array.from({ length: Y_TICKS }, (_, i) => yMin + ((yMax - yMin) * i) / (Y_TICKS - 1));
  const xTicks = Array.from({ length: maxEpoch - minEpoch + 1 }, (_, i) => minEpoch + i).filter(
    (epoch) => epoch === minEpoch || epoch % 5 === 0 || epoch === maxEpoch,
  );
  const summary = series
    .map((item) => `${item.label} ${formatTick(history[history.length - 1][item.key] as number)}`)
    .join(', ');

  return (
    <figure className="rounded border border-slate-300 bg-white p-3">
      <figcaption className="mb-2 flex flex-wrap items-center justify-between gap-2 text-xs">
        <span className="font-bold tracking-wide text-slate-800 uppercase">{title}</span>
        <span className="flex flex-wrap gap-3">
          {series.map((item) => (
            <span key={item.label} className="inline-flex items-center gap-1.5 text-slate-700">
              <svg width="22" height="8" aria-hidden="true">
                <line x1="0" y1="4" x2="22" y2="4" stroke={item.color} strokeWidth="2" strokeDasharray={item.dash} />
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
        aria-label={`${title} untuk Epoch ${minEpoch} sampai ${maxEpoch}. Epoch terbaik ${bestEpoch}. Nilai akhir: ${summary}.`}
      >
        {yTicks.map((tick) => (
          <g key={tick}>
            <line x1={PAD.left} x2={WIDTH - PAD.right} y1={y(tick)} y2={y(tick)} stroke="#E2E8F0" />
            <text x={PAD.left - 6} y={y(tick) + 3} textAnchor="end" fontSize="10" fill="#475569">
              {formatTick(tick)}
            </text>
          </g>
        ))}
        {xTicks.map((epoch) => (
          <text key={epoch} x={x(epoch)} y={HEIGHT - PAD.bottom + 16} textAnchor="middle" fontSize="10" fill="#475569">
            {epoch}
          </text>
        ))}
        <text x={PAD.left + plotWidth / 2} y={HEIGHT - 4} textAnchor="middle" fontSize="10" fill="#334155">
          Epoch
        </text>
        <text
          transform={`translate(12 ${PAD.top + plotHeight / 2}) rotate(-90)`}
          textAnchor="middle"
          fontSize="10"
          fill="#334155"
        >
          {yLabel}
        </text>
        <line
          x1={x(bestEpoch)}
          x2={x(bestEpoch)}
          y1={PAD.top}
          y2={PAD.top + plotHeight}
          stroke="#B45309"
          strokeWidth="1"
          strokeDasharray="3 3"
        />
        {series.map((item) => (
          <polyline
            key={item.label}
            fill="none"
            stroke={item.color}
            strokeWidth="2"
            strokeDasharray={item.dash}
            strokeLinejoin="round"
            points={history.map((row) => `${x(row.epoch)},${y(row[item.key] as number)}`).join(' ')}
          />
        ))}
        {series.map((item) => {
          const best = history.find((row) => row.epoch === bestEpoch);
          return best ? (
            <circle key={item.label} cx={x(best.epoch)} cy={y(best[item.key] as number)} r="3.5" fill={item.color} stroke="#fff" />
          ) : null;
        })}
      </svg>
    </figure>
  );
}
