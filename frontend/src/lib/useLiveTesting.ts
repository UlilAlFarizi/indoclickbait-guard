import { useCallback, useEffect, useRef, useState } from 'react';
import type { TestingStreamCase, TestingStreamDone, TestingStreamStart } from '../types/api';
import { readSseStream } from './sseStream';
import type { LiveStatus } from './useLiveTraining';

const isAbort = (err: unknown) => err instanceof DOMException && err.name === 'AbortError';
const messageOf = (err: unknown, fallback: string) => (err instanceof Error ? err.message : fallback);

export function useLiveTesting() {
  const [cases, setCases] = useState<TestingStreamCase[]>([]);
  const [status, setStatus] = useState<LiveStatus>('idle');
  const [startInfo, setStartInfo] = useState<TestingStreamStart | null>(null);
  const [doneInfo, setDoneInfo] = useState<TestingStreamDone | null>(null);
  const [progressPct, setProgressPct] = useState(0);
  const [message, setMessage] = useState<string | null>(null);
  const controllerRef = useRef<AbortController | null>(null);

  const abortCurrent = useCallback(() => {
    controllerRef.current?.abort();
    controllerRef.current = null;
  }, []);

  useEffect(() => abortCurrent, [abortCurrent]);

  const start = useCallback(() => {
    abortCurrent();
    const controller = new AbortController();
    controllerRef.current = controller;
    setCases([]);
    setStartInfo(null);
    setDoneInfo(null);
    setProgressPct(0);
    setMessage(null);
    setStatus('preparing');

    readSseStream(
      '/api/v1/testing/stream',
      (event, payload) => {
        if (event === 'start') {
          setStartInfo(payload as TestingStreamStart);
          setStatus('running');
        } else if (event === 'done') {
          setDoneInfo(payload as TestingStreamDone);
          setProgressPct(100);
          setStatus('done');
        } else {
          const item = payload as TestingStreamCase;
          setCases((prev) => [...prev, item]);
          setProgressPct(item.progress_pct);
        }
      },
      controller.signal,
    ).catch((err: unknown) => {
      if (isAbort(err)) return;
      setMessage(messageOf(err, 'Eksekusi live Pytest gagal dijalankan.'));
      setStatus('error');
    });
  }, [abortCurrent]);

  const stop = useCallback(() => {
    abortCurrent();
    setStatus('stopped');
  }, [abortCurrent]);

  const busy = status === 'preparing' || status === 'running';
  return { cases, status, startInfo, doneInfo, progressPct, message, busy, start, stop };
}
