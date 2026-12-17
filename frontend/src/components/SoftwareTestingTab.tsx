import { AlertCircle, CheckCircle2, Database, LoaderCircle, Play, ShieldCheck, Square } from 'lucide-react';
import { useMemo } from 'react';
import { useLiveTesting } from '../lib/useLiveTesting';
import { TestingCaseTable } from './TestingCaseTable';

const CANONICAL_CATEGORIES = [
  'NLP Preprocessing',
  'ML Predictor',
  'REST API Contract',
  'Anti-SSRF Security',
  'Idempotency',
  'Commercial Auth & Rate Limiter',
  'SSE Streaming',
];

export function SoftwareTestingTab() {
  const runner = useLiveTesting();

  const liveStats = useMemo(() => {
    const passed = runner.cases.filter((c) => c.status === 'PASSED').length;
    const failed = runner.cases.filter((c) => c.status === 'FAILED').length;
    const total = runner.doneInfo?.total ?? runner.cases.length;
    const passRate =
      runner.doneInfo?.pass_rate_pct ?? (total > 0 ? Number(((passed / total) * 100).toFixed(2)) : 0);

    const byCategory = CANONICAL_CATEGORIES.map((category) => {
      const items = runner.cases.filter((c) => c.category === category);
      const ok = items.filter((c) => c.status === 'PASSED').length;
      const fail = items.filter((c) => c.status === 'FAILED').length;
      return { category, total: items.length, passed: ok, failed: fail };
    });

    return { total, passed: runner.doneInfo?.passed ?? passed, failed: runner.doneInfo?.failed ?? failed, passRate, byCategory };
  }, [runner.cases, runner.doneInfo]);

  const btn =
    'inline-flex items-center gap-1.5 rounded border px-3 py-1.5 text-xs font-semibold transition disabled:cursor-not-allowed disabled:opacity-50';

  return (
    <div className="space-y-5">
      <section aria-label="Kontrol Live Pytest Suite" className="space-y-3 rounded border border-slate-300 bg-white p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              disabled={runner.busy}
              onClick={runner.start}
              className={`${btn} border-[#0F172A] bg-[#0F172A] text-white hover:bg-[#1E3A8A]`}
            >
              {runner.busy ? (
                <LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" />
              ) : (
                <Play className="h-4 w-4" aria-hidden="true" />
              )}
              Run Live Pytest Suite
            </button>
            <button
              type="button"
              disabled={!runner.busy}
              onClick={runner.stop}
              className={`${btn} border-red-300 bg-white text-red-900 hover:bg-red-50`}
            >
              <Square className="h-4 w-4" aria-hidden="true" />
              Stop
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span className="inline-flex items-center gap-1 rounded border border-emerald-300 bg-emerald-50 px-2 py-0.5 font-semibold text-emerald-900">
              <Database className="h-3.5 w-3.5" aria-hidden="true" />
              Isolated Temp SQLite DB
            </span>
            <span className="inline-flex items-center gap-1 rounded border border-slate-300 bg-slate-50 px-2 py-0.5 font-semibold text-slate-700">
              <ShieldCheck className="h-3.5 w-3.5 text-[#1E3A8A]" aria-hidden="true" />
              Unit &amp; Integration Test &bull; SSE Streaming
            </span>
          </div>
        </div>

        <div className="space-y-1">
          <div className="flex items-center justify-between text-xs text-slate-700">
            <span>
              {runner.busy
                ? `Menjalankan Pytest (${runner.cases.length} test selesai)...`
                : runner.status === 'done'
                  ? 'Eksekusi Pytest Suite selesai.'
                  : 'Siap menjalankan suite pengujian otomatis pada database sementara.'}
            </span>
            <span className="font-bold tabular-nums">{runner.progressPct.toFixed(0)}%</span>
          </div>
          <div
            role="progressbar"
            aria-label="Progres eksekusi Live Pytest Suite"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={Math.round(runner.progressPct)}
            className="h-2.5 w-full overflow-hidden rounded bg-slate-200"
          >
            <div
              className="h-full bg-[#1E3A8A] transition-all duration-200"
              style={{ width: `${Math.min(100, Math.max(0, runner.progressPct))}%` }}
            />
          </div>
        </div>
      </section>

      {runner.message ? (
        <p className="flex items-start gap-2 rounded border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900" role="alert">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{runner.message}</span>
        </p>
      ) : null}

      <dl className="grid grid-cols-2 gap-2.5 sm:grid-cols-5">
        <div className="rounded border border-slate-300 bg-white p-3">
          <dt className="text-xs text-slate-600">Total Tests</dt>
          <dd className="mt-1 text-xl font-bold text-slate-900 tabular-nums">{liveStats.total}</dd>
        </div>
        <div className="rounded border border-emerald-300 bg-emerald-50/70 p-3">
          <dt className="text-xs text-emerald-900">Passed</dt>
          <dd className="mt-1 text-xl font-bold text-emerald-900 tabular-nums">{liveStats.passed}</dd>
        </div>
        <div className="rounded border border-red-300 bg-red-50/60 p-3">
          <dt className="text-xs text-red-900">Failed</dt>
          <dd className="mt-1 text-xl font-bold text-red-900 tabular-nums">{liveStats.failed}</dd>
        </div>
        <div className="rounded border border-slate-300 bg-white p-3">
          <dt className="text-xs text-slate-600">Pass Rate %</dt>
          <dd className="mt-1 text-xl font-bold text-[#1E3A8A] tabular-nums">
            {liveStats.passRate.toLocaleString('id-ID', { minimumFractionDigits: 1, maximumFractionDigits: 2 })}%
          </dd>
        </div>
        <div className="rounded border border-slate-300 bg-white p-3">
          <dt className="text-xs text-slate-600">Duration</dt>
          <dd className="mt-1 text-xl font-bold text-slate-900 tabular-nums">
            {runner.doneInfo ? `${runner.doneInfo.duration_sec.toFixed(2)} s` : runner.busy ? 'Running...' : '-'}
          </dd>
        </div>
      </dl>

      <section aria-label="Ringkasan kategori modul pengujian" className="space-y-2">
        <h3 className="text-xs font-bold tracking-wider text-slate-700 uppercase">
          Ringkasan per Kategori Modul (Unit &amp; Black-Box API Testing)
        </h3>
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-4">
          {liveStats.byCategory.map((cat) => (
            <div
              key={cat.category}
              className={`flex items-center justify-between gap-2 rounded border px-3 py-2 text-xs ${
                cat.failed > 0
                  ? 'border-red-300 bg-red-50 text-red-900'
                  : cat.total > 0
                    ? 'border-emerald-300 bg-white text-slate-900'
                    : 'border-slate-200 bg-white text-slate-500'
              }`}
            >
              <span className="font-semibold">{cat.category}</span>
              <span className="inline-flex items-center gap-1 font-bold tabular-nums">
                {cat.total > 0 && cat.failed === 0 ? (
                  <CheckCircle2 className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
                ) : null}
                {cat.passed}/{cat.total}
              </span>
            </div>
          ))}
        </div>
      </section>

      {runner.cases.length > 0 ? (
        <TestingCaseTable cases={runner.cases} />
      ) : (
        <p className="rounded border border-dashed border-slate-300 bg-white p-6 text-center text-sm text-slate-600">
          {runner.busy
            ? 'Mengumpulkan test suite Pytest pada subproses terisolasi...'
            : 'Tekan "Run Live Pytest Suite" untuk mengeksekusi pengujian secara real-time tanpa menyentuh database produksi.'}
        </p>
      )}
    </div>
  );
}
