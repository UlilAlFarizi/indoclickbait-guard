import { AlertCircle, LoaderCircle, Search } from 'lucide-react';
import { useState, type FormEvent } from 'react';
import { inspectPreprocessing } from '../lib/api';
import type { InspectPreprocessingResponse } from '../types/api';
import { PreprocessingStages } from './PreprocessingStages';

const PRESETS = [
  { label: 'Contoh clickbait', title: 'Ternyata Ini Rahasia Artis Ibu Kota Menang Telak, Nomor 3 Bikin Kaget Banget!' },
  { label: 'Contoh informatif', title: 'Bank Indonesia Pertahankan Suku Bunga Acuan di Level 5,75 Persen' },
];

export function PreprocessingFlowTab() {
  const [title, setTitle] = useState(PRESETS[0].title);
  const [result, setResult] = useState<InspectPreprocessingResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const inspect = (value: string) => {
    setLoading(true);
    setError(null);
    inspectPreprocessing(value)
      .then(setResult)
      .catch((err: unknown) => {
        setResult(null);
        setError(err instanceof Error ? err.message : 'Pemeriksaan preprocessing gagal.');
      })
      .finally(() => setLoading(false));
  };

  const onSubmit = (event: FormEvent) => {
    event.preventDefault();
    inspect(title);
  };

  const usePreset = (value: string) => {
    setTitle(value);
    inspect(value);
  };

  return (
    <div className="space-y-4">
      <form onSubmit={onSubmit} className="space-y-3 rounded border border-slate-300 bg-white p-4">
        <label htmlFor="preprocessing-title" className="block text-xs font-semibold text-slate-700">
          Judul berita yang diperiksa
        </label>
        <input
          id="preprocessing-title"
          type="text"
          value={title}
          maxLength={500}
          onChange={(event) => setTitle(event.target.value)}
          placeholder="Ketik atau tempel judul berita Indonesia..."
          className="w-full rounded border border-slate-300 px-3 py-2 font-serif text-sm text-slate-900"
        />
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="submit"
            disabled={loading || title.trim().length < 3}
            className="inline-flex items-center gap-1.5 rounded border border-[#0F172A] bg-[#0F172A] px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-[#1E3A8A] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? <LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" /> : <Search className="h-4 w-4" aria-hidden="true" />}
            Periksa
          </button>
          {PRESETS.map((preset) => (
            <button
              key={preset.label}
              type="button"
              disabled={loading}
              onClick={() => usePreset(preset.title)}
              className="rounded border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800 transition hover:bg-slate-100 disabled:opacity-50"
            >
              {preset.label}
            </button>
          ))}
        </div>
      </form>

      {error ? (
        <p className="flex items-start gap-2 rounded border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900" role="alert">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{error}</span>
        </p>
      ) : null}

      <div aria-live="polite" aria-busy={loading}>
        {result ? (
          <PreprocessingStages result={result} />
        ) : !error ? (
          <p className="rounded border border-dashed border-slate-300 bg-white p-6 text-center text-sm text-slate-600">
            Tekan &quot;Periksa&quot; atau pilih contoh untuk melihat tahapan preprocessing nyata.
          </p>
        ) : null}
      </div>
    </div>
  );
}
