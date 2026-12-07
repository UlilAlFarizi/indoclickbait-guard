import { useEffect, useState } from 'react';
import { AlertCircle, CheckCircle2, MessageSquarePlus, Send } from 'lucide-react';
import { ApiRequestError, submitFeedback } from '../lib/api';
import type { FeedbackResponse, PredictionLabel } from '../types/api';

interface FeedbackPanelProps {
  analysisId: number;
  title: string;
  predicted: PredictionLabel;
}

function makeIdempotencyKey(analysisId: number, actual: PredictionLabel, notes: string): string {
  const normalizedNotes = notes.trim().slice(0, 64);
  const raw = `fb-${analysisId}-${actual}-${normalizedNotes}-${Date.now()}`;
  return raw.replace(/[^a-zA-Z0-9-_]/g, '_').slice(0, 120);
}

export function FeedbackPanel({ analysisId, title, predicted }: FeedbackPanelProps) {
  const oppositeLabel: PredictionLabel = predicted === 'clickbait' ? 'non-clickbait' : 'clickbait';
  const [selectedActual, setSelectedActual] = useState<PredictionLabel>(predicted);
  const [notes, setNotes] = useState('');
  const [idempotencyKey, setIdempotencyKey] = useState(() =>
    makeIdempotencyKey(analysisId, predicted, ''),
  );
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState<FeedbackResponse | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    setSelectedActual(predicted);
    setNotes('');
    setSubmitted(null);
    setErrorMsg(null);
    setIdempotencyKey(makeIdempotencyKey(analysisId, predicted, ''));
  }, [analysisId, predicted]);

  function handleSelectionChange(nextActual: PredictionLabel) {
    setSelectedActual(nextActual);
    setSubmitted(null);
    setErrorMsg(null);
    setIdempotencyKey(makeIdempotencyKey(analysisId, nextActual, notes));
  }

  function handleNotesChange(nextNotes: string) {
    setNotes(nextNotes);
    setIdempotencyKey(makeIdempotencyKey(analysisId, selectedActual, nextNotes));
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setIsSubmitting(true);
    setErrorMsg(null);
    try {
      const response = await submitFeedback(
        {
          title,
          predicted,
          actual: selectedActual,
          analysis_id: analysisId,
          notes: notes.trim() || null,
        },
        idempotencyKey,
      );
      setSubmitted(response);
    } catch (err) {
      if (err instanceof ApiRequestError) {
        setErrorMsg(err.message);
      } else {
        setErrorMsg('Gagal menyimpan umpan balik ke server.');
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="rounded-lg border border-slate-200 bg-slate-50/70 p-4">
      <div className="flex items-center gap-2">
        <MessageSquarePlus className="h-4 w-4 text-slate-700" aria-hidden="true" />
        <h3 className="text-xs font-bold tracking-wider text-slate-700 uppercase">
          Verifikasi &amp; Koreksi Redaktur
        </h3>
      </div>

      {submitted ? (
        <div
          role="status"
          className="mt-3 flex items-start gap-2 rounded border border-emerald-300 bg-emerald-50 p-3 text-xs text-emerald-950"
        >
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
          <div>
            <p className="font-semibold">
              Umpan balik tercatat (ID #{submitted.id}){' '}
              {submitted.is_correction ? 'sebagai koreksi label.' : 'sebagai konfirmasi prediksi.'}
            </p>
            <p className="mt-0.5 text-emerald-800">
              Penilaian redaktur: <span className="font-mono">{submitted.actual}</span>
            </p>
          </div>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="mt-3 space-y-3">
          <fieldset>
            <legend className="text-xs text-slate-600">
              Apakah hasil klasifikasi sistem sudah sesuai dengan kaidah redaksi?
            </legend>
            <div className="mt-2 flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => handleSelectionChange(predicted)}
                aria-pressed={selectedActual === predicted}
                className={`rounded border px-3 py-1.5 text-xs font-semibold transition ${
                  selectedActual === predicted
                    ? 'border-[#1E3A8A] bg-[#1E3A8A] text-white'
                    : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-100'
                }`}
              >
                Sudah Tepat ({predicted})
              </button>
              <button
                type="button"
                onClick={() => handleSelectionChange(oppositeLabel)}
                aria-pressed={selectedActual === oppositeLabel}
                className={`rounded border px-3 py-1.5 text-xs font-semibold transition ${
                  selectedActual === oppositeLabel
                    ? 'border-amber-700 bg-amber-700 text-white'
                    : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-100'
                }`}
              >
                Koreksi ke {oppositeLabel}
              </button>
            </div>
          </fieldset>

          <div>
            <label htmlFor={`feedback-notes-${analysisId}`} className="block text-xs font-medium text-slate-700">
              Catatan Redaksi (opsional, maks. 500 karakter)
            </label>
            <input
              id={`feedback-notes-${analysisId}`}
              type="text"
              maxLength={500}
              value={notes}
              onChange={(e) => handleNotesChange(e.target.value)}
              placeholder="Contoh: Kata penunjuk dipakai dalam konteks pengumuman resmi lembaga..."
              className="mt-1 w-full rounded border border-slate-300 bg-white px-3 py-1.5 text-xs text-slate-900 placeholder:text-slate-400 focus:border-[#1E3A8A] focus:outline-none"
            />
          </div>

          {errorMsg && (
            <div role="alert" className="flex items-center gap-1.5 text-xs text-red-700">
              <AlertCircle className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              <span>{errorMsg}</span>
            </div>
          )}

          <button
            type="submit"
            disabled={isSubmitting}
            className="inline-flex items-center gap-1.5 rounded bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-slate-800 disabled:opacity-50"
          >
            <Send className="h-3.5 w-3.5" aria-hidden="true" />
            <span>{isSubmitting ? 'Menyimpan...' : 'Kirim Penilaian Redaktur'}</span>
          </button>
        </form>
      )}
    </div>
  );
}
