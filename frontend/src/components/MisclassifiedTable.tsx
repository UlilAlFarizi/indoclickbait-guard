import type { MisclassifiedSample } from '../types/api';

const HEADERS = ['Error Type', 'Judul Berita', 'Actual Label', 'Predicted Label', 'Score (%)', 'Trigger Words'];
const ERROR_LABELS: Record<string, string> = {
  'False Positive': 'False Positive (FP)',
  'False Negative': 'False Negative (FN)',
};

export function MisclassifiedTable({ samples }: { samples: MisclassifiedSample[] }) {
  return (
    <div className="overflow-x-auto rounded border border-slate-300 bg-white">
      <table className="w-full min-w-176 border-collapse text-left text-xs">
        <caption className="sr-only">Sampel judul yang salah diklasifikasi pada evaluasi 5-Fold</caption>
        <thead className="bg-slate-800 text-slate-100">
          <tr>
            {HEADERS.map((header) => (
              <th key={header} scope="col" className="px-3 py-2 font-semibold whitespace-nowrap">
                {header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {samples.map((sample) => (
            <tr key={`${sample.error_type}-${sample.rank}`} className="border-t border-slate-200 align-top even:bg-slate-50">
              <td className="px-3 py-1.5 font-semibold whitespace-nowrap text-slate-800">
                {ERROR_LABELS[sample.error_type] ?? sample.error_type}
              </td>
              <td className="px-3 py-1.5 font-serif text-sm text-slate-900">{sample.title}</td>
              <td className="px-3 py-1.5 whitespace-nowrap">{sample.actual_label}</td>
              <td className="px-3 py-1.5 whitespace-nowrap">{sample.predicted_label}</td>
              <td className="px-3 py-1.5 tabular-nums">{sample.clickbait_score_pct.toLocaleString('id-ID')}</td>
              <td className="px-3 py-1.5">{sample.trigger_words.length > 0 ? sample.trigger_words.join(', ') : '-'}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
