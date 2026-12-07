import { Gauge } from 'lucide-react';
import type { PredictionLabel, RiskCategory } from '../types/api';
import { getRiskVisualTone } from './RiskBadge';

interface ClickbaitMeterProps {
  score: number;
  riskCategory: RiskCategory;
  label: PredictionLabel;
}

export function ClickbaitMeter({ score, riskCategory, label }: ClickbaitMeterProps) {
  const clamped = Math.min(100, Math.max(0, score));
  const tone = getRiskVisualTone(riskCategory);
  const formattedScore = clamped.toLocaleString('id-ID', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });

  return (
    <div className="rounded-lg border border-slate-200 bg-slate-50/80 p-4">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <div className="flex items-center gap-2">
          <Gauge className="h-4 w-4 text-slate-700" aria-hidden="true" />
          <span className="text-xs font-bold tracking-wider text-slate-700 uppercase">
            Clickbait Meter
          </span>
        </div>
        <div className="flex items-baseline gap-2">
          <span
            className={`font-mono text-2xl font-bold tabular-nums sm:text-3xl ${tone.scoreTextClass}`}
          >
            {formattedScore}%
          </span>
          <span className="rounded bg-slate-200/80 px-2 py-0.5 font-mono text-xs font-medium text-slate-800">
            {label === 'clickbait' ? 'CLICKBAIT' : 'NON-CLICKBAIT'}
          </span>
        </div>
      </div>

      <div className="mt-3">
        <div
          role="meter"
          aria-label="Clickbait Meter"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={Number(clamped.toFixed(2))}
          aria-valuetext={`${formattedScore} persen — ${riskCategory}`}
          className="relative h-3.5 w-full overflow-hidden rounded-sm border border-slate-300 bg-white"
        >
          <div
            className={`h-full transition-all duration-300 ease-out ${tone.barClass}`}
            style={{ width: `${clamped}%` }}
          />
          <div
            className="pointer-events-none absolute inset-y-0 left-1/2 border-l border-dashed border-slate-500/70"
            aria-hidden="true"
          />
          <div
            className="pointer-events-none absolute inset-y-0 left-3/4 border-l border-dashed border-slate-700/70"
            aria-hidden="true"
          />
        </div>

        <div className="mt-1.5 grid grid-cols-4 font-mono text-[11px] tabular-nums text-slate-600">
          <span>0% Informatif</span>
          <span className="text-center col-span-2">50% Ambang Clickbait Ringan</span>
          <span className="text-right">75%+ Tinggi</span>
        </div>
      </div>
    </div>
  );
}
