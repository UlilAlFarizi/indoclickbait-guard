import { AlertCircle, Info, LoaderCircle, RefreshCw } from 'lucide-react';
import { useCallback, useEffect, useState, type ReactNode } from 'react';
import { fetchEvaluationSummary } from '../lib/api';
import type { EvaluationSummaryResponse } from '../types/api';
import { AlgorithmComparisonTable } from './AlgorithmComparisonTable';
import { ConfusionMatrixImage } from './ConfusionMatrixImage';
import { BenchmarkSummary, MainModelMetrics, TemporalSummary } from './EvaluationSummaries';
import { MisclassifiedTable } from './MisclassifiedTable';

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section aria-label={title} className="space-y-3">
      <h3 className="border-b border-slate-300 pb-1 font-serif text-base font-bold text-slate-900">{title}</h3>
      {children}
    </section>
  );
}

export function MetricsErrorTab() {
  const [data, setData] = useState<EvaluationSummaryResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const load = useCallback((signal?: AbortSignal) => {
    setLoading(true);
    setError(null);
    fetchEvaluationSummary(signal)
      .then(setData)
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === 'AbortError') return;
        setError(err instanceof Error ? err.message : 'Ringkasan evaluasi gagal dimuat.');
      })
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal);
    return () => controller.abort();
  }, [load]);

  const notes = data ? Object.values(data.unavailable) : [];

  return (
    <div className="space-y-6" aria-busy={loading}>
      {loading ? (
        <p className="inline-flex items-center gap-2 text-sm text-slate-700" role="status">
          <LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" />
          Memuat ringkasan evaluasi...
        </p>
      ) : null}

      {error ? (
        <div className="space-y-3 rounded border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900" role="alert">
          <p className="flex items-start gap-2">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
            <span>{error}</span>
          </p>
          <button
            type="button"
            onClick={() => load()}
            className="inline-flex items-center gap-1.5 rounded border border-amber-400 bg-white px-2.5 py-1 text-xs font-semibold hover:bg-amber-100"
          >
            <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
            Coba lagi
          </button>
        </div>
      ) : null}

      {notes.length > 0 ? (
        <ul className="space-y-1 rounded border border-slate-300 bg-white p-3 text-xs text-slate-700">
          {notes.map((note) => (
            <li key={note} className="flex items-start gap-2">
              <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#1E3A8A]" aria-hidden="true" />
              {note}
            </li>
          ))}
        </ul>
      ) : null}

      {data?.metrics_summary ? (
        <Section title="Machine Learning Model Comparison">
          <AlgorithmComparisonTable summary={data.metrics_summary} />
        </Section>
      ) : null}

      {data?.evaluation_report ? (
        <Section title="Out-of-Fold CV Metrics (Production Model)">
          <MainModelMetrics report={data.evaluation_report} />
        </Section>
      ) : null}

      {data?.confusion_matrix_url ? (
        <Section title="Confusion Matrix">
          <ConfusionMatrixImage />
        </Section>
      ) : null}

      {data?.misclassified_samples ? (
        <Section title="Error Analysis: False Positive (FP) & False Negative (FN)">
          <MisclassifiedTable samples={data.misclassified_samples} />
        </Section>
      ) : null}

      {data?.temporal_2026 ? (
        <Section title="Temporal Generalization">
          <TemporalSummary report={data.temporal_2026} />
        </Section>
      ) : null}

      {data?.benchmark_latency ? (
        <Section title="REST API Latency & Scalability (SLA < 500 ms)">
          <BenchmarkSummary benchmark={data.benchmark_latency} />
        </Section>
      ) : null}
    </div>
  );
}
