import { AlertCircle, CheckCircle2, Database, Newspaper, RefreshCw, ShieldCheck } from 'lucide-react';
import type { HealthResponse } from '../types/api';

interface EditorialHeaderProps {
  health: HealthResponse | null;
  isCheckingHealth: boolean;
  healthError: string | null;
  onRefreshHealth: () => void;
}

export function EditorialHeader({
  health,
  isCheckingHealth,
  healthError,
  onRefreshHealth,
}: EditorialHeaderProps) {
  return (
    <header className="bg-gradient-to-r from-[#0F172A] to-[#1E3A8A] text-white border-b border-slate-800">
      <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
        <div className="flex flex-col gap-5 lg:flex-row lg:items-center lg:justify-between">
          <div className="space-y-2">
            <div className="inline-flex items-center gap-2 rounded border border-blue-300/30 bg-slate-900/50 px-2.5 py-1 text-xs font-semibold tracking-wider text-blue-100 uppercase">
              <Newspaper className="h-3.5 w-3.5 text-amber-300" aria-hidden="true" />
              <span>Meja Verifikasi Redaksi &bull; Jurnalisme Data Indonesia</span>
            </div>
            <h1 className="font-serif text-2xl font-bold tracking-tight text-white sm:text-3xl">
              IndoClickbait Guard
            </h1>
            <p className="max-w-2xl text-sm leading-relaxed text-slate-200">
              Perkakas pemeriksaan judul sensasional, penyorotan frasa pemicu rasa penasaran, dan
              pengukuran koherensi judul terhadap isi berita berbasis Hybrid Machine Learning.
            </p>
          </div>

          <div className="flex flex-col gap-2 rounded-lg border border-white/15 bg-slate-950/45 p-3.5 text-xs sm:min-w-80">
            <div className="flex items-center justify-between gap-3">
              <span className="font-semibold tracking-wide text-slate-300 uppercase">
                Status Mesin Inferensi
              </span>
              <button
                type="button"
                onClick={onRefreshHealth}
                disabled={isCheckingHealth}
                className="inline-flex items-center gap-1.5 rounded border border-white/20 bg-white/10 px-2 py-1 text-xs font-medium text-white transition hover:bg-white/20 disabled:opacity-50"
                aria-label="Segarkan status layanan API"
              >
                <RefreshCw
                  className={`h-3.5 w-3.5 ${isCheckingHealth ? 'animate-spin' : ''}`}
                  aria-hidden="true"
                />
                <span>Segarkan</span>
              </button>
            </div>

            {isCheckingHealth && !health ? (
              <div className="flex items-center gap-2 text-slate-300" role="status">
                <span className="h-2 w-2 animate-pulse rounded-full bg-amber-400" />
                <span>Memeriksa kesiapan model ML &amp; SQLite...</span>
              </div>
            ) : health && health.status === 'ok' ? (
              <div className="space-y-1.5">
                <div className="flex items-center gap-1.5 font-medium text-emerald-300">
                  <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
                  <span>Layanan Aktif (v{health.version})</span>
                </div>
                <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-slate-300">
                  <span className="inline-flex items-center gap-1">
                    <ShieldCheck className="h-3.5 w-3.5 text-blue-300" aria-hidden="true" />
                    <span>{health.model_name}</span>
                  </span>
                  <span className="inline-flex items-center gap-1 font-mono tabular-nums text-slate-200">
                    <Database className="h-3.5 w-3.5 text-amber-300" aria-hidden="true" />
                    <span>{health.pattern_memory_count.toLocaleString('id-ID')} pola</span>
                  </span>
                </div>
              </div>
            ) : (
              <div className="flex items-start gap-2 text-amber-200" role="status">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-300" aria-hidden="true" />
                <span>
                  {healthError ??
                    'Layanan backend belum terhubung. Pastikan server FastAPI berjalan di port 8000.'}
                </span>
              </div>
            )}
          </div>
        </div>
      </div>
    </header>
  );
}
