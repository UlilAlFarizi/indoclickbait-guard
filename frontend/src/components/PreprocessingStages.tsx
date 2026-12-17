import { ArrowDown, FileText, Hash, Layers, ListChecks, Sparkles } from 'lucide-react';
import type { ReactNode } from 'react';
import type { InspectPreprocessingResponse } from '../types/api';

const FEATURE_LABELS: Record<string, string> = {
  jumlah_seru: 'Exclamation Count (!)',
  jumlah_tanya: 'Question Count (?)',
  rasio_all_caps: 'ALL CAPS Ratio',
  panjang_karakter: 'Character Length',
  jumlah_kata: 'Word Count',
  diawali_angka: 'Listicle Leading Number',
  skor_kata_pemicu: 'Trigger Words Score',
};

const nf = (value: number) =>
  value.toLocaleString('id-ID', { maximumFractionDigits: 3 });

function Step({ number, icon, title, hint, children }: {
  number: number;
  icon: ReactNode;
  title: string;
  hint: string;
  children: ReactNode;
}) {
  return (
    <li className="rounded border border-slate-300 bg-white p-4">
      <h3 className="mb-1 flex items-center gap-2 text-sm font-bold text-slate-900">
        <span className="inline-flex h-6 w-6 items-center justify-center rounded bg-[#0F172A] text-xs text-white" aria-hidden="true">
          {number}
        </span>
        <span className="text-[#1E3A8A]" aria-hidden="true">{icon}</span>
        {title}
      </h3>
      <p className="mb-3 text-xs text-slate-600">{hint}</p>
      {children}
    </li>
  );
}

function Arrow() {
  return <ArrowDown className="mx-auto h-4 w-4 text-slate-400" aria-hidden="true" />;
}

export function PreprocessingStages({ result }: { result: InspectPreprocessingResponse }) {
  const summary = result.hybrid_summary;
  const summaryRows: [string, number][] = [
    ['Lexical Features', summary.lexical_dim],
    ['Clean Tokens', summary.token_count],
    ['TF-IDF Word N-Gram (1-2)', summary.word_ngram_unique],
    ['TF-IDF Char N-Gram (3-5)', summary.char_ngram_unique],
    ['Non-Zero Features', summary.estimated_nonzero_features],
  ];
  return (
    <ol className="space-y-2" aria-label="Tahapan NLP Preprocessing">
      <Step number={1} icon={<FileText className="h-4 w-4" />} title="Raw Headline (Pre-Preprocessing)" hint="Judul asli apa adanya sebelum case folding agar kapitalisasi dan tanda baca tidak hilang.">
        <p className="font-serif text-base text-slate-900">{result.raw_title}</p>
      </Step>
      <Arrow />
      <Step number={2} icon={<Layers className="h-4 w-4" />} title="7 Lexical Features" hint="Diekstraksi langsung dari teks mentah sebelum huruf diseragamkan.">
        <dl className="grid grid-cols-2 gap-2 text-xs sm:grid-cols-4">
          {Object.entries(result.lexical_features).map(([key, value]) => (
            <div key={key} className="rounded border border-slate-200 bg-slate-50 px-2 py-1.5">
              <dt className="text-slate-600">{FEATURE_LABELS[key] ?? key}</dt>
              <dd className="text-base font-bold text-slate-900 tabular-nums">{nf(value)}</dd>
            </div>
          ))}
        </dl>
      </Step>
      <Arrow />
      <Step number={3} icon={<Sparkles className="h-4 w-4" />} title="Case Folding, Stopword Filter & Stemming (PySastrawi)" hint="Huruf kecil, pembersihan noise, custom stopword (kata penunjuk dipertahankan), lalu Stemming (PySastrawi).">
        <p className="rounded bg-slate-900 px-3 py-2 text-sm break-words text-slate-100">
          {result.cleaned_stemmed_text || '(kosong)'}
        </p>
      </Step>
      <Arrow />
      <Step number={4} icon={<ListChecks className="h-4 w-4" />} title="Trigger Words (Explainable Highlight)" hint="Frasa pemicu rasa penasaran yang terdeteksi untuk penyorotan Explainable Highlight.">
        {result.trigger_words.length > 0 ? (
          <ul className="flex flex-wrap gap-2">
            {result.trigger_words.map((word) => (
              <li key={word} className="rounded border-b-2 border-amber-500 bg-amber-100/80 px-2 py-0.5 text-xs font-medium text-amber-900">
                {word}
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-xs text-slate-600">Tidak ada Trigger Words yang terdeteksi.</p>
        )}
      </Step>
      <Arrow />
      <Step number={5} icon={<Hash className="h-4 w-4" />} title="Hybrid Feature Vector (Lexical + TF-IDF N-Gram)" hint="Gabungan Lexical Features + TF-IDF Word N-Gram (1-2) + Char N-Gram (3-5) sebelum penyaringan min_df.">
        <dl className="grid grid-cols-2 gap-2 text-xs sm:grid-cols-5">
          {summaryRows.map(([label, value]) => (
            <div key={label} className="rounded border border-slate-200 bg-slate-50 px-2 py-1.5">
              <dt className="text-slate-600">{label}</dt>
              <dd className="text-base font-bold text-slate-900 tabular-nums">{value.toLocaleString('id-ID')}</dd>
            </div>
          ))}
        </dl>
      </Step>
    </ol>
  );
}
