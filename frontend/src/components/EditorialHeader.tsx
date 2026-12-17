import {
  Activity,
  AlertCircle,
  CheckCircle2,
  Database,
  KeyRound,
  Newspaper,
  RefreshCw,
  ShieldCheck,
} from 'lucide-react';
import { useCallback, useState } from 'react';
import { API_ACCESS_KEYS } from '../lib/api';
import type { ApiAccessMode, HealthResponse, RateLimitQuota } from '../types/api';
import { EpochEvaluationModal } from './EpochEvaluationModal';

interface EditorialHeaderProps {
  health: HealthResponse | null;
  isCheckingHealth: boolean;
  healthError: string | null;
  onRefreshHealth: () => void;
  apiMode: ApiAccessMode;
  rateLimitQuota: RateLimitQuota | null;
  onApiModeChange: (mode: ApiAccessMode) => void;
}

const ACCESS_MODES: { id: ApiAccessMode; label: string; defaultLimit: number | null }[] = [
  { id: 'academic', label: 'Akademik', defaultLimit: null },
  { id: 'free', label: 'Free Demo', defaultLimit: 10 },
  { id: 'pro', label: 'Media Pro', defaultLimit: 120 },
];

export function EditorialHeader({
  health,
  isCheckingHealth,
  healthError,
  onRefreshHealth,
  apiMode,
  rateLimitQuota,
  onApiModeChange,
}: EditorialHeaderProps) {
  const activeModeMeta = ACCESS_MODES.find((item) => item.id === apiMode) ?? ACCESS_MODES[0];
  const activeKey = API_ACCESS_KEYS[apiMode];
  const remaining = rateLimitQuota?.remaining ?? null;
  const limit = rateLimitQuota?.limit ?? activeModeMeta.defaultLimit;
  const isLowQuota = remaining !== null && remaining <= 2;
  const [isEpochOpen, setIsEpochOpen] = useState(false);
  const closeEpoch = useCallback(() => setIsEpochOpen(false), []);

  return (
    <header className="border-b border-slate-800 bg-gradient-to-r from-[#0F172A] to-[#1E3A8A] text-white">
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
              Perkakas verifikasi judul berita berbasis Hybrid Machine Learning &amp; NLP dengan
              Explainable Highlight (Trigger Words), Pattern Memory, dan pengukuran Cosine Similarity.
            </p>
            <button
              type="button"
              onClick={() => setIsEpochOpen(true)}
              className="inline-flex items-center gap-2 rounded border border-amber-300/60 bg-amber-400/15 px-3 py-1.5 text-xs font-semibold text-amber-100 transition hover:bg-amber-400/25"
            >
              <Activity className="h-4 w-4" aria-hidden="true" />
              <span>NLP &amp; Testing Lab</span>
            </button>
          </div>

          <div className="flex flex-col gap-3 rounded-lg border border-white/15 bg-slate-950/45 p-3.5 text-xs sm:min-w-92">
            <div className="space-y-1.5">
              <div className="flex items-center justify-between gap-3">
                <span className="font-semibold tracking-wide text-slate-300 uppercase">
                  REST API &amp; ML Inference Engine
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
                <div className="space-y-1">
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
                      <span>Pattern Memory: {health.pattern_memory_count.toLocaleString('id-ID')}</span>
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

            <div className="space-y-2 border-t border-white/15 pt-2.5">
              <div className="flex items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 font-semibold tracking-wide text-slate-300 uppercase">
                  <KeyRound className="h-3.5 w-3.5 text-amber-300" aria-hidden="true" />
                  <span>API Access &amp; Rate Limiter</span>
                </span>
                {activeKey ? (
                  <span
                    className={`rounded border px-1.5 py-0.5 font-mono text-[11px] tabular-nums ${
                      isLowQuota
                        ? 'border-amber-300/60 bg-amber-950/60 text-amber-200'
                        : 'border-emerald-300/40 bg-emerald-950/50 text-emerald-200'
                    }`}
                    aria-live="polite"
                  >
                    {remaining !== null && limit !== null
                      ? `Sisa Kuota: ${remaining}/${limit} req/mnt`
                      : `Kuota: ${limit} req/mnt`}
                  </span>
                ) : (
                  <span className="font-mono text-[11px] text-slate-300">Tanpa X-API-Key</span>
                )}
              </div>

              <div
                role="group"
                aria-label="Pilih mode akses paket API"
                className="grid grid-cols-3 gap-1 rounded border border-white/15 bg-slate-900/70 p-1"
              >
                {ACCESS_MODES.map((option) => {
                  const selected = apiMode === option.id;
                  return (
                    <button
                      key={option.id}
                      type="button"
                      aria-pressed={selected}
                      onClick={() => onApiModeChange(option.id)}
                      className={`rounded px-2 py-1 text-center text-xs font-semibold transition ${
                        selected
                          ? 'bg-white text-[#0F172A] shadow-xs'
                          : 'text-slate-200 hover:bg-white/10 hover:text-white'
                      }`}
                    >
                      {option.label}
                    </button>
                  );
                })}
              </div>

              <p className="font-mono text-[11px] text-slate-300">
                {activeKey
                  ? `X-API-Key: ${activeKey}${
                      apiMode === 'free' ? ' (tanpa Batch CSV)' : ' (termasuk Batch CSV)'
                    }`
                  : 'Mode uji akademik terbuka (aktif saat REQUIRE_API_KEY=false)'}
              </p>
            </div>
          </div>
        </div>
      </div>
      <EpochEvaluationModal open={isEpochOpen} onClose={closeEpoch} />
    </header>
  );
}
