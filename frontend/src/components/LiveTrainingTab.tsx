import { AlertCircle } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useLiveTraining } from '../lib/useLiveTraining';
import { EpochBestSummary } from './EpochBestSummary';
import { EpochLineChart, type EpochSeries } from './EpochLineChart';
import { EpochTable } from './EpochTable';
import { LiveTrainingControls } from './LiveTrainingControls';

const LOSS_SERIES: EpochSeries[] = [
  { key: 'train_loss', label: 'Train Loss', color: '#1E3A8A' },
  { key: 'val_loss', label: 'Val Loss', color: '#B45309', dash: '6 3' },
];
const SCORE_SERIES: EpochSeries[] = [
  { key: 'train_accuracy', label: 'Train Accuracy', color: '#1E3A8A' },
  { key: 'val_accuracy', label: 'Val Accuracy', color: '#047857', dash: '6 3' },
  { key: 'val_f1', label: 'Val F1-Score', color: '#B45309', dash: '2 3' },
];

const clampEpochs = (value: number) => Math.min(50, Math.max(5, Math.round(value) || 25));

export function LiveTrainingTab() {
  const live = useLiveTraining();
  const [epochsInput, setEpochsInput] = useState(25);
  const { loadSaved } = live;

  useEffect(() => {
    loadSaved();
  }, [loadSaved]);

  const best = live.history.find((row) => row.epoch === live.bestEpoch);
  const isLive = live.source === 'live';
  const domainMax = isLive ? live.totalEpochs : undefined;

  return (
    <div className="space-y-5">
      <LiveTrainingControls
        status={live.status}
        source={live.source}
        busy={live.busy}
        currentEpoch={live.history.length}
        totalEpochs={live.totalEpochs}
        epochsInput={epochsInput}
        onEpochsChange={setEpochsInput}
        onStart={() => live.start(clampEpochs(epochsInput))}
        onStop={live.stop}
        onLoadSaved={live.loadSaved}
      />

      {live.info ? (
        <p className="text-xs text-slate-600">
          Train set {live.info.train_rows.toLocaleString('id-ID')} judul &bull; Validation set{' '}
          {live.info.val_rows.toLocaleString('id-ID')} judul &bull; {live.info.num_features.toLocaleString('id-ID')} Hybrid
          Features &bull; Mini-batch {live.info.batch_size} &bull; SSE Streaming di memori tanpa menimpa model produksi.
        </p>
      ) : null}

      {live.message ? (
        <p className="flex items-start gap-2 rounded border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900" role="alert">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{live.message}</span>
        </p>
      ) : null}

      {best && live.bestEpoch !== null ? (
        <>
          <EpochBestSummary
            row={best}
            total={live.totalEpochs}
            live={isLive}
            caption={isLive ? 'Kriteria pemilihan: Val F1-Score tertinggi sejauh ini' : 'Sumber: reports/epoch_training_history.json'}
          />
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <EpochLineChart
              title="Train Loss vs Val Loss (Log-Loss)"
              history={live.history}
              series={LOSS_SERIES}
              bestEpoch={live.bestEpoch}
              domainMaxEpoch={domainMax}
              yLabel="Log-Loss"
              formatTick={(v) => v.toFixed(2).replace('.', ',')}
            />
            <EpochLineChart
              title="Accuracy & F1-Score per Epoch"
              history={live.history}
              series={SCORE_SERIES}
              bestEpoch={live.bestEpoch}
              domainMaxEpoch={domainMax}
              yLabel="Score"
              formatTick={(v) => `${(v * 100).toFixed(0)}%`}
            />
          </div>
          <section aria-label="Tabel detail per Epoch" aria-live="off" className="space-y-2">
            <h3 className="text-sm font-bold text-slate-900">Detail Epoch 1&ndash;{live.history.length}</h3>
            <EpochTable history={live.history} bestEpoch={live.bestEpoch} />
          </section>
        </>
      ) : (
        <p className="rounded border border-dashed border-slate-300 bg-white p-6 text-center text-sm text-slate-600">
          {live.busy
            ? 'Menunggu Epoch pertama selesai...'
            : 'Belum ada data. Tekan "Mulai Simulasi Live" atau muat data tersimpan.'}
        </p>
      )}
    </div>
  );
}
