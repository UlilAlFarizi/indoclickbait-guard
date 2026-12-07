import { Check, Highlighter } from 'lucide-react';

interface HighlightedHeadlineProps {
  title: string;
  triggerWords: string[];
}

interface TextSegment {
  text: string;
  highlighted: boolean;
}

function escapeRegExp(input: string): string {
  return input.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

function buildHighlightedSegments(title: string, triggerWords: string[]): TextSegment[] {
  const cleaned = Array.from(
    new Set(triggerWords.map((word) => word.trim()).filter((word) => word.length > 0)),
  ).sort((a, b) => b.length - a.length);

  if (cleaned.length === 0 || !title) {
    return [{ text: title, highlighted: false }];
  }

  const pattern = new RegExp(`(${cleaned.map(escapeRegExp).join('|')})`, 'gi');
  const parts = title.split(pattern).filter((part) => part.length > 0);
  const lowerSet = new Set(cleaned.map((item) => item.toLowerCase()));

  return parts.map((part) => ({
    text: part,
    highlighted: lowerSet.has(part.toLowerCase()),
  }));
}

export function HighlightedHeadline({ title, triggerWords }: HighlightedHeadlineProps) {
  const segments = buildHighlightedSegments(title, triggerWords);

  return (
    <div className="space-y-3">
      <div>
        <span className="text-xs font-semibold tracking-wider text-slate-500 uppercase">
          Pratinjau Judul &amp; Penyorotan Kata Pemicu
        </span>
        <blockquote className="mt-1.5 border-l-2 border-slate-800 pl-3.5 font-serif text-lg leading-snug font-bold text-slate-900 sm:text-xl">
          {segments.map((segment, idx) =>
            segment.highlighted ? (
              <mark
                key={`${idx}-${segment.text}`}
                className="rounded-xs border-b-2 border-amber-500 bg-amber-100/90 px-1 font-bold text-slate-950"
              >
                {segment.text}
              </mark>
            ) : (
              <span key={`${idx}-${segment.text}`}>{segment.text}</span>
            ),
          )}
        </blockquote>
      </div>

      <div className="flex flex-wrap items-center gap-2 pt-1">
        <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-700">
          <Highlighter className="h-3.5 w-3.5 text-amber-700" aria-hidden="true" />
          <span>Explainable Highlight:</span>
        </span>

        {triggerWords.length > 0 ? (
          triggerWords.map((word) => (
            <span
              key={word}
              className="inline-flex items-center rounded border border-amber-300 bg-amber-50 px-2 py-0.5 font-mono text-xs font-medium text-amber-950"
            >
              {word}
            </span>
          ))
        ) : (
          <span className="inline-flex items-center gap-1 text-xs text-emerald-800">
            <Check className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Tidak ditemukan kata atau frasa pemicu sensasional pada judul ini.</span>
          </span>
        )}
      </div>
    </div>
  );
}
