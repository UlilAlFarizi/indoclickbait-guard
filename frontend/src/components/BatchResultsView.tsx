import { Clock, Download, Layers } from 'lucide-react';
import { downloadBatchResultsCsv } from '../lib/csv';
import type { PredictBatchResponse } from '../types/api';
import { CountUp } from './CountUp';
import { getRiskVisualTone, RiskBadge } from './RiskBadge';

interface BatchResultsViewProps {
  batchResult: PredictBatchResponse;
}

export function BatchResultsView({ batchResult }: BatchResultsViewProps) {
  const { summary, items } = batchResult;

  return (
    <section
      aria-labelledby="batch-results-heading"
      className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs space-y-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-4">
        <div className="flex items-center gap-2">
          <Layers className="h-5 w-5 text-[#1E3A8A]" aria-hidden="true" />
          <div>
            <h2 id="batch-results-heading" className="text-sm font-bold text-slate-900">
              Laporan Audit Batch CSV ({summary.total_items} Judul)
            </h2>
            <p className="inline-flex items-center gap-1 text-xs text-slate-500 font-mono tabular-nums">
              <Clock className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Total waktu vektorisasi: {summary.total_inference_time_ms.toFixed(2)} ms</span>
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={() => downloadBatchResultsCsv(batchResult)}
          className="inline-flex items-center gap-1.5 rounded border border-slate-300 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-800 transition hover:bg-slate-100"
        >
          <Download className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Unduh Laporan CSV</span>
        </button>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="rounded border border-slate-200 bg-slate-50 p-3">
          <span className="text-[11px] font-semibold tracking-wider text-slate-500 uppercase">
            Total Diperiksa
          </span>
          <p className="mt-1 font-mono text-xl font-bold tabular-nums text-slate-900">
            <CountUp to={summary.total_items} decimals={0} />
          </p>
        </div>
        <div className="rounded border border-red-200 bg-red-50/60 p-3">
          <span className="text-[11px] font-semibold tracking-wider text-red-800 uppercase">
            Terindikasi Clickbait
          </span>
          <p className="mt-1 font-mono text-xl font-bold tabular-nums text-red-900">
            <CountUp to={summary.clickbait_count} decimals={0} />{' '}
            <span className="text-xs font-medium">
              (<CountUp to={summary.clickbait_ratio * 100} decimals={1} suffix="%" />)
            </span>
          </p>
        </div>
        <div className="rounded border border-emerald-200 bg-emerald-50/60 p-3">
          <span className="text-[11px] font-semibold tracking-wider text-emerald-800 uppercase">
            Judul Informatif
          </span>
          <p className="mt-1 font-mono text-xl font-bold tabular-nums text-emerald-900">
            <CountUp to={summary.non_clickbait_count} decimals={0} />
          </p>
        </div>
        <div className="rounded border border-slate-200 bg-slate-50 p-3">
          <span className="text-[11px] font-semibold tracking-wider text-slate-500 uppercase">
            Rerata Skor Meter
          </span>
          <p className="mt-1 font-mono text-xl font-bold tabular-nums text-slate-900">
            <CountUp to={summary.average_clickbait_score} decimals={2} suffix="%" />
          </p>
        </div>
      </div>

      <div className="overflow-x-auto rounded border border-slate-200">
        <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
          <thead className="bg-slate-50 text-[11px] font-bold tracking-wider text-slate-600 uppercase">
            <tr>
              <th scope="col" className="px-3 py-2.5 w-10">#</th>
              <th scope="col" className="px-3 py-2.5">Judul Berita &amp; Kata Pemicu</th>
              <th scope="col" className="px-3 py-2.5 w-36">Clickbait Meter</th>
              <th scope="col" className="px-3 py-2.5 w-40">Kategori Risiko</th>
              <th scope="col" className="px-3 py-2.5 w-28 text-right">Kemiripan Pola</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200 bg-white">
            {items.map((item, idx) => {
              const tone = getRiskVisualTone(item.risk_category);
              return (
                <tr
                  key={item.index}
                  className="animate-editorial-row hover:bg-slate-50/80"
                  style={{ animationDelay: `${Math.min(idx * 30, 360)}ms` }}
                >
                  <td className="px-3 py-3 font-mono tabular-nums text-slate-500 align-top">
                    {item.index + 1}
                  </td>
                  <td className="px-3 py-3 align-top space-y-1.5">
                    <p className="font-serif text-sm font-bold text-slate-900 leading-snug">
                      {item.title}
                    </p>
                    {item.trigger_words.length > 0 && (
                      <div className="flex flex-wrap gap-1">
                        {item.trigger_words.map((word) => (
                          <span
                            key={word}
                            className="rounded border border-amber-300 bg-amber-50 px-1.5 py-0.5 font-mono text-[11px] text-amber-950"
                          >
                            {word}
                          </span>
                        ))}
                      </div>
                    )}
                  </td>
                  <td className="px-3 py-3 align-top">
                    <span className="font-mono text-sm font-bold tabular-nums text-slate-900">
                      {item.clickbait_score.toFixed(2)}%
                    </span>
                    <div className="mt-1 h-1.5 w-full overflow-hidden rounded-xs bg-slate-100">
                      <div
                        className={`h-full ${tone.barClass}`}
                        style={{ width: `${Math.min(100, Math.max(0, item.clickbait_score))}%` }}
                      />
                    </div>
                  </td>
                  <td className="px-3 py-3 align-top">
                    <RiskBadge category={item.risk_category} size="sm" />
                  </td>
                  <td className="px-3 py-3 align-top text-right font-mono tabular-nums text-slate-700">
                    {item.pattern_similarity.toFixed(4)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}
