import { useEffect, useMemo, useState } from 'react';
import { Check, Copy, FileCheck2 } from 'lucide-react';
import { computeLexicalSignals, formatAnalysisSummary } from '../lib/headlineUtils';
import type { SingleAnalysisResult, SourceType } from '../types/api';
import { ClickbaitMeter } from './ClickbaitMeter';
import { FeedbackPanel } from './FeedbackPanel';
import { HighlightedHeadline } from './HighlightedHeadline';
import { LexicalSignalsPanel } from './LexicalSignalsPanel';
import { getRiskVisualTone, RiskBadge } from './RiskBadge';
import { SimilarityComparison } from './SimilarityComparison';
import { SpotlightCard } from './SpotlightCard';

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

async function copyTextToClipboard(text: string): Promise<boolean> {
  if (typeof navigator !== 'undefined' && navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      // Lanjut ke fallback elemen textarea apabila izin clipboard dibatasi
    }
  }

  if (typeof document === 'undefined') return false;
  const textarea = document.createElement('textarea');
  textarea.value = text;
  textarea.setAttribute('readonly', 'true');
  textarea.style.position = 'fixed';
  textarea.style.opacity = '0';
  document.body.appendChild(textarea);
  textarea.select();
  const ok = document.execCommand('copy');
  document.body.removeChild(textarea);
  return ok;
}

export function ResultCard({ result }: ResultCardProps) {
  const [copied, setCopied] = useState(false);
  const tone = getRiskVisualTone(result.risk_category);

  const lexicalSignals = useMemo(
    () => computeLexicalSignals(result.title, result.trigger_words),
    [result.title, result.trigger_words],
  );

  useEffect(() => {
    setCopied(false);
  }, [result.id, result.title]);

  async function handleCopySummary() {
    const summaryText = formatAnalysisSummary(result, lexicalSignals);
    const success = await copyTextToClipboard(summaryText);
    if (success) {
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2200);
    }
  }

  return (
    <SpotlightCard
      as="section"
      ariaLabelledBy="analysis-result-heading"
      contentClassName="space-y-5"
      className={`rounded-lg border border-slate-200 border-t-4 ${tone.topBorderClass} bg-white p-5 shadow-xs transition-colors duration-300`}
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

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={handleCopySummary}
            aria-live="polite"
            className={`inline-flex items-center gap-1.5 rounded border px-2.5 py-1 text-xs font-semibold transition ${
              copied
                ? 'border-emerald-300 bg-emerald-50 text-emerald-900'
                : 'border-slate-300 bg-slate-50 text-slate-700 hover:border-[#1E3A8A] hover:bg-blue-50/50 hover:text-[#0F172A]'
            }`}
          >
            {copied ? (
              <Check className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
            ) : (
              <Copy className="h-3.5 w-3.5 text-slate-600" aria-hidden="true" />
            )}
            <span>{copied ? 'Ringkasan Tersalin' : 'Salin Ringkasan'}</span>
          </button>
          <RiskBadge category={result.risk_category} />
        </div>
      </div>

      <HighlightedHeadline title={result.title} triggerWords={result.trigger_words} />

      <ClickbaitMeter
        score={result.clickbait_score}
        riskCategory={result.risk_category}
        label={result.label}
      />

      <LexicalSignalsPanel signals={lexicalSignals} />

      <SimilarityComparison result={result} />

      <FeedbackPanel
        analysisId={result.id}
        title={result.title}
        predicted={result.label}
      />
    </SpotlightCard>
  );
}
