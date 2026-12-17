import { Star } from 'lucide-react';
import { pct } from '../lib/formatters';
import type { MetricsSummary } from '../types/api';

const SCENARIO_LABELS: Record<string, string> = {
  full_main: 'Seluruh data utama (full_main)',
  all_agree: 'Konsensus anotator (all_agree)',
};
const HEADERS = ['Machine Learning Model', 'Accuracy', 'Precision', 'Recall', 'F1-Score (± std)', 'CV Time (s)'];

export function AlgorithmComparisonTable({ summary }: { summary: MetricsSummary }) {
  return (
    <div className="space-y-4">
      {Object.entries(summary.scenarios).map(([scenario, data]) => (
        <div key={scenario} className="overflow-x-auto rounded border border-slate-300 bg-white">
          <table className="w-full min-w-160 border-collapse text-right text-xs tabular-nums">
            <caption className="bg-slate-100 px-3 py-2 text-left font-bold text-slate-800">
              {SCENARIO_LABELS[scenario] ?? scenario} &bull; {data.dataset_rows.toLocaleString('id-ID')} judul &bull; 5-Fold Out-of-Fold CV
            </caption>
            <thead className="bg-slate-800 text-slate-100">
              <tr>
                {HEADERS.map((header) => (
                  <th key={header} scope="col" className="px-3 py-2 font-semibold whitespace-nowrap first:text-left">
                    {header}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {Object.entries(data.models).map(([name, scores]) => {
                const isProduction = scenario === summary.production_scenario && name === summary.best_model;
                return (
                  <tr
                    key={name}
                    className={`border-t border-slate-200 ${isProduction ? 'bg-amber-50 font-bold text-amber-900' : 'text-slate-800'}`}
                  >
                    <th scope="row" className="px-3 py-1.5 text-left">
                      <span className="inline-flex items-center gap-1.5">
                        {name}
                        {isProduction ? (
                          <span className="inline-flex items-center gap-1 rounded border border-amber-400 bg-white px-1.5 py-0.5 text-[10px]">
                            <Star className="h-3 w-3" aria-hidden="true" />
                            Production
                          </span>
                        ) : null}
                      </span>
                    </th>
                    <td className="px-3 py-1.5">{pct(scores.accuracy_mean)}</td>
                    <td className="px-3 py-1.5">{pct(scores.precision_mean)}</td>
                    <td className="px-3 py-1.5">{pct(scores.recall_mean)}</td>
                    <td className="px-3 py-1.5">
                      {pct(scores.f1_mean)} (±{pct(scores.f1_std)})
                    </td>
                    <td className="px-3 py-1.5">{scores.cv_seconds.toLocaleString('id-ID')}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      ))}
    </div>
  );
}
