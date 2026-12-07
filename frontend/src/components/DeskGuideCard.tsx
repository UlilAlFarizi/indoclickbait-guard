import { BookOpenCheck, Gauge, Highlighter, Scale } from 'lucide-react';

export function DeskGuideCard() {
  return (
    <section
      aria-labelledby="desk-guide-heading"
      className="rounded-lg border border-slate-200 bg-white p-6 shadow-xs space-y-4"
    >
      <div className="flex items-center gap-2 border-b border-slate-200 pb-3">
        <BookOpenCheck className="h-5 w-5 text-[#1E3A8A]" aria-hidden="true" />
        <h2 id="desk-guide-heading" className="font-serif text-base font-bold text-slate-900">
          Panduan Pembacaan Meja Verifikasi
        </h2>
      </div>
      <p className="text-sm leading-relaxed text-slate-600">
        Pilih salah satu mode pemeriksaan di panel kiri atau gunakan tombol{' '}
        <strong className="font-semibold text-slate-800">Uji Cepat</strong> pada tab{' '}
        <strong className="font-semibold text-slate-800">Cek Judul</strong> untuk memuat lembar
        analisis lengkap.
      </p>
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3 text-xs">
        <div className="rounded border border-slate-200 bg-slate-50 p-3.5 space-y-1.5">
          <div className="flex items-center gap-1.5 font-bold text-slate-800">
            <Gauge className="h-4 w-4 text-[#1E3A8A]" aria-hidden="true" />
            <span>Clickbait Meter</span>
          </div>
          <p className="leading-relaxed text-slate-600">
            Skor probabilitas <span className="font-mono">0–100%</span> dengan ambang{' '}
            <span className="font-mono">&lt;50%</span> Informatif,{' '}
            <span className="font-mono">50–74,99%</span> Ringan, dan{' '}
            <span className="font-mono">&ge;75%</span> Tinggi.
          </p>
        </div>
        <div className="rounded border border-slate-200 bg-slate-50 p-3.5 space-y-1.5">
          <div className="flex items-center gap-1.5 font-bold text-slate-800">
            <Highlighter className="h-4 w-4 text-amber-700" aria-hidden="true" />
            <span>Explainable Highlight</span>
          </div>
          <p className="leading-relaxed text-slate-600">
            Menyorot kata penunjuk, hiperbola, atau struktur daftar angka (*listicle*) pemicu rasa
            penasaran di dalam judul.
          </p>
        </div>
        <div className="rounded border border-slate-200 bg-slate-50 p-3.5 space-y-1.5">
          <div className="flex items-center gap-1.5 font-bold text-slate-800">
            <Scale className="h-4 w-4 text-emerald-700" aria-hidden="true" />
            <span>Cosine Similarity</span>
          </div>
          <p className="leading-relaxed text-slate-600">
            Mengukur keselarasan vektor TF-IDF antara klaim judul dan isi artikel serta kedekatan
            terhadap bank pola clickbait.
          </p>
        </div>
      </div>
    </section>
  );
}
