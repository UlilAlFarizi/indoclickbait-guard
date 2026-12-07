import { FileCheck2 } from 'lucide-react';
import type { SingleAnalysisResult, SourceType } from '../types/api';
import { ClickbaitMeter } from './ClickbaitMeter';
import { FeedbackPanel } from './FeedbackPanel';
import { HighlightedHeadline } from './HighlightedHeadline';
import { getRiskVisualTone, RiskBadge } from './RiskBadge';
import { SimilarityComparison } from './SimilarityComparison';

interface ResultCardProps {
  result: SingleAnalysisResult;
}

const SOURCE_LABELS: Record<SourceType, string> = {
  direct: 'Input Judul & Teks',
  url: 'Ekstraksi Tautan Berita',
  batch: 'Arsip Pemeriksaan Massal',
};

function formatTimestampId(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleString('id-ID', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function ResultCard({ result }: ResultCardProps) {
  const tone = getRiskVisualTone(result.risk_category);

  return (
    <section
      aria-labelledby="analysis-result-heading"
      className={`rounded-lg border border-slate-200 border-l-4 ${tone.accentBorderClass} bg-white p-5 shadow-xs space-y-5`}
    >
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-3.5">
        <div className="flex items-center gap-2">
          <FileCheck2 className="h-5 w-5 text-[#1E3A8A]" aria-hidden="true" />
          <div>
            <h2 id="analysis-result-heading" className="text-sm font-bold text-slate-900">
              Lembar Hasil Pemeriksaan Redaksi
            </h2>
            <p className="text-xs text-slate-500">
              Kanal: {SOURCE_LABELS[result.source_type]} &bull;{' '}
              <span className="font-mono tabular-nums">{formatTimestampId(result.created_at)}</span>
            </p>
          </div>
        </div>
        <RiskBadge category={result.risk_category} />
      </div>

      <HighlightedHeadline title={result.title} triggerWords={result.trigger_words} />

      <ClickbaitMeter
        score={result.clickbait_score}
        riskCategory={result.risk_category}
        label={result.label}
      />

      <SimilarityComparison result={result} />

      <FeedbackPanel
        analysisId={result.id}
        title={result.title}
        predicted={result.label}
      />
    </section>
  );
}
