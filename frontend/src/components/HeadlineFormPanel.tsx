import { useState } from 'react';
import { BookmarkCheck, Loader2, RotateCcw, Scissors, SearchCheck } from 'lucide-react';
import { sanitizePromoHeadline } from '../lib/headlineUtils';

interface PresetExample {
  label: string;
  title: string;
  body: string;
}

const HEADLINE_PRESETS: PresetExample[] = [
  {
    label: 'Contoh Berita Lugas',
    title: 'Pemerintah Ajukan PMN Rp11,47 T, Danai KRL hingga Proyek Mobnas',
    body: 'Pemerintah resmi mengajukan Penyertaan Modal Negara sebesar Rp11,47 triliun dalam rapat kerja bersama DPR untuk membiayai pengadaan rangkaian KRL Jabodetabek serta pengembangan infrastruktur proyek mobil nasional secara bertahap.',
  },
  {
    label: 'Contoh Clickbait Eksplisit',
    title: 'Ternyata Ini Rahasia Timnas Indonesia Menang Telak, Nomor 3 Bikin Kaget!',
    body: 'Timnas Indonesia meraih kemenangan tiga gol tanpa balas berkat strategi pressing tinggi, kedisiplinan lini pertahanan, serta efektivitas penyelesaian akhir sejak babak pertama.',
  },
  {
    label: 'Contoh Soft Clickbait 2026',
    title: 'Bagaimana CAT CPNS mendeteksi kecurangan? Ini 5 mekanismenya',
    body: 'Sistem Computer Assisted Test Badan Kepegawaian Negara menerapkan verifikasi wajah berlapis, penguncian peramban ujian, pemantauan anomali waktu jawab, serta audit log server terpusat selama seleksi CPNS berlangsung.',
  },
];

interface HeadlineFormPanelProps {
  isLoading: boolean;
  onValidationError: (msg: string | null) => void;
  onSubmitHeadline: (title: string, body: string | null) => Promise<void>;
}

export function HeadlineFormPanel({
  isLoading,
  onValidationError,
  onSubmitHeadline,
}: HeadlineFormPanelProps) {
  const [titleInput, setTitleInput] = useState('');
  const [bodyInput, setBodyInput] = useState('');
  const [undoOriginalTitle, setUndoOriginalTitle] = useState<string | null>(null);
  const [bypassOriginalTitle, setBypassOriginalTitle] = useState<string | null>(null);

  function handleTitleChange(nextRawValue: string) {
    if (bypassOriginalTitle && nextRawValue === bypassOriginalTitle) {
      setTitleInput(nextRawValue);
      return;
    }

    const isBulkInsertion = nextRawValue.length - titleInput.length > 10;
    if (isBulkInsertion) {
      const sanitized = sanitizePromoHeadline(nextRawValue);
      if (sanitized.wasCleaned) {
        setTitleInput(sanitized.cleaned);
        setUndoOriginalTitle(sanitized.original);
        setBypassOriginalTitle(null);
        return;
      }
    }

    setTitleInput(nextRawValue);
    if (undoOriginalTitle) {
      setUndoOriginalTitle(null);
    }
  }

  function handleTitlePaste(e: React.ClipboardEvent<HTMLInputElement>) {
    const pasted = e.clipboardData.getData('text');
    if (!pasted) return;

    const inputEl = e.currentTarget;
    const start = inputEl.selectionStart ?? titleInput.length;
    const end = inputEl.selectionEnd ?? titleInput.length;
    const combined = `${titleInput.slice(0, start)}${pasted}${titleInput.slice(end)}`;

    const sanitized = sanitizePromoHeadline(combined);
    if (sanitized.wasCleaned) {
      e.preventDefault();
      onValidationError(null);
      setTitleInput(sanitized.cleaned);
      setUndoOriginalTitle(sanitized.original);
      setBypassOriginalTitle(null);
    }
  }

  function handleUndoClean() {
    if (!undoOriginalTitle) return;
    setTitleInput(undoOriginalTitle);
    setBypassOriginalTitle(undoOriginalTitle);
    setUndoOriginalTitle(null);
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    onValidationError(null);
    const trimmed = titleInput.trim();
    if (trimmed.length < 3 || trimmed.length > 500) {
      onValidationError('Judul berita wajib diisi antara 3 hingga 500 karakter.');
      return;
    }
    await onSubmitHeadline(trimmed, bodyInput.trim().length > 0 ? bodyInput.trim() : null);
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div>
        <div className="flex items-center justify-between gap-2">
          <label htmlFor="headline-input" className="text-xs font-bold text-slate-800">
            Judul Berita yang Diperiksa <span className="text-red-700">*</span>
          </label>
          <span className="font-mono text-xs tabular-nums text-slate-500">
            {titleInput.trim().length}/500
          </span>
        </div>
        <input
          id="headline-input"
          type="text"
          maxLength={500}
          value={titleInput}
          onPaste={handleTitlePaste}
          onChange={(e) => handleTitleChange(e.target.value)}
          placeholder="Tempelkan judul berita portal online Indonesia di sini..."
          className="mt-1.5 w-full rounded border border-slate-300 bg-white px-3.5 py-2.5 font-serif text-sm text-slate-900 placeholder:font-sans placeholder:text-slate-400 focus:border-[#1E3A8A] focus:outline-none sm:text-base"
        />

        {undoOriginalTitle && (
          <div
            role="status"
            aria-live="polite"
            className="mt-2 flex flex-wrap items-center justify-between gap-2 rounded border border-blue-200 bg-blue-50/70 px-3 py-1.5 text-xs text-slate-800"
          >
            <span className="inline-flex items-center gap-1.5">
              <Scissors className="h-3.5 w-3.5 shrink-0 text-[#1E3A8A]" aria-hidden="true" />
              <span>Teks promosi bawaan portal berita otomatis dipangkas dari judul.</span>
            </span>
            <button
              type="button"
              onClick={handleUndoClean}
              className="inline-flex items-center gap-1 rounded border border-slate-300 bg-white px-2 py-0.5 text-xs font-semibold text-[#1E3A8A] transition hover:border-[#1E3A8A] hover:bg-slate-50"
            >
              <RotateCcw className="h-3 w-3" aria-hidden="true" />
              <span>Urungkan</span>
            </button>
          </div>
        )}

        <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
          <span className="mr-1 inline-flex items-center gap-1 text-xs font-medium text-slate-500">
            <BookmarkCheck className="h-3.5 w-3.5 text-slate-500" aria-hidden="true" />
            <span>Uji Cepat:</span>
          </span>
          {HEADLINE_PRESETS.map((preset) => (
            <button
              key={preset.label}
              type="button"
              onClick={() => {
                onValidationError(null);
                setUndoOriginalTitle(null);
                setBypassOriginalTitle(null);
                setTitleInput(preset.title);
                setBodyInput(preset.body);
              }}
              className="rounded border border-slate-300 bg-slate-50 px-2.5 py-1 text-xs font-semibold text-slate-700 transition hover:border-[#1E3A8A] hover:bg-blue-50/50 hover:text-[#0F172A]"
            >
              {preset.label}
            </button>
          ))}
        </div>
      </div>

      <div>
        <label htmlFor="body-input" className="block text-xs font-bold text-slate-800">
          Paragraf Isi Berita{' '}
          <span className="font-normal text-slate-500">
            (Opsional — untuk mengukur Cosine Similarity Judul–Isi)
          </span>
        </label>
        <textarea
          id="body-input"
          rows={4}
          maxLength={50000}
          value={bodyInput}
          onChange={(e) => setBodyInput(e.target.value)}
          placeholder="Tempelkan paragraf isi berita apabila ingin menguji keselarasan judul dengan isi artikel..."
          className="mt-1.5 w-full rounded border border-slate-300 bg-white px-3.5 py-2 text-sm leading-relaxed text-slate-900 placeholder:text-slate-400 focus:border-[#1E3A8A] focus:outline-none"
        />
      </div>

      <button
        type="submit"
        disabled={isLoading}
        className="inline-flex w-full items-center justify-center gap-2 rounded bg-[#0F172A] px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-[#1E3A8A] disabled:opacity-50 sm:w-auto"
      >
        {isLoading ? (
          <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
        ) : (
          <SearchCheck className="h-4 w-4" aria-hidden="true" />
        )}
        <span>{isLoading ? 'Menganalisis Judul...' : 'Periksa Judul Berita'}</span>
      </button>
    </form>
  );
}
