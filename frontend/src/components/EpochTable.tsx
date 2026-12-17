import { Trophy } from 'lucide-react';
import type { EpochMetrics } from '../types/api';

interface EpochTableProps {
  history: EpochMetrics[];
  bestEpoch: number;
}

const percent = (value: number) =>
  `${(value * 100).toLocaleString('id-ID', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}%`;
const decimal = (value: number) =>
  value.toLocaleString('id-ID', { minimumFractionDigits: 4, maximumFractionDigits: 4 });
const millis = (value: number) =>
  value.toLocaleString('id-ID', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

const HEADERS = [
  'Epoch',
  'Train Loss',
  'Val Loss',
  'Train Accuracy',
  'Val Accuracy',
  'Val Precision',
  'Val Recall',
  'Val F1-Score',
  'Latency (ms)',
];

export function EpochTable({ history, bestEpoch }: EpochTableProps) {
  return (
    <div className="max-h-96 overflow-auto rounded border border-slate-300 bg-white">
      <table className="w-full min-w-200 border-collapse text-right text-xs tabular-nums">
        <caption className="sr-only">Detail metrik pelatihan dan validasi per Epoch</caption>
        <thead className="sticky top-0 bg-slate-800 text-slate-100">
          <tr>
            {HEADERS.map((header) => (
              <th key={header} scope="col" className="px-3 py-2 font-semibold whitespace-nowrap first:text-left">
                {header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {history.map((row) => {
            const isBest = row.epoch === bestEpoch;
            return (
              <tr
                key={row.epoch}
                className={`border-t border-slate-200 ${isBest ? 'bg-amber-50 font-bold text-amber-900' : 'text-slate-800 even:bg-slate-50'}`}
              >
                <th scope="row" className="px-3 py-1.5 text-left">
                  <span className="inline-flex items-center gap-1.5">
                    {row.epoch}
                    {isBest ? <Trophy className="h-3.5 w-3.5 text-amber-600" aria-label="Epoch terbaik" /> : null}
                  </span>
                </th>
                <td className="px-3 py-1.5">{decimal(row.train_loss)}</td>
                <td className="px-3 py-1.5">{decimal(row.val_loss)}</td>
                <td className="px-3 py-1.5">{percent(row.train_accuracy)}</td>
                <td className="px-3 py-1.5">{percent(row.val_accuracy)}</td>
                <td className="px-3 py-1.5">{percent(row.val_precision)}</td>
                <td className="px-3 py-1.5">{percent(row.val_recall)}</td>
                <td className="px-3 py-1.5">{percent(row.val_f1)}</td>
                <td className="px-3 py-1.5">{millis(row.epoch_time_ms)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
