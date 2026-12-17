import { SlidersHorizontal } from 'lucide-react';
import type { LexicalSignals } from '../lib/headlineUtils';

interface LexicalSignalsPanelProps {
  signals: LexicalSignals;
}

interface SignalItem {
  keyName: keyof LexicalSignals;
  label: string;
  formattedValue: string;
  elevated: boolean;
}

export function LexicalSignalsPanel({ signals }: LexicalSignalsPanelProps) {
  const items: SignalItem[] = [
    {
      keyName: 'exclamation_count',
      label: 'Exclamation (!)',
      formattedValue: String(signals.exclamation_count),
      elevated: signals.exclamation_count > 0,
    },
    {
      keyName: 'question_count',
      label: 'Question (?)',
      formattedValue: String(signals.question_count),
      elevated: signals.question_count > 0,
    },
    {
      keyName: 'caps_ratio',
      label: 'ALL CAPS Ratio',
      formattedValue: `${signals.caps_ratio.toFixed(2)} (${(signals.caps_ratio * 100).toFixed(0)}%)`,
      elevated: signals.caps_ratio >= 0.25,
    },
    {
      keyName: 'char_length',
      label: 'Char Length',
      formattedValue: String(signals.char_length),
      elevated: false,
    },
    {
      keyName: 'word_count',
      label: 'Word Count',
      formattedValue: String(signals.word_count),
      elevated: false,
    },
    {
      keyName: 'starts_with_number',
      label: 'Listicle Number',
      formattedValue: signals.starts_with_number === 1 ? '1 (Ya)' : '0 (Tidak)',
      elevated: signals.starts_with_number === 1,
    },
    {
      keyName: 'trigger_score',
      label: 'Trigger Words Score',
      formattedValue: String(signals.trigger_score),
      elevated: signals.trigger_score > 0,
    },
  ];

  return (
    <div className="rounded-lg border border-slate-200 bg-slate-50/70 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <SlidersHorizontal className="h-4 w-4 text-[#1E3A8A]" aria-hidden="true" />
          <h3 className="text-xs font-bold tracking-wider text-slate-700 uppercase">
            7 Lexical Features
          </h3>
        </div>
        <span className="font-mono text-[11px] text-slate-500">
          Raw Text Extraction &bull; Pre-Stemming (PySastrawi)
        </span>
      </div>

      <dl className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-4 lg:grid-cols-7">
        {items.map((item) => (
          <div
            key={item.keyName}
            className={`rounded border px-2.5 py-2 ${
              item.elevated
                ? 'border-amber-300 bg-amber-50/80'
                : 'border-slate-200 bg-white'
            }`}
          >
            <dt className="truncate text-[11px] font-semibold text-slate-700" title={item.label}>
              {item.label}
            </dt>
            <dd
              className={`mt-1 font-mono text-sm font-bold tabular-nums ${
                item.elevated ? 'text-amber-950' : 'text-slate-900'
              }`}
            >
              {item.formattedValue}
            </dd>
            <div
              className="mt-0.5 truncate font-mono text-[10px] text-slate-500"
              title={item.keyName}
            >
              {item.keyName}
            </div>
          </div>
        ))}
      </dl>
    </div>
  );
}
