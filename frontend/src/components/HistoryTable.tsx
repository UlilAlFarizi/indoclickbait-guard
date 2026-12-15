import { useEffect, useState } from 'react';
import { AlertCircle, Archive, ChevronLeft, ChevronRight, Eye, RefreshCw } from 'lucide-react';
import { ApiRequestError, fetchHistory } from '../lib/api';
import type { HistoryItem, HistoryResponse, PredictionLabel, RiskCategory, SourceType } from '../types/api';
import { HistoryFiltersBar } from './HistoryFiltersBar';
import { RiskBadge } from './RiskBadge';

interface HistoryTableProps {
  refreshTrigger: number;
  selectedId: number | null;
  onSelectHistoryItem: (item: HistoryItem) => void;
}

const SOURCE_BADGES: Record<SourceType, string> = { direct: 'Judul', url: 'URL', batch: 'Batch' };

export function HistoryTable({ refreshTrigger, selectedId, onSelectHistoryItem }: HistoryTableProps) {
  const [page, setPage] = useState(1);
  const [labelFilter, setLabelFilter] = useState<PredictionLabel | ''>('');
  const [riskFilter, setRiskFilter] = useState<RiskCategory | ''>('');
  const [sourceFilter, setSourceFilter] = useState<SourceType | ''>('');
  const [searchInput, setSearchInput] = useState('');
  const [appliedQuery, setAppliedQuery] = useState('');
  const [manualReload, setManualReload] = useState(0);

  const [historyData, setHistoryData] = useState<HistoryResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    setIsLoading(true);
    setErrorMsg(null);

    fetchHistory(
      { page, page_size: 10, label: labelFilter || undefined, risk_category: riskFilter || undefined, source_type: sourceFilter || undefined, q: appliedQuery || undefined },
      controller.signal,
    )
      .then((res) => setHistoryData(res))
      .catch((err) => {
        if (err instanceof DOMException && err.name === 'AbortError') return;
        setErrorMsg(err instanceof ApiRequestError ? err.message : 'Gagal memuat riwayat analisis.');
      })
      .finally(() => { if (!controller.signal.aborted) setIsLoading(false); });

    return () => controller.abort();
  }, [page, labelFilter, riskFilter, sourceFilter, appliedQuery, refreshTrigger, manualReload]);

  return (
    <section
      aria-labelledby="history-heading"
      className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs space-y-4"
    >
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-3.5">
        <div className="flex items-center gap-2">
          <Archive className="h-5 w-5 text-[#1E3A8A]" aria-hidden="true" />
          <div>
            <h2 id="history-heading" className="text-base font-bold text-slate-900">
              Arsip Riwayat Pemeriksaan
            </h2>
            <p className="text-xs text-slate-500">
              Catatan historis pemeriksaan judul berita yang tersimpan pada basis data SQLite.
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => setManualReload((n) => n + 1)}
          disabled={isLoading}
          className="inline-flex items-center gap-1.5 rounded border border-slate-300 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-100 disabled:opacity-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${isLoading ? 'animate-spin' : ''}`} aria-hidden="true" />
          <span>Muat Ulang</span>
        </button>
      </div>

      <HistoryFiltersBar
        searchInput={searchInput}
        labelFilter={labelFilter}
        riskFilter={riskFilter}
        sourceFilter={sourceFilter}
        onSearchInputChange={setSearchInput}
        onSearchSubmit={() => { setPage(1); setAppliedQuery(searchInput.trim()); }}
        onLabelChange={(val) => { setPage(1); setLabelFilter(val); }}
        onRiskChange={(val) => { setPage(1); setRiskFilter(val); }}
        onSourceChange={(val) => { setPage(1); setSourceFilter(val); }}
      />

      {isLoading ? (
        <div role="status" aria-busy="true" aria-label="Memuat arsip riwayat analisis" className="space-y-2.5 py-2">
          {Array.from({ length: 4 }).map((_, idx) => (
            <div key={idx} className="h-12 w-full animate-pulse rounded bg-slate-100" />
          ))}
        </div>
      ) : errorMsg ? (
        <div role="alert" className="flex flex-col items-start justify-between gap-3 rounded border border-red-200 bg-red-50 p-4 text-xs text-red-900 sm:flex-row sm:items-center">
          <div className="flex items-start gap-2">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-red-700" aria-hidden="true" />
            <span>{errorMsg}</span>
          </div>
          <button
            type="button"
            onClick={() => setManualReload((n) => n + 1)}
            className="rounded border border-red-300 bg-white px-3 py-1.5 font-semibold text-red-900 hover:bg-red-100"
          >
            Coba Lagi
          </button>
        </div>
      ) : !historyData || historyData.data.length === 0 ? (
        <div role="status" className="rounded border border-slate-200 bg-slate-50 py-10 text-center text-xs text-slate-600">
          <p className="font-semibold text-slate-800">Belum Ada Riwayat Pemeriksaan yang Cocok</p>
          <p className="mt-1">Jalankan pemeriksaan melalui meja input di atas atau ubah kriteria penyaringan arsip.</p>
        </div>
      ) : (
        <>
          <div className="overflow-x-auto rounded border border-slate-200">
            <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
              <thead className="bg-slate-50 text-[11px] font-bold tracking-wider text-slate-600 uppercase">
                <tr>
                  <th scope="col" className="w-28 px-3 py-2.5">ID &amp; Kanal</th>
                  <th scope="col" className="px-3 py-2.5">Judul Berita</th>
                  <th scope="col" className="w-28 px-3 py-2.5">Skor Meter</th>
                  <th scope="col" className="w-40 px-3 py-2.5">Kategori Risiko</th>
                  <th scope="col" className="w-28 px-3 py-2.5 text-right">Judul–Isi</th>
                  <th scope="col" className="w-24 px-3 py-2.5 text-right">Tindakan</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 bg-white">
                {historyData.data.map((item, idx) => (
                  <tr
                    key={item.id}
                    style={{ animationDelay: `${Math.min(idx * 35, 315)}ms` }}
                    className={`animate-editorial-row ${selectedId === item.id ? 'bg-blue-50/60' : 'hover:bg-slate-50/80'}`}
                  >
                    <td className="px-3 py-3 align-top">
                      <div className="font-mono font-semibold tabular-nums text-slate-800">#{item.id}</div>
                      <span className="mt-0.5 inline-block rounded bg-slate-200/80 px-1.5 py-0.5 text-[10px] font-semibold text-slate-700 uppercase">
                        {SOURCE_BADGES[item.source_type]}
                      </span>
                    </td>
                    <td className="px-3 py-3 align-top">
                      <p className="font-serif text-sm leading-snug font-bold text-slate-900">{item.title}</p>
                      {item.source_domain && (
                        <span className="mt-0.5 block font-mono text-[11px] text-slate-500">{item.source_domain}</span>
                      )}
                    </td>
                    <td className="px-3 py-3 align-top font-mono text-sm font-bold tabular-nums text-slate-900">
                      {item.clickbait_score.toFixed(2)}%
                    </td>
                    <td className="px-3 py-3 align-top">
                      <RiskBadge category={item.risk_category} size="sm" />
                    </td>
                    <td className="px-3 py-3 align-top text-right font-mono tabular-nums text-slate-700">
                      {item.body_similarity !== null ? item.body_similarity.toFixed(4) : '—'}
                    </td>
                    <td className="px-3 py-3 align-top text-right">
                      <button
                        type="button"
                        onClick={() => onSelectHistoryItem(item)}
                        className="inline-flex items-center gap-1 rounded border border-slate-300 bg-white px-2.5 py-1 text-xs font-semibold text-slate-800 transition hover:border-[#1E3A8A] hover:text-[#1E3A8A]"
                      >
                        <Eye className="h-3.5 w-3.5" aria-hidden="true" />
                        <span>Tinjau</span>
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 text-xs text-slate-600">
            <span className="font-mono tabular-nums">
              Halaman {historyData.pagination.page} dari {Math.max(1, historyData.pagination.total_pages)} &bull; Total {historyData.pagination.total_items} arsip
            </span>
            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={!historyData.pagination.has_prev}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="inline-flex items-center gap-1 rounded border border-slate-300 bg-white px-2.5 py-1 font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-40"
              >
                <ChevronLeft className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Sebelumnya</span>
              </button>
              <button
                type="button"
                disabled={!historyData.pagination.has_next}
                onClick={() => setPage((p) => p + 1)}
                className="inline-flex items-center gap-1 rounded border border-slate-300 bg-white px-2.5 py-1 font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-40"
              >
                <span>Berikutnya</span>
                <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
            </div>
          </div>
        </>
      )}
    </section>
  );
}
