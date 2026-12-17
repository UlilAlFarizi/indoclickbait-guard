import { CheckCircle2, Database, LoaderCircle, OctagonAlert, Play, Square, CircleDot } from 'lucide-react';
import type { LiveSource, LiveStatus } from '../lib/useLiveTraining';

interface LiveTrainingControlsProps {
  status: LiveStatus;
  source: LiveSource;
  busy: boolean;
  currentEpoch: number;
  totalEpochs: number;
  epochsInput: number;
  onEpochsChange: (value: number) => void;
  onStart: () => void;
  onStop: () => void;
  onLoadSaved: () => void;
}

const BADGES: Record<LiveStatus, { label: string; className: string }> = {
  idle: { label: 'Siap', className: 'border-slate-300 bg-white text-slate-700' },
  preparing: { label: 'Menyiapkan fitur', className: 'border-amber-300 bg-amber-50 text-amber-900' },
  running: { label: 'Berjalan', className: 'border-amber-300 bg-amber-50 text-amber-900' },
  done: { label: 'Selesai', className: 'border-emerald-300 bg-emerald-50 text-emerald-900' },
  stopped: { label: 'Dihentikan', className: 'border-slate-400 bg-slate-100 text-slate-800' },
  error: { label: 'Gagal', className: 'border-red-300 bg-red-50 text-red-900' },
};

function StatusIcon({ status }: { status: LiveStatus }) {
  const cls = 'h-3.5 w-3.5';
  if (status === 'preparing' || status === 'running') return <LoaderCircle className={`${cls} animate-spin`} aria-hidden="true" />;
  if (status === 'done') return <CheckCircle2 className={cls} aria-hidden="true" />;
  if (status === 'error') return <OctagonAlert className={cls} aria-hidden="true" />;
  if (status === 'stopped') return <Square className={cls} aria-hidden="true" />;
  return <CircleDot className={cls} aria-hidden="true" />;
}

export function LiveTrainingControls(props: LiveTrainingControlsProps) {
  const { status, source, busy, currentEpoch, totalEpochs, epochsInput } = props;
  const badge = BADGES[status];
  const percent = totalEpochs > 0 ? Math.round((currentEpoch / totalEpochs) * 100) : 0;
  const buttonBase = 'inline-flex items-center gap-1.5 rounded border px-3 py-1.5 text-xs font-semibold transition disabled:cursor-not-allowed disabled:opacity-50';

  return (
    <section aria-label="Kontrol simulasi pelatihan" className="space-y-3 rounded border border-slate-300 bg-white p-4">
      <div className="flex flex-wrap items-end gap-3">
        <label className="space-y-1 text-xs font-semibold text-slate-700">
          <span className="block">Jumlah Epoch (5&ndash;50)</span>
          <input
            type="number"
            min={5}
            max={50}
            value={epochsInput}
            disabled={busy}
            onChange={(event) => props.onEpochsChange(Number(event.target.value))}
            className="w-24 rounded border border-slate-300 px-2 py-1.5 text-sm tabular-nums disabled:bg-slate-100"
          />
        </label>
        <button
          type="button"
          onClick={props.onStart}
          disabled={busy}
          className={`${buttonBase} border-[#0F172A] bg-[#0F172A] text-white hover:bg-[#1E3A8A]`}
        >
          <Play className="h-4 w-4" aria-hidden="true" />
          Mulai Simulasi Live
        </button>
        <button
          type="button"
          onClick={props.onStop}
          disabled={!busy}
          className={`${buttonBase} border-red-300 bg-white text-red-900 hover:bg-red-50`}
        >
          <Square className="h-4 w-4" aria-hidden="true" />
          Hentikan
        </button>
        <button
          type="button"
          onClick={props.onLoadSaved}
          disabled={busy}
          className={`${buttonBase} border-slate-300 bg-white text-slate-800 hover:bg-slate-100`}
        >
          <Database className="h-4 w-4" aria-hidden="true" />
          Data Tersimpan
        </button>
      </div>

      <div className="flex flex-wrap items-center gap-3 text-xs">
        <span
          role="status"
          className={`inline-flex items-center gap-1.5 rounded border px-2 py-1 font-semibold ${badge.className}`}
        >
          <StatusIcon status={status} />
          {badge.label}
        </span>
        <span className="font-bold text-slate-900 tabular-nums">
          {source === 'live' ? `Epoch ${currentEpoch} / ${totalEpochs}` : `Data tersimpan: ${totalEpochs} Epoch`}
        </span>
      </div>
      {source === 'live' ? (
        <div
          role="progressbar"
          aria-label="Progres simulasi pelatihan"
          aria-valuemin={0}
          aria-valuemax={totalEpochs}
          aria-valuenow={currentEpoch}
          className="h-2 w-full overflow-hidden rounded bg-slate-200"
        >
          <div className="h-full bg-[#1E3A8A] transition-all duration-300" style={{ width: `${percent}%` }} />
        </div>
      ) : null}
    </section>
  );
}
