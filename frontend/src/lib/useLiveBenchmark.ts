import { useCallback, useEffect, useRef, useState } from 'react';
import type {
  BenchmarkComplexity,
  BenchmarkStreamDone,
  BenchmarkStreamRow,
  BenchmarkStreamStart,
} from '../types/api';
import { fetchEvaluationSummary } from './api';
import { readSseStream } from './sseStream';
import type { LiveSource, LiveStatus } from './useLiveTraining';

const DEFAULT_COMPLEXITY: BenchmarkComplexity = {
  preprocessing: 'O(m)',
  tfidf_transform: 'O(m)',
  linear_classifier: 'O(s)',
  pattern_memory_cosine: 'O(k * s), k = 3313',
};

const isAbort = (err: unknown) => err instanceof DOMException && err.name === 'AbortError';
const messageOf = (err: unknown, fallback: string) => (err instanceof Error ? err.message : fallback);

export function useLiveBenchmark() {
  const [rows, setRows] = useState<BenchmarkStreamRow[]>([]);
  const [status, setStatus] = useState<LiveStatus>('idle');
  const [source, setSource] = useState<LiveSource>('saved');
  const [complexity, setComplexity] = useState<BenchmarkComplexity>(DEFAULT_COMPLEXITY);
  const [slaTargetMs, setSlaTargetMs] = useState(500);
  const [doneInfo, setDoneInfo] = useState<BenchmarkStreamDone | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const controllerRef = useRef<AbortController | null>(null);

  const abortCurrent = useCallback(() => {
    controllerRef.current?.abort();
    controllerRef.current = null;
  }, []);

  useEffect(() => abortCurrent, [abortCurrent]);

  const loadSaved = useCallback(() => {
    abortCurrent();
    const controller = new AbortController();
    controllerRef.current = controller;
    setStatus('idle');
    setMessage(null);
    fetchEvaluationSummary(controller.signal)
      .then((summary) => {
        const bench = summary.benchmark_latency;
        if (!bench || bench.predict_batch_scalability.length === 0) {
          setMessage(summary.unavailable.benchmark_latency ?? 'Artefak benchmark tersimpan belum tersedia.');
          return;
        }
        const mapped: BenchmarkStreamRow[] = bench.predict_batch_scalability.map((r) => ({
          batch_size: r.batch_size,
          batch_mean_ms: r.mean_ms,
          batch_p95_ms: r.p95_ms,
          sequential_mean_ms: r.sequential_mean_ms ?? Number((r.mean_ms * Math.max(1, r.batch_size * 0.2)).toFixed(3)),
          cost_per_title_ms: r.cost_per_title_ms,
          throughput_titles_per_sec:
            r.throughput_titles_per_sec ?? (r.mean_ms > 0 ? Number(((r.batch_size / r.mean_ms) * 1000).toFixed(2)) : 0),
          vectorization_speedup: r.vectorization_speedup ?? 1,
          within_sla: r.within_500ms_target ?? r.p95_ms < bench.sla_target_ms,
        }));
        const maxSpeedup = Math.max(...mapped.map((item) => item.vectorization_speedup), 1);
        const batch100 = mapped.find((item) => item.batch_size === 100)?.batch_mean_ms ?? null;
        setRows(mapped);
        setSlaTargetMs(bench.sla_target_ms || 500);
        setComplexity(DEFAULT_COMPLEXITY);
        setDoneInfo({
          max_speedup: maxSpeedup,
          batch_100_mean_ms: batch100,
          all_within_sla: mapped.every((item) => item.within_sla),
          total_time_ms: 0,
        });
        setSource('saved');
      })
      .catch((err: unknown) => {
        if (!isAbort(err)) setMessage(messageOf(err, 'Gagal memuat benchmark tersimpan.'));
      });
  }, [abortCurrent]);

  const start = useCallback(
    (iterations: number) => {
      abortCurrent();
      const controller = new AbortController();
      controllerRef.current = controller;
      setRows([]);
      setDoneInfo(null);
      setMessage(null);
      setSource('live');
      setStatus('preparing');

      const clamped = Math.min(20, Math.max(3, Math.round(iterations) || 5));
      readSseStream(
        `/api/v1/benchmark/stream?iterations=${clamped}`,
        (event, payload) => {
          if (event === 'start') {
            const info = payload as BenchmarkStreamStart;
            setComplexity(info.complexity);
            setSlaTargetMs(info.sla_target_ms);
            setStatus('running');
          } else if (event === 'done') {
            setDoneInfo(payload as BenchmarkStreamDone);
            setStatus('done');
          } else {
            setRows((prev) => [...prev, payload as BenchmarkStreamRow]);
          }
        },
        controller.signal,
      ).catch((err: unknown) => {
        if (isAbort(err)) return;
        setMessage(messageOf(err, 'Live benchmark gagal dijalankan.'));
        setStatus('error');
      });
    },
    [abortCurrent],
  );

  const stop = useCallback(() => {
    abortCurrent();
    setStatus('stopped');
  }, [abortCurrent]);

  const busy = status === 'preparing' || status === 'running';
  return { rows, status, source, complexity, slaTargetMs, doneInfo, message, busy, loadSaved, start, stop };
}
