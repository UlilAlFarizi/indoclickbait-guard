import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type { EpochMetrics, TrainingStreamStart } from '../types/api';
import { fetchTrainingEpochs } from './api';
import { streamTrainingEpochs } from './trainingStream';

export type LiveStatus = 'idle' | 'preparing' | 'running' | 'done' | 'stopped' | 'error';
export type LiveSource = 'saved' | 'live';

const isAbort = (err: unknown) => err instanceof DOMException && err.name === 'AbortError';
const messageOf = (err: unknown, fallback: string) => (err instanceof Error ? err.message : fallback);

export function bestEpochOf(history: EpochMetrics[]): number | null {
  if (history.length === 0) return null;
  return history.reduce((best, row) =>
    row.val_f1 > best.val_f1 || (row.val_f1 === best.val_f1 && row.val_loss < best.val_loss) ? row : best,
  ).epoch;
}

export function useLiveTraining() {
  const [history, setHistory] = useState<EpochMetrics[]>([]);
  const [status, setStatus] = useState<LiveStatus>('idle');
  const [source, setSource] = useState<LiveSource>('saved');
  const [totalEpochs, setTotalEpochs] = useState(0);
  const [info, setInfo] = useState<TrainingStreamStart | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const controllerRef = useRef<AbortController | null>(null);

  const abortCurrent = useCallback(() => {
    controllerRef.current?.abort();
    controllerRef.current = null;
  }, []);

  useEffect(() => abortCurrent, [abortCurrent]);

  const loadSaved = useCallback(() => {
    abortCurrent();
    const controller = new AbortController();
    controllerRef.current = controller;
    setStatus('idle');
    setMessage(null);
    setInfo(null);
    fetchTrainingEpochs(controller.signal)
      .then((data) => {
        setHistory(data.history);
        setTotalEpochs(data.history.length);
        setSource('saved');
      })
      .catch((err: unknown) => {
        if (!isAbort(err)) setMessage(messageOf(err, 'Riwayat pelatihan tersimpan gagal dimuat.'));
      });
  }, [abortCurrent]);

  const start = useCallback(
    (epochs: number) => {
      abortCurrent();
      const controller = new AbortController();
      controllerRef.current = controller;
      setHistory([]);
      setSource('live');
      setTotalEpochs(epochs);
      setInfo(null);
      setMessage(null);
      setStatus('preparing');
      streamTrainingEpochs(
        { epochs, batchSize: 128 },
        {
          onStart: (start) => {
            setInfo(start);
            setStatus('running');
          },
          onEpoch: (row) => setHistory((rows) => [...rows, row]),
          onDone: () => setStatus('done'),
        },
        controller.signal,
      ).catch((err: unknown) => {
        if (isAbort(err)) return;
        setMessage(messageOf(err, 'Simulasi pelatihan gagal dijalankan.'));
        setStatus('error');
      });
    },
    [abortCurrent],
  );

  const stop = useCallback(() => {
    abortCurrent();
    setStatus('stopped');
  }, [abortCurrent]);

  const bestEpoch = useMemo(() => bestEpochOf(history), [history]);
  const busy = status === 'preparing' || status === 'running';

  return { history, status, source, totalEpochs, info, message, bestEpoch, busy, loadSaved, start, stop };
}
