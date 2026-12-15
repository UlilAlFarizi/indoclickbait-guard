import { Activity, AlertCircle, LoaderCircle, RefreshCw, Timer, Trophy, X } from 'lucide-react';
import { useCallback, useEffect, useRef, useState } from 'react';
import { fetchTrainingEpochs } from '../lib/api';
import type { TrainingEpochsResponse } from '../types/api';
import { EpochLineChart, type EpochSeries } from './EpochLineChart';
import { EpochTable } from './EpochTable';

interface EpochEvaluationModalProps {
  open: boolean;
  onClose: () => void;
}

const LOSS_SERIES: EpochSeries[] = [
  { key: 'train_loss', label: 'Train Loss', color: '#1E3A8A' },
  { key: 'val_loss', label: 'Val Loss', color: '#B45309', dash: '6 3' },
];
const SCORE_SERIES: EpochSeries[] = [
  { key: 'train_accuracy', label: 'Train Akurasi', color: '#1E3A8A' },
  { key: 'val_accuracy', label: 'Val Akurasi', color: '#047857', dash: '6 3' },
  { key: 'val_f1', label: 'Val F1', color: '#B45309', dash: '2 3' },
];

const pct = (value: number) => `${(value * 100).toFixed(2).replace('.', ',')}%`;

export function EpochEvaluationModal({ open, onClose }: EpochEvaluationModalProps) {
  const [data, setData] = useState<TrainingEpochsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const closeRef = useRef<HTMLButtonElement>(null);

  const load = useCallback((signal?: AbortSignal) => {
    setLoading(true);
    setError(null);
    fetchTrainingEpochs(signal)
      .then(setData)
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === 'AbortError') return;
        setError(err instanceof Error ? err.message : 'Riwayat pelatihan gagal dimuat.');
      })
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!open) return;
    const controller = new AbortController();
    load(controller.signal);
    closeRef.current?.focus();
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose();
    };
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    window.addEventListener('keydown', onKeyDown);
    return () => {
      controller.abort();
      window.removeEventListener('keydown', onKeyDown);
      document.body.style.overflow = previousOverflow;
    };
  }, [open, load, onClose]);

  if (!open) return null;

  const best = data?.history.find((row) => row.epoch === data.best_epoch);

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-slate-900/60" onClick={onClose}>
      <aside
        role="dialog"
        aria-modal="true"
        aria-labelledby="epoch-modal-title"
        onClick={(event) => event.stopPropagation()}
        className="flex h-full w-full max-w-5xl flex-col overflow-y-auto border-l border-slate-300 bg-[#F8FAFC] font-mono text-slate-900 shadow-2xl"
      >
        <div className="sticky top-0 z-10 flex items-start justify-between gap-4 border-b border-slate-300 bg-[#F8FAFC] px-5 py-4">
          <div className="space-y-1">
            <h2 id="epoch-modal-title" className="inline-flex items-center gap-2 text-base font-bold text-slate-900">
              <Activity className="h-5 w-5 text-[#1E3A8A]" aria-hidden="true" />
              Evaluasi Per Epoch
            </h2>
            <p className="text-xs text-slate-600">
              SGDClassifier (log_loss) mini-batch pada fitur hibrida TF-IDF Word 1-2, Char 3-5, dan 7 fitur leksikal.
            </p>
          </div>
          <button
            ref={closeRef}
            type="button"
            onClick={onClose}
            aria-label="Tutup panel evaluasi per epoch"
            className="rounded border border-slate-300 bg-white p-1.5 text-slate-700 transition hover:bg-slate-100"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>

        <div className="space-y-5 px-5 py-5">
          {loading ? (
            <p className="inline-flex items-center gap-2 text-sm text-slate-700" role="status">
              <LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" />
              Memuat riwayat pelatihan...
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

          {data && best ? (
            <>
              <section aria-label="Ringkasan Epoch terbaik" className="rounded border border-amber-300 bg-amber-50 p-4">
                <h3 className="mb-3 inline-flex items-center gap-2 text-sm font-bold text-amber-900">
                  <Trophy className="h-4 w-4" aria-hidden="true" />
                  Epoch Terbaik: {best.epoch} dari {data.history.length}
                </h3>
                <dl className="grid grid-cols-2 gap-3 text-xs sm:grid-cols-5">
                  {[
                    ['Val F1', pct(best.val_f1)],
                    ['Val Akurasi', pct(best.val_accuracy)],
                    ['Val Presisi', pct(best.val_precision)],
                    ['Val Recall', pct(best.val_recall)],
                    ['Val Loss', best.val_loss.toFixed(4).replace('.', ',')],
                  ].map(([label, value]) => (
                    <div key={label}>
                      <dt className="text-slate-600">{label}</dt>
                      <dd className="text-lg font-bold text-slate-900 tabular-nums">{value}</dd>
                    </div>
                  ))}
                </dl>
                <p className="mt-3 inline-flex items-center gap-1.5 text-xs text-slate-600">
                  <Timer className="h-3.5 w-3.5" aria-hidden="true" />
                  Kriteria pemilihan: {data.best_epoch_metric} tertinggi &bull; dibuat {data.generated_at}
                </p>
              </section>

              <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
                <EpochLineChart
                  title="Kurva Loss"
                  history={data.history}
                  series={LOSS_SERIES}
                  bestEpoch={data.best_epoch}
                  yLabel="Log Loss"
                  formatTick={(v) => v.toFixed(2).replace('.', ',')}
                />
                <EpochLineChart
                  title="Kurva Akurasi & F1"
                  history={data.history}
                  series={SCORE_SERIES}
                  bestEpoch={data.best_epoch}
                  yLabel="Skor"
                  formatTick={(v) => `${(v * 100).toFixed(0)}%`}
                />
              </div>

              <section aria-label="Tabel detail per Epoch" className="space-y-2">
                <h3 className="text-sm font-bold text-slate-900">
                  Detail Epoch {data.history[0].epoch}&ndash;{data.history[data.history.length - 1].epoch}
                </h3>
                <EpochTable history={data.history} bestEpoch={data.best_epoch} />
              </section>
            </>
          ) : null}
        </div>
      </aside>
    </div>
  );
}
