import { Clock, Database, ExternalLink, FileText, Globe, Scale } from 'lucide-react';
import type { SingleAnalysisResult } from '../types/api';
import { CountUp } from './CountUp';

interface SimilarityComparisonProps {
  result: SingleAnalysisResult;
}

function describeBodySimilarity(value: number): {
  statusLabel: string;
  barClass: string;
  badgeClass: string;
  explanation: string;
} {
  if (value >= 0.35) {
    return {
      statusLabel: 'Koherensi Kuat',
      barClass: 'bg-emerald-700',
      badgeClass: 'bg-emerald-50 text-emerald-900 border-emerald-300',
      explanation: 'Kosakata inti judul selaras baik dengan pemaparan fakta pada isi artikel.',
    };
  }
  if (value >= 0.18) {
    return {
      statusLabel: 'Koherensi Sedang',
      barClass: 'bg-amber-600',
      badgeClass: 'bg-amber-50 text-amber-900 border-amber-300',
      explanation: 'Judul mewakili sebagian isi berita, namun terdapat pergeseran fokus kata kunci.',
    };
  }
  return {
    statusLabel: 'Koherensi Rendah',
    barClass: 'bg-red-700',
    badgeClass: 'bg-red-50 text-red-900 border-red-300',
    explanation: 'Kesenjangan leksikal lebar antara klaim pada judul dan pembahasan isi berita.',
  };
}

export function SimilarityComparison({ result }: SimilarityComparisonProps) {
  const bodySim = result.body_similarity;
  const patternSim = result.pattern_similarity;
  const bodyMeta = bodySim !== null ? describeBodySimilarity(bodySim) : null;

  const sourceUrl = 'source_url' in result ? result.source_url : null;
  const sourceDomain = 'source_domain' in result ? result.source_domain : null;
  const bodyExcerpt = 'body_excerpt' in result ? result.body_excerpt : null;
  const scrapeTimeMs = 'scrape_time_ms' in result ? result.scrape_time_ms : null;

  return (
    <div className="space-y-3">
      <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <div className="flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 text-xs font-bold tracking-wider text-slate-700 uppercase">
              <Scale className="h-4 w-4 text-[#1E3A8A]" aria-hidden="true" />
              <span>Headline-to-Body Cosine Similarity</span>
            </span>
            {bodyMeta && (
              <span
                className={`rounded border px-2 py-0.5 text-[11px] font-semibold ${bodyMeta.badgeClass}`}
              >
                {bodyMeta.statusLabel}
              </span>
            )}
          </div>

          {bodySim !== null && bodyMeta ? (
            <div className="mt-3 space-y-2">
              <div className="flex items-baseline justify-between">
                <span className="font-mono text-2xl font-bold tabular-nums text-slate-900">
                  <CountUp to={bodySim} decimals={4} locale="dot" />
                </span>
                <span className="font-mono text-xs tabular-nums text-slate-600">
                  (<CountUp to={bodySim * 100} decimals={1} locale="dot" suffix="%" /> TF-IDF alignment)
                </span>
              </div>
              <div className="h-2.5 w-full overflow-hidden rounded-sm bg-slate-100 border border-slate-200">
                <div
                  className={`h-full transition-all duration-300 ${bodyMeta.barClass}`}
                  style={{ width: `${Math.min(100, Math.max(0, bodySim * 100))}%` }}
                />
              </div>
              <p className="text-xs leading-relaxed text-slate-600">{bodyMeta.explanation}</p>
            </div>
          ) : (
            <p className="mt-3 text-xs leading-relaxed text-slate-600">
              Teks isi berita tidak disertakan pada pemeriksaan ini. Sertakan paragraf isi pada mode{' '}
              <strong className="font-semibold text-slate-800">Cek Judul</strong> atau gunakan mode{' '}
              <strong className="font-semibold text-slate-800">Cek URL</strong> untuk menghitung
              koherensi judul terhadap isi.
            </p>
          )}
        </div>

        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <div className="flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 text-xs font-bold tracking-wider text-slate-700 uppercase">
              <Database className="h-4 w-4 text-slate-700" aria-hidden="true" />
              <span>Pattern Memory Cosine Similarity</span>
            </span>
            <span className="font-mono text-[11px] font-medium text-slate-500">Pattern Memory (k = 3.313)</span>
          </div>

          <div className="mt-3 space-y-2">
            <div className="flex items-baseline justify-between">
              <span className="font-mono text-2xl font-bold tabular-nums text-slate-900">
                <CountUp to={patternSim} decimals={4} locale="dot" />
              </span>
              <span className="font-mono text-xs tabular-nums text-slate-600">
                (<CountUp to={patternSim * 100} decimals={1} locale="dot" suffix="%" /> kemiripan maksimum)
              </span>
            </div>
            <div className="h-2.5 w-full overflow-hidden rounded-sm bg-slate-100 border border-slate-200">
              <div
                className="h-full bg-[#1E3A8A] transition-all duration-300"
                style={{ width: `${Math.min(100, Math.max(0, patternSim * 100))}%` }}
              />
            </div>
            <p className="text-xs leading-relaxed text-slate-600">
              Kedekatan kosinus tertinggi judul terhadap bank memori pola judul clickbait pada
              korpus terverifikasi CLICK-ID.
            </p>
          </div>
        </div>
      </div>

      {(sourceUrl || bodyExcerpt) && (
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-3.5 text-xs text-slate-700 space-y-2">
          {sourceUrl && (
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="inline-flex items-center gap-1.5 font-semibold text-slate-800">
                <Globe className="h-3.5 w-3.5 text-[#1E3A8A]" aria-hidden="true" />
                <span>Sumber Portal: {sourceDomain ?? 'Portal Berita'}</span>
              </span>
              <a
                href={sourceUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 font-medium text-[#1E3A8A] underline underline-offset-2 hover:text-slate-900"
              >
                <span>Buka Artikel Asli</span>
                <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
              </a>
            </div>
          )}
          {bodyExcerpt && (
            <div className="flex items-start gap-2 border-t border-slate-200 pt-2 text-slate-600">
              <FileText className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-500" aria-hidden="true" />
              <p className="leading-relaxed">
                <span className="font-semibold text-slate-700">Cuplikan Isi: </span>
                {bodyExcerpt}
              </p>
            </div>
          )}
        </div>
      )}

      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-500">
        <span className="inline-flex items-center gap-1 font-mono tabular-nums">
          <Clock className="h-3.5 w-3.5" aria-hidden="true" />
          <span>ML Inference Latency: {result.inference_time_ms.toFixed(2)} ms</span>
        </span>
        {scrapeTimeMs !== null && (
          <span className="font-mono tabular-nums">
            Scraper Latency (Anti-SSRF): {scrapeTimeMs.toFixed(2)} ms
          </span>
        )}
        <span className="font-mono tabular-nums">Record ID: #{result.id}</span>
      </div>
    </div>
  );
}
