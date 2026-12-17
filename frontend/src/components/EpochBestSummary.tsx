import { Timer, Trophy } from 'lucide-react';
import type { EpochMetrics } from '../types/api';

interface EpochBestSummaryProps {
  row: EpochMetrics;
  total: number;
  caption: string;
  live?: boolean;
}

const pct = (value: number) => `${(value * 100).toFixed(2).replace('.', ',')}%`;

export function EpochBestSummary({ row, total, caption, live = false }: EpochBestSummaryProps) {
  const items: [string, string][] = [
    ['Val F1-Score', pct(row.val_f1)],
    ['Val Accuracy', pct(row.val_accuracy)],
    ['Val Precision', pct(row.val_precision)],
    ['Val Recall', pct(row.val_recall)],
    ['Val Loss (Log-Loss)', row.val_loss.toFixed(4).replace('.', ',')],
  ];
  return (
    <section aria-label="Ringkasan Best Epoch" className="rounded border border-amber-300 bg-amber-50 p-4">
      <h3 className="mb-3 inline-flex items-center gap-2 text-sm font-bold text-amber-900">
        <Trophy className="h-4 w-4" aria-hidden="true" />
        {live ? 'Best Epoch (Live)' : 'Best Epoch'}: {row.epoch} / {total}
      </h3>
      <dl className="grid grid-cols-2 gap-3 text-xs sm:grid-cols-5">
        {items.map(([label, value]) => (
          <div key={label}>
            <dt className="text-slate-600">{label}</dt>
            <dd className="text-lg font-bold text-slate-900 tabular-nums">{value}</dd>
          </div>
        ))}
      </dl>
      <p className="mt-3 inline-flex items-center gap-1.5 text-xs text-slate-600">
        <Timer className="h-3.5 w-3.5" aria-hidden="true" />
        {caption}
      </p>
    </section>
  );
}
