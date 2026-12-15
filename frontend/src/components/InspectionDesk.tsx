import { useRef, useState } from 'react';
import {
  AlertCircle,
  AlertTriangle,
  FileSpreadsheet,
  FileText,
  Link2,
  Loader2,
} from 'lucide-react';
import { checkPortalHomepageUrl } from '../lib/headlineUtils';
import { BatchCsvPanel } from './BatchCsvPanel';
import { HeadlineFormPanel } from './HeadlineFormPanel';

export type InspectionMode = 'title' | 'url' | 'batch';

interface InspectionDeskProps {
  mode: InspectionMode;
  onModeChange: (nextMode: InspectionMode) => void;
  isLoading: boolean;
  errorMessage: string | null;
  onSubmitHeadline: (title: string, body: string | null) => Promise<void>;
  onSubmitUrl: (url: string) => Promise<void>;
  onSubmitBatch: (titles: string[], saveHistory: boolean) => Promise<void>;
}

const TABS: { id: InspectionMode; label: string; icon: typeof FileText }[] = [
  { id: 'title', label: 'Cek Judul', icon: FileText },
  { id: 'url', label: 'Cek URL', icon: Link2 },
  { id: 'batch', label: 'Batch CSV', icon: FileSpreadsheet },
];

export function InspectionDesk({
  mode,
  onModeChange,
  isLoading,
  errorMessage,
  onSubmitHeadline,
  onSubmitUrl,
  onSubmitBatch,
}: InspectionDeskProps) {
  const tabRefs = useRef<(HTMLButtonElement | null)[]>([]);
  const [urlInput, setUrlInput] = useState('');
  const [validationError, setValidationError] = useState<string | null>(null);

  const homepageCheck = checkPortalHomepageUrl(urlInput);

  function handleTabKeyDown(e: React.KeyboardEvent, index: number) {
    let nextIndex: number | null = null;
    if (e.key === 'ArrowRight') nextIndex = (index + 1) % TABS.length;
    if (e.key === 'ArrowLeft') nextIndex = (index - 1 + TABS.length) % TABS.length;
    if (e.key === 'Home') nextIndex = 0;
    if (e.key === 'End') nextIndex = TABS.length - 1;

    if (nextIndex !== null) {
      e.preventDefault();
      onModeChange(TABS[nextIndex].id);
      tabRefs.current[nextIndex]?.focus();
    }
  }

  async function handleUrlSubmit(e: React.FormEvent) {
    e.preventDefault();
    setValidationError(null);
    const trimmed = urlInput.trim();
    if (!/^https?:\/\/.+/i.test(trimmed)) {
      setValidationError(
        'Masukkan tautan artikel berita lengkap dengan awalan http:// atau https://.',
      );
      return;
    }
    await onSubmitUrl(trimmed);
  }

  const displayedError = validationError ?? errorMessage;

  return (
    <section
      aria-label="Meja Input Pemeriksaan Berita"
      className="rounded-lg border border-slate-200 bg-white shadow-xs"
    >
      <div
        role="tablist"
        aria-label="Pilih mode pemeriksaan clickbait"
        className="grid grid-cols-3 border-b border-slate-200 bg-slate-50/90"
      >
        {TABS.map((tab, idx) => {
          const Icon = tab.icon;
          const isActive = mode === tab.id;
          return (
            <button
              key={tab.id}
              ref={(el) => {
                tabRefs.current[idx] = el;
              }}
              id={`tab-${tab.id}`}
              type="button"
              role="tab"
              aria-selected={isActive}
              aria-controls={`panel-${tab.id}`}
              tabIndex={isActive ? 0 : -1}
              onClick={() => {
                setValidationError(null);
                onModeChange(tab.id);
              }}
              onKeyDown={(e) => handleTabKeyDown(e, idx)}
              className={`flex items-center justify-center gap-2 border-b-2 px-3 py-3 text-xs font-bold transition sm:text-sm ${
                isActive
                  ? 'border-[#1E3A8A] bg-white text-[#0F172A]'
                  : 'border-transparent text-slate-600 hover:bg-slate-100 hover:text-slate-900'
              }`}
            >
              <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      <div className="p-5">
        {mode === 'title' && (
          <div id="panel-title" role="tabpanel" aria-labelledby="tab-title">
            <HeadlineFormPanel
              isLoading={isLoading}
              onValidationError={setValidationError}
              onSubmitHeadline={onSubmitHeadline}
            />
          </div>
        )}

        {mode === 'url' && (
          <div id="panel-url" role="tabpanel" aria-labelledby="tab-url">
            <form onSubmit={handleUrlSubmit} className="space-y-4">
              <div>
                <label htmlFor="url-input" className="block text-xs font-bold text-slate-800">
                  Tautan Artikel Portal Berita Publik <span className="text-red-700">*</span>
                </label>
                <input
                  id="url-input"
                  type="url"
                  maxLength={2048}
                  value={urlInput}
                  onChange={(e) => setUrlInput(e.target.value)}
                  placeholder="https://nasional.kompas.com/read/..."
                  className="mt-1.5 w-full rounded border border-slate-300 bg-white px-3.5 py-2.5 font-mono text-xs text-slate-900 placeholder:font-sans placeholder:text-slate-400 focus:border-[#1E3A8A] focus:outline-none sm:text-sm"
                />

                {homepageCheck.isHomepage && (
                  <div
                    role="status"
                    aria-live="polite"
                    className="mt-2 flex items-start gap-2 rounded border border-amber-300 bg-amber-50/90 p-2.5 text-xs text-amber-950"
                  >
                    <AlertTriangle
                      className="mt-0.5 h-4 w-4 shrink-0 text-amber-700"
                      aria-hidden="true"
                    />
                    <p className="leading-relaxed">
                      <strong className="font-semibold">Tautan Beranda Terdeteksi:</strong> URL{' '}
                      <span className="font-mono font-medium">{homepageCheck.hostname}</span> belum
                      mengarah ke artikel spesifik. Tempelkan tautan berita lengkap (mis.{' '}
                      <span className="font-mono">.../read/...</span>) agar judul dan paragraf isi
                      terbaca akurat.
                    </p>
                  </div>
                )}

                <p className="mt-1.5 text-xs text-slate-600">
                  Sistem akan mengunduh halaman publik, mengekstrak judul beserta paragraf artikel
                  via BeautifulSoup4, lalu menghitung skor clickbait dan koherensi judul–isi.
                </p>
              </div>

              <button
                type="submit"
                disabled={isLoading}
                className="inline-flex w-full items-center justify-center gap-2 rounded bg-[#0F172A] px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-[#1E3A8A] disabled:opacity-50 sm:w-auto"
              >
                {isLoading ? (
                  <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                ) : (
                  <Link2 className="h-4 w-4" aria-hidden="true" />
                )}
                <span>
                  {isLoading ? 'Mengekstrak & Menganalisis URL...' : 'Ekstrak & Periksa URL'}
                </span>
              </button>
            </form>
          </div>
        )}

        {mode === 'batch' && (
          <div id="panel-batch" role="tabpanel" aria-labelledby="tab-batch">
            <BatchCsvPanel isLoading={isLoading} onSubmitBatch={onSubmitBatch} />
          </div>
        )}

        {displayedError && (
          <div
            role="alert"
            className="mt-4 flex items-start gap-2 rounded border border-red-300 bg-red-50 p-3 text-xs text-red-900"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-red-700" aria-hidden="true" />
            <div>
              <p className="font-semibold">Pemeriksaan Tidak Dapat Dilanjutkan</p>
              <p className="mt-0.5">{displayedError}</p>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
