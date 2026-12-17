import type { EpochMetrics, TrainingStreamDone, TrainingStreamStart } from '../types/api';
import { ApiRequestError, requestRaw } from './api';

export interface TrainingStreamHandlers {
  onStart: (info: TrainingStreamStart) => void;
  onEpoch: (row: EpochMetrics) => void;
  onDone: (info: TrainingStreamDone) => void;
}

interface SseBlock {
  event: string;
  data: string;
}

function parseBlock(block: string): SseBlock | null {
  let event = 'message';
  const dataLines: string[] = [];
  for (const line of block.split('\n')) {
    if (line.startsWith('event:')) event = line.slice(6).trim();
    else if (line.startsWith('data:')) dataLines.push(line.slice(5).trimStart());
  }
  return dataLines.length > 0 ? { event, data: dataLines.join('\n') } : null;
}

function dispatch(block: SseBlock, handlers: TrainingStreamHandlers): void {
  const payload: unknown = JSON.parse(block.data);
  if (block.event === 'start') handlers.onStart(payload as TrainingStreamStart);
  else if (block.event === 'done') handlers.onDone(payload as TrainingStreamDone);
  else if (block.event === 'error') {
    const message = (payload as { message?: string }).message;
    throw new ApiRequestError(message ?? 'Simulasi pelatihan terhenti.', 'INTERNAL_ERROR', 200, null);
  } else handlers.onEpoch(payload as EpochMetrics);
}

/**
 * Membaca SSE lewat fetch + ReadableStream (bukan EventSource) agar header X-API-Key tetap terkirim.
 * Berhenti dengan AbortError bila `signal` dibatalkan.
 */
export async function streamTrainingEpochs(
  params: { epochs: number; batchSize: number },
  handlers: TrainingStreamHandlers,
  signal: AbortSignal,
): Promise<void> {
  const query = new URLSearchParams({
    epochs: String(params.epochs),
    batch_size: String(params.batchSize),
  });
  const response = await requestRaw(`/api/v1/training-epochs/stream?${query.toString()}`, {
    method: 'GET',
    headers: { Accept: 'text/event-stream' },
    signal,
  });
  if (!response.body) {
    throw new ApiRequestError('Peramban tidak mendukung pembacaan aliran data.', 'INTERNAL_ERROR', 0, null);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, '\n');
      let boundary = buffer.indexOf('\n\n');
      while (boundary !== -1) {
        const block = parseBlock(buffer.slice(0, boundary));
        buffer = buffer.slice(boundary + 2);
        if (block) dispatch(block, handlers);
        boundary = buffer.indexOf('\n\n');
      }
    }
  } finally {
    await reader.cancel().catch(() => undefined);
  }
}
