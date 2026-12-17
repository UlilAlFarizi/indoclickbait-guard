import { Gauge, Newspaper, Target } from 'lucide-react';
import { ms, pct } from '../lib/formatters';
import type { BenchmarkLatency, EvaluationReport, TemporalReport } from '../types/api';

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded border border-slate-200 bg-slate-50 px-3 py-2">
      <dt className="text-xs text-slate-600">{label}</dt>
      <dd className="text-lg font-bold text-slate-900 tabular-nums">{value}</dd>
    </div>
  );
}

export function MainModelMetrics({ report }: { report: EvaluationReport }) {
  const { oof_metrics: m, confusion_matrix: cm } = report;
  return (
    <div className="space-y-2">
      <h3 className="inline-flex items-center gap-2 text-sm font-bold text-slate-900">
        <Target className="h-4 w-4 text-[#1E3A8A]" aria-hidden="true" />
        Model all_agree &bull; Out-of-Fold CV ({report.evaluation_method}) &bull; {report.total_samples.toLocaleString('id-ID')} judul
      </h3>
      <dl className="grid grid-cols-2 gap-2 sm:grid-cols-5">
        <Stat label="Accuracy" value={pct(m.accuracy)} />
        <Stat label="Precision" value={pct(m.precision)} />
        <Stat label="Recall" value={pct(m.recall)} />
        <Stat label="F1-Score" value={pct(m.f1)} />
        <Stat label="ROC-AUC" value={pct(m.roc_auc)} />
      </dl>
      <p className="text-xs text-slate-600 tabular-nums">
        Confusion Matrix: TN {cm.tn.toLocaleString('id-ID')} &bull; False Positive (FP) {cm.fp.toLocaleString('id-ID')} &bull; False Negative (FN){' '}
        {cm.fn.toLocaleString('id-ID')} &bull; TP {cm.tp.toLocaleString('id-ID')}
      </p>
    </div>
  );
}

export function TemporalSummary({ report }: { report: TemporalReport }) {
  const m = report.metrics;
  return (
    <div className="space-y-2">
      <h3 className="inline-flex items-center gap-2 text-sm font-bold text-slate-900">
        <Newspaper className="h-4 w-4 text-[#1E3A8A]" aria-hidden="true" />
        Temporal Evaluation (Desember 2026) &bull; {report.total_samples} judul baru
      </h3>
      <dl className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        <Stat label="Accuracy" value={pct(m.accuracy)} />
        <Stat label="Precision" value={pct(m.precision)} />
        <Stat label="Recall" value={pct(m.recall)} />
        <Stat label="F1-Score" value={pct(m.f1)} />
      </dl>
    </div>
  );
}

export function BenchmarkSummary({ benchmark }: { benchmark: BenchmarkLatency }) {
  const allUnderSla = benchmark.summary.all_endpoints_under_500ms === true;
  return (
    <div className="space-y-2">
      <h3 className="inline-flex items-center gap-2 text-sm font-bold text-slate-900">
        <Gauge className="h-4 w-4 text-[#1E3A8A]" aria-hidden="true" />
        Benchmark Latency &bull; SLA &lt; {benchmark.sla_target_ms} ms
      </h3>
      <div className="overflow-x-auto rounded border border-slate-300 bg-white">
        <table className="w-full min-w-120 border-collapse text-right text-xs tabular-nums">
          <caption className="sr-only">Latency predict_batch menurut Batch Size</caption>
          <thead className="bg-slate-800 text-slate-100">
            <tr>
              {['Batch Size (N)', 'Mean Latency', 'P95 Latency', 'Cost / Title'].map((header) => (
                <th key={header} scope="col" className="px-3 py-2 font-semibold first:text-left">{header}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {benchmark.predict_batch_scalability.map((row) => (
              <tr key={row.batch_size} className="border-t border-slate-200 even:bg-slate-50">
                <th scope="row" className="px-3 py-1.5 text-left">{row.batch_size}</th>
                <td className="px-3 py-1.5">{ms(row.mean_ms)}</td>
                <td className="px-3 py-1.5">{ms(row.p95_ms)}</td>
                <td className="px-3 py-1.5">{ms(row.cost_per_title_ms, 4)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="text-xs text-slate-600">
        {benchmark.fastapi_endpoints.length} skenario REST API diuji &bull;{' '}
        {allUnderSla ? 'seluruhnya memenuhi SLA < 500 ms.' : 'terdapat endpoint yang melampaui SLA < 500 ms.'}
      </p>
    </div>
  );
}
