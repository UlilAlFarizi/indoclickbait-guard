import { AlertCircle, Grid2x2, LoaderCircle } from 'lucide-react';
import { useEffect, useState } from 'react';
import { fetchConfusionMatrixBlob } from '../lib/api';

/** Confusion Matrix SVG ditampilkan lewat <img> + object URL: skrip di dalam SVG tidak pernah dieksekusi. */
export function ConfusionMatrixImage() {
  const [src, setSrc] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    let objectUrl: string | null = null;
    fetchConfusionMatrixBlob(controller.signal)
      .then((blob) => {
        objectUrl = URL.createObjectURL(blob);
        setSrc(objectUrl);
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === 'AbortError') return;
        setError(err instanceof Error ? err.message : 'Gambar Confusion Matrix gagal dimuat.');
      });
    return () => {
      controller.abort();
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, []);

  if (error) {
    return (
      <p className="flex items-start gap-2 rounded border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900" role="alert">
        <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
        <span>{error}</span>
      </p>
    );
  }
  if (!src) {
    return (
      <p className="inline-flex items-center gap-2 text-sm text-slate-700" role="status">
        <LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" />
        Memuat Confusion Matrix...
      </p>
    );
  }
  return (
    <figure className="rounded border border-slate-300 bg-white p-3">
      <img
        src={src}
        alt="Confusion Matrix 5-Fold Out-of-Fold model Logistic Regression skenario all_agree"
        className="mx-auto h-auto max-h-96 w-full max-w-xl"
        onError={() => setError('Gambar Confusion Matrix tidak dapat ditampilkan.')}
      />
      <figcaption className="mt-2 inline-flex items-center gap-1.5 text-xs text-slate-600">
        <Grid2x2 className="h-3.5 w-3.5" aria-hidden="true" />
        Confusion Matrix statis dari ml/artifacts/bab4_confusion_matrix.svg
      </figcaption>
    </figure>
  );
}
