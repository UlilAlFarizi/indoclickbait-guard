import { AlertCircle, CheckCircle2, Cpu, Database, Gauge, LoaderCircle, Play, Square, Zap } from 'lucide-react';
import { useEffect, useState } from 'react';
import { ms } from '../lib/formatters';
import { useLiveBenchmark } from '../lib/useLiveBenchmark';
import { BenchmarkLatencyChart, type BenchmarkSeries } from './BenchmarkLatencyChart';
import { BenchmarkScalabilityTable } from './BenchmarkScalabilityTable';

const LATENCY_SERIES: BenchmarkSeries[] = [
  { key: 'batch_mean_ms', label: 'Vectorized Batch Mean', color: '#1E3A8A' },
  { key: 'batch_p95_ms', label: 'Vectorized Batch P95', color: '#047857', dash: '3 3' },
  { key: 'sequential_mean_ms', label: 'Sequential Loop Mean', color: '#B45309', dash: '6 3' },
];

const COST_SERIES: BenchmarkSeries[] = [
  { key: 'cost_per_title_ms', label: 'Cost per Title (ms)', color: '#1E3A8A' },
];

export function AlgorithmAnalysisTab() {
  const bench = useLiveBenchmark();
  const [iterations, setIterations] = useState(5);
  const { loadSaved } = bench;

  useEffect(() => {
    loadSaved();
  }, [loadSaved]);

  const maxSpeedup =
    bench.doneInfo?.max_speedup ?? Math.max(...bench.rows.map((r) => r.vectorization_speedup), 0);
  const peakThroughput = Math.max(...bench.rows.map((r) => r.throughput_titles_per_sec), 0);
  const batch100Mean =
    bench.doneInfo?.batch_100_mean_ms ?? bench.rows.find((r) => r.batch_size === 100)?.batch_mean_ms ?? null;
  const allWithinSla = bench.rows.length > 0 && bench.rows.every((r) => r.within_sla);
  const btn =
    'inline-flex items-center gap-1.5 rounded border px-3 py-1.5 text-xs font-semibold transition disabled:cursor-not-allowed disabled:opacity-50';

  const bigOCards = [
    { title: 'Preprocessing', formula: bench.complexity.preprocessing, note: 'Ekstraksi Lexical Features + Stemming (PySastrawi)' },
    { title: 'TF-IDF', formula: bench.complexity.tfidf_transform, note: 'Transformasi Word N-Gram (1-2) & Char N-Gram (3-5)' },
    { title: 'Linear Classifier', formula: bench.complexity.linear_classifier, note: 'Dot-product bobot sparse Logistic Regression' },
    { title: 'Pattern Memory Cosine', formula: bench.complexity.pattern_memory_cosine, note: 'Cosine Similarity terhadap matriks pola clickbait' },
  ];

  return (
    <div className="space-y-5">
      <section aria-label="Rumus Big-O Complexity" className="space-y-2">
        <h3 className="inline-flex items-center gap-2 text-sm font-bold text-slate-900">
          <Cpu className="h-4 w-4 text-[#1E3A8A]" aria-hidden="true" />
          Big-O Complexity Pipeline Inferensi
        </h3>
        <dl className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
          {bigOCards.map((card) => (
            <div key={card.title} className="rounded border border-slate-300 bg-white p-3">
              <dt className="text-xs font-semibold text-slate-600">{card.title}</dt>
              <dd className="mt-1 text-base font-bold text-[#1E3A8A]">{card.formula}</dd>
              <p className="mt-1 font-sans text-[11px] leading-snug text-slate-600">{card.note}</p>
            </div>
          ))}
        </dl>
      </section>

      <section aria-label="Kontrol Live Benchmark" className="space-y-3 rounded border border-slate-300 bg-white p-4">
        <div className="flex flex-wrap items-end gap-3">
          <label className="space-y-1 text-xs font-semibold text-slate-700">
            <span className="block">Iterations (3&ndash;20)</span>
            <input
              type="number"
              min={3}
              max={20}
              value={iterations}
              disabled={bench.busy}
              onChange={(e) => setIterations(Number(e.target.value))}
              className="w-24 rounded border border-slate-300 px-2 py-1.5 text-sm tabular-nums disabled:bg-slate-100"
            />
          </label>
          <button
            type="button"
            disabled={bench.busy}
            onClick={() => bench.start(iterations)}
            className={`${btn} border-[#0F172A] bg-[#0F172A] text-white hover:bg-[#1E3A8A]`}
          >
            {bench.busy ? <LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" /> : <Play className="h-4 w-4" aria-hidden="true" />}
            Mulai Live Benchmark
          </button>
          <button
            type="button"
            disabled={!bench.busy}
            onClick={bench.stop}
            className={`${btn} border-red-300 bg-white text-red-900 hover:bg-red-50`}
          >
            <Square className="h-4 w-4" aria-hidden="true" />
            Stop
          </button>
          <button
            type="button"
            disabled={bench.busy}
            onClick={bench.loadSaved}
            className={`${btn} border-slate-300 bg-white text-slate-800 hover:bg-slate-100`}
          >
            <Database className="h-4 w-4" aria-hidden="true" />
            Load Saved Benchmark
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 text-xs">
          <span className="rounded border border-slate-300 bg-slate-50 px-2 py-0.5 font-semibold text-slate-700">
            {bench.source === 'live' ? `SSE Streaming (${bench.rows.length}/6 ukuran N)` : 'Sumber: Saved Benchmark Report'}
          </span>
          {bench.rows.length > 0 ? (
            <span
              className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 font-semibold ${
                allWithinSla
                  ? 'border-emerald-300 bg-emerald-50 text-emerald-900'
                  : 'border-amber-300 bg-amber-50 text-amber-900'
              }`}
            >
              <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
              SLA &lt; {bench.slaTargetMs} ms: {allWithinSla ? 'PASS' : 'PERIKSA'}
            </span>
          ) : null}
        </div>
      </section>

      {bench.message ? (
        <p className="flex items-start gap-2 rounded border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900" role="alert">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{bench.message}</span>
        </p>
      ) : null}

      {bench.rows.length > 0 ? (
        <>
          <dl className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div className="rounded border border-slate-300 bg-white p-3.5">
              <dt className="inline-flex items-center gap-1.5 text-xs text-slate-600">
                <Zap className="h-3.5 w-3.5 text-amber-700" aria-hidden="true" />
                Max Speedup (x)
              </dt>
              <dd className="mt-1 text-xl font-bold text-slate-900 tabular-nums">
                {maxSpeedup.toLocaleString('id-ID', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}x
              </dd>
            </div>
            <div className="rounded border border-slate-300 bg-white p-3.5">
              <dt className="inline-flex items-center gap-1.5 text-xs text-slate-600">
                <Gauge className="h-3.5 w-3.5 text-[#1E3A8A]" aria-hidden="true" />
                Throughput (titles/sec)
              </dt>
              <dd className="mt-1 text-xl font-bold text-slate-900 tabular-nums">
                {peakThroughput.toLocaleString('id-ID', { minimumFractionDigits: 1, maximumFractionDigits: 1 })}
              </dd>
            </div>
            <div className="rounded border border-slate-300 bg-white p-3.5">
              <dt className="text-xs text-slate-600">Batch N=100 Mean Latency</dt>
              <dd className="mt-1 text-xl font-bold text-slate-900 tabular-nums">
                {batch100Mean !== null ? ms(batch100Mean, 2) : 'Menunggu N=100...'}
              </dd>
            </div>
          </dl>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <BenchmarkLatencyChart
              title="Vectorized Batch vs Sequential Latency (ms)"
              rows={bench.rows}
              series={LATENCY_SERIES}
              yLabel="Latency (ms)"
              decimals={1}
            />
            <BenchmarkLatencyChart
              title="Cost per Title (ms)"
              rows={bench.rows}
              series={COST_SERIES}
              yLabel="ms / title"
              decimals={3}
            />
          </div>

          <BenchmarkScalabilityTable rows={bench.rows} />
        </>
      ) : (
        <p className="rounded border border-dashed border-slate-300 bg-white p-6 text-center text-sm text-slate-600">
          {bench.busy
            ? 'Menjalankan benchmark ukuran batch pertama...'
            : 'Tekan "Mulai Live Benchmark" atau "Load Saved Benchmark" untuk menampilkan perbandingan Latency.'}
        </p>
      )}
    </div>
  );
}
