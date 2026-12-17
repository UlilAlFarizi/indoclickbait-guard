import { AlertTriangle, CheckCircle2 } from 'lucide-react';
import { ms } from '../lib/formatters';
import type { BenchmarkStreamRow } from '../types/api';

const HEADERS = [
  'Batch Size (N)',
  'Batch Mean',
  'Batch P95',
  'Sequential Mean',
  'Cost / Title',
  'Throughput',
  'Speedup',
  'SLA < 500 ms',
];

export function BenchmarkScalabilityTable({ rows }: { rows: BenchmarkStreamRow[] }) {
  return (
    <div className="overflow-x-auto rounded border border-slate-300 bg-white">
      <table className="w-full min-w-190 border-collapse text-right text-xs tabular-nums">
        <caption className="sr-only">
          Perbandingan Latency Vectorized Batch terhadap Sequential Loop pada N = 1 hingga 100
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
          {rows.map((row) => (
            <tr key={row.batch_size} className="animate-editorial-row border-t border-slate-200 even:bg-slate-50">
              <th scope="row" className="px-3 py-1.5 text-left font-bold text-slate-900">
                N = {row.batch_size}
              </th>
              <td className="px-3 py-1.5">{ms(row.batch_mean_ms, 3)}</td>
              <td className="px-3 py-1.5">{ms(row.batch_p95_ms, 3)}</td>
              <td className="px-3 py-1.5 text-amber-900">{ms(row.sequential_mean_ms, 3)}</td>
              <td className="px-3 py-1.5">{ms(row.cost_per_title_ms, 4)}</td>
              <td className="px-3 py-1.5">
                {row.throughput_titles_per_sec.toLocaleString('id-ID', {
                  minimumFractionDigits: 1,
                  maximumFractionDigits: 1,
                })}{' '}
                titles/s
              </td>
              <td className="px-3 py-1.5 font-bold text-[#1E3A8A]">
                {row.vectorization_speedup.toLocaleString('id-ID', {
                  minimumFractionDigits: 2,
                  maximumFractionDigits: 2,
                })}
                x
              </td>
              <td className="px-3 py-1.5">
                {row.within_sla ? (
                  <span className="inline-flex items-center gap-1 rounded border border-emerald-300 bg-emerald-50 px-2 py-0.5 text-[11px] font-semibold text-emerald-900">
                    <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                    PASS
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 rounded border border-red-300 bg-red-50 px-2 py-0.5 text-[11px] font-semibold text-red-900">
                    <AlertTriangle className="h-3 w-3" aria-hidden="true" />
                    OVER
                  </span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
