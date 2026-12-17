import { ApiRequestError, requestRaw } from './api';

interface ParsedSseBlock {
  event: string;
  data: string;
}

function parseSseBlock(block: string): ParsedSseBlock | null {
  let event = 'message';
  const dataLines: string[] = [];
  for (const line of block.split('\n')) {
    if (line.startsWith('event:')) event = line.slice(6).trim();
    else if (line.startsWith('data:')) dataLines.push(line.slice(5).trimStart());
  }
  return dataLines.length > 0 ? { event, data: dataLines.join('\n') } : null;
}

/**
 * Pembaca SSE berbasis fetch + ReadableStream agar header X-API-Key dan Rate Limiter tetap terdukung.
 */
export async function readSseStream(
  path: string,
  onEvent: (event: string, payload: unknown) => void,
  signal: AbortSignal,
): Promise<void> {
  const response = await requestRaw(path, {
    method: 'GET',
    headers: { Accept: 'text/event-stream' },
    signal,
  });
  if (!response.body) {
    throw new ApiRequestError('Peramban tidak mendukung pembacaan aliran SSE.', 'INTERNAL_ERROR', 0, null);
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
        const parsed = parseSseBlock(buffer.slice(0, boundary));
        buffer = buffer.slice(boundary + 2);
        if (parsed) {
          const payload: unknown = JSON.parse(parsed.data);
          if (parsed.event === 'error') {
            const msg = (payload as { message?: string }).message;
            throw new ApiRequestError(msg ?? 'Aliran SSE terhenti.', 'INTERNAL_ERROR', 200, null);
          }
          onEvent(parsed.event, payload);
        }
        boundary = buffer.indexOf('\n\n');
      }
    }
  } finally {
    await reader.cancel().catch(() => undefined);
  }
}
