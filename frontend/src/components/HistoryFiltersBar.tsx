import { Search } from 'lucide-react';
import type { PredictionLabel, RiskCategory, SourceType } from '../types/api';

interface HistoryFiltersBarProps {
  searchInput: string;
  labelFilter: PredictionLabel | '';
  riskFilter: RiskCategory | '';
  sourceFilter: SourceType | '';
  onSearchInputChange: (value: string) => void;
  onSearchSubmit: () => void;
  onLabelChange: (value: PredictionLabel | '') => void;
  onRiskChange: (value: RiskCategory | '') => void;
  onSourceChange: (value: SourceType | '') => void;
}

export function HistoryFiltersBar({
  searchInput,
  labelFilter,
  riskFilter,
  sourceFilter,
  onSearchInputChange,
  onSearchSubmit,
  onLabelChange,
  onRiskChange,
  onSourceChange,
}: HistoryFiltersBarProps) {
  return (
    <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-5">
      <form
        onSubmit={(e) => {
          e.preventDefault();
          onSearchSubmit();
        }}
        className="flex gap-1.5 sm:col-span-2"
      >
        <label htmlFor="history-search" className="sr-only">
          Cari judul berita atau domain portal
        </label>
        <input
          id="history-search"
          type="search"
          maxLength={200}
          value={searchInput}
          onChange={(e) => onSearchInputChange(e.target.value)}
          placeholder="Cari kata kunci judul atau domain..."
          className="w-full rounded border border-slate-300 bg-white px-3 py-1.5 text-xs text-slate-900 placeholder:text-slate-400 focus:border-[#1E3A8A] focus:outline-none"
        />
        <button
          type="submit"
          className="inline-flex items-center gap-1 rounded bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
        >
          <Search className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Cari</span>
        </button>
      </form>

      <select
        aria-label="Filter berdasarkan label prediksi"
        value={labelFilter}
        onChange={(e) => onLabelChange(e.target.value as PredictionLabel | '')}
        className="rounded border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-800 focus:border-[#1E3A8A] focus:outline-none"
      >
        <option value="">Semua Label</option>
        <option value="clickbait">Clickbait</option>
        <option value="non-clickbait">Non-Clickbait</option>
      </select>

      <select
        aria-label="Filter berdasarkan kategori risiko"
        value={riskFilter}
        onChange={(e) => onRiskChange(e.target.value as RiskCategory | '')}
        className="rounded border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-800 focus:border-[#1E3A8A] focus:outline-none"
      >
        <option value="">Semua Risiko</option>
        <option value="Informatif">Informatif</option>
        <option value="Clickbait Ringan">Clickbait Ringan</option>
        <option value="Clickbait Tinggi">Clickbait Tinggi</option>
      </select>

      <select
        aria-label="Filter berdasarkan kanal input"
        value={sourceFilter}
        onChange={(e) => onSourceChange(e.target.value as SourceType | '')}
        className="rounded border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-800 focus:border-[#1E3A8A] focus:outline-none"
      >
        <option value="">Semua Kanal</option>
        <option value="direct">Cek Judul</option>
        <option value="url">Cek URL</option>
        <option value="batch">Batch CSV</option>
      </select>
    </div>
  );
}
