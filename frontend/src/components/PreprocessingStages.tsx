import { ArrowDown, FileText, Hash, Layers, ListChecks, Sparkles } from 'lucide-react';
import type { ReactNode } from 'react';
import type { InspectPreprocessingResponse } from '../types/api';

const FEATURE_LABELS: Record<string, string> = {
  jumlah_seru: 'Jumlah tanda seru (!)',
  jumlah_tanya: 'Jumlah tanda tanya (?)',
  rasio_all_caps: 'Rasio kata HURUF KAPITAL',
  panjang_karakter: 'Panjang karakter',
  jumlah_kata: 'Jumlah kata',
  diawali_angka: 'Diawali angka (listicle)',
  skor_kata_pemicu: 'Skor kata pemicu',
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
    ['Fitur leksikal', summary.lexical_dim],
    ['Token bersih', summary.token_count],
    ['N-gram Word 1-2 (unik)', summary.word_ngram_unique],
    ['N-gram Char 3-5 (unik)', summary.char_ngram_unique],
    ['Perkiraan fitur non-nol', summary.estimated_nonzero_features],
  ];
  return (
    <ol className="space-y-2" aria-label="Tahapan transformasi teks">
      <Step number={1} icon={<FileText className="h-4 w-4" />} title="Teks Mentah" hint="Judul apa adanya, sebelum case folding.">
        <p className="font-serif text-base text-slate-900">{result.raw_title}</p>
      </Step>
      <Arrow />
      <Step number={2} icon={<Layers className="h-4 w-4" />} title="7 Fitur Leksikal" hint="Diekstraksi dari teks mentah sebelum huruf diseragamkan.">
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
      <Step number={3} icon={<Sparkles className="h-4 w-4" />} title="Teks Bersih & Stem" hint="Huruf kecil, tanda baca dibuang, stopword dibuang (kata penunjuk dipertahankan), lalu stemming PySastrawi.">
        <p className="rounded bg-slate-900 px-3 py-2 text-sm break-words text-slate-100">
          {result.cleaned_stemmed_text || '(kosong)'}
        </p>
      </Step>
      <Arrow />
      <Step number={4} icon={<ListChecks className="h-4 w-4" />} title="Kata Pemicu" hint="Frasa pemicu rasa penasaran yang terdeteksi pada teks mentah.">
        {result.trigger_words.length > 0 ? (
          <ul className="flex flex-wrap gap-2">
            {result.trigger_words.map((word) => (
              <li key={word} className="rounded border-b-2 border-amber-500 bg-amber-100/80 px-2 py-0.5 text-xs font-medium text-amber-900">
                {word}
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-xs text-slate-600">Tidak ada kata pemicu yang terdeteksi.</p>
        )}
      </Step>
      <Arrow />
      <Step number={5} icon={<Hash className="h-4 w-4" />} title="Ringkasan Fitur Hibrida" hint="Gabungan leksikal + TF-IDF Word 1-2 + TF-IDF Char 3-5. Angka non-nol adalah batas atas sebelum penyaringan min_df.">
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
