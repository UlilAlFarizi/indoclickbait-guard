import { useRef, useState } from 'react';
import { AlertTriangle, FileSpreadsheet, Play, Trash2, Upload } from 'lucide-react';
import { extractTitlesFromCsvFileText, parseMultilineTitles } from '../lib/csv';

interface BatchCsvPanelProps {
  isLoading: boolean;
  onSubmitBatch: (titles: string[], saveHistory: boolean) => Promise<void>;
}

export function BatchCsvPanel({ isLoading, onSubmitBatch }: BatchCsvPanelProps) {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [rawText, setRawText] = useState('');
  const [uploadedFileName, setUploadedFileName] = useState<string | null>(null);
  const [csvNotice, setCsvNotice] = useState<string | null>(null);
  const [saveHistory, setSaveHistory] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);

  const parsed = parseMultilineTitles(rawText);

  async function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;

    setLocalError(null);
    try {
      const content = await file.text();
      const extracted = extractTitlesFromCsvFileText(content);
      if (extracted.titles.length === 0) {
        setLocalError('Tidak ditemukan baris judul valid (minimal 3 karakter) di dalam berkas CSV.');
        return;
      }
      setUploadedFileName(file.name);
      setRawText(extracted.titles.join('\n'));

      const notes: string[] = [];
      if (extracted.detectedColumn) {
        notes.push(`Kolom "${extracted.detectedColumn}" terdeteksi otomatis`);
      }
      if (extracted.truncatedFromCount !== null) {
        notes.push(`dipangkas dari ${extracted.truncatedFromCount} menjadi 100 judul pertama`);
      }
      if (extracted.skippedShortCount > 0) {
        notes.push(`${extracted.skippedShortCount} baris pendek dilewati`);
      }
      setCsvNotice(
        notes.length > 0
          ? `${extracted.titles.length} judul dimuat (${notes.join(', ')}).`
          : `${extracted.titles.length} judul berhasil dimuat dari berkas CSV.`,
      );
    } catch {
      setLocalError('Berkas CSV gagal dibaca. Pastikan berkas berformat teks UTF-8.');
    } finally {
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLocalError(null);

    if (parsed.titles.length === 0) {
      setLocalError('Masukkan minimal 1 judul berita (3–500 karakter) atau unggah berkas CSV.');
      return;
    }

    await onSubmitBatch(parsed.titles, saveHistory);
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div className="rounded-lg border border-dashed border-slate-300 bg-slate-50 p-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-start gap-2.5">
            <FileSpreadsheet className="mt-0.5 h-5 w-5 shrink-0 text-[#1E3A8A]" aria-hidden="true" />
            <div>
              <p className="text-xs font-bold text-slate-800">
                Unggah Berkas CSV Redaksi (1–100 Judul)
              </p>
              <p className="mt-0.5 text-xs text-slate-600">
                Mendukung CSV satu kolom maupun multi-kolom dengan header{' '}
                <code className="rounded bg-slate-200/80 px-1 font-mono">title</code> atau{' '}
                <code className="rounded bg-slate-200/80 px-1 font-mono">judul</code>.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <input
              ref={fileInputRef}
              id="batch-csv-upload"
              type="file"
              accept=".csv,text/csv"
              onChange={handleFileChange}
              className="sr-only"
            />
            <label
              htmlFor="batch-csv-upload"
              className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800 transition hover:bg-slate-100"
            >
              <Upload className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Pilih Berkas CSV</span>
            </label>
            {rawText.length > 0 && (
              <button
                type="button"
                onClick={() => {
                  setRawText('');
                  setUploadedFileName(null);
                  setCsvNotice(null);
                  setLocalError(null);
                }}
                className="inline-flex items-center gap-1 rounded border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-600 transition hover:bg-slate-100 hover:text-slate-900"
              >
                <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Bersihkan</span>
              </button>
            )}
          </div>
        </div>

        {(uploadedFileName || csvNotice) && (
          <p className="mt-2.5 border-t border-slate-200 pt-2 text-xs text-slate-700">
            {uploadedFileName && (
              <span className="font-mono font-semibold text-slate-900">{uploadedFileName}: </span>
            )}
            <span>{csvNotice}</span>
          </p>
        )}
      </div>

      <div>
        <div className="flex items-center justify-between gap-2">
          <label htmlFor="batch-titles-textarea" className="text-xs font-semibold text-slate-800">
            Daftar Judul Berita (Satu Judul per Baris)
          </label>
          <span className="font-mono text-xs tabular-nums text-slate-600">
            {parsed.titles.length} / 100 judul siap diuji
          </span>
        </div>
        <textarea
          id="batch-titles-textarea"
          rows={6}
          value={rawText}
          onChange={(e) => setRawText(e.target.value)}
          placeholder={
            'Bank Indonesia Pertahankan Suku Bunga Acuan di Level 5,75 Persen\nWaduh! Begini Potret Terbaru Rumah Mewah Artis Ini yang Bikin Melongo!\nBelum Otomatis Jadi PNS, Ini 5 Tahapan Setelah Lolos CPNS 2026'
          }
          className="mt-1.5 w-full rounded border border-slate-300 bg-white px-3 py-2 text-sm leading-relaxed text-slate-900 placeholder:text-slate-400 focus:border-[#1E3A8A] focus:outline-none"
        />
        {parsed.truncatedFromCount !== null && (
          <p className="mt-1 flex items-center gap-1.5 text-xs text-amber-800">
            <AlertTriangle className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span>
              Terdeteksi {parsed.truncatedFromCount} baris; sesuai batas kontrak API, 100 judul
              pertama yang akan diproses.
            </span>
          </p>
        )}
      </div>

      <label className="flex items-center gap-2 text-xs text-slate-700">
        <input
          type="checkbox"
          checked={saveHistory}
          onChange={(e) => setSaveHistory(e.target.checked)}
          className="h-4 w-4 rounded border-slate-300 text-[#1E3A8A] focus:ring-[#1E3A8A]"
        />
        <span>Simpan seluruh item pemeriksaan massal ke arsip riwayat SQLite</span>
      </label>

      {localError && (
        <p role="alert" className="rounded border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">
          {localError}
        </p>
      )}

      <button
        type="submit"
        disabled={isLoading}
        className="inline-flex w-full items-center justify-center gap-2 rounded bg-[#0F172A] px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-[#1E3A8A] disabled:opacity-50 sm:w-auto"
      >
        <Play className="h-4 w-4" aria-hidden="true" />
        <span>{isLoading ? 'Memproses Batch Vektorisasi...' : 'Jalankan Audit Batch CSV'}</span>
      </button>
    </form>
  );
}
