import type {
  ApiAccessMode,
  APIErrorResponse,
  ErrorCode,
  EvaluationSummaryResponse,
  FeedbackRequest,
  FeedbackResponse,
  HealthResponse,
  HistoryQueryParams,
  HistoryResponse,
  InspectPreprocessingResponse,
  PredictBatchRequest,
  PredictBatchResponse,
  PredictRequest,
  PredictResponse,
  PredictUrlRequest,
  PredictUrlResponse,
  RateLimitQuota,
  TrainingEpochsResponse,
} from '../types/api';

function resolveApiBaseUrl(): string {
  const explicitUrl = (import.meta.env.VITE_API_BASE_URL ?? '').trim();
  if (explicitUrl.length > 0) {
    return explicitUrl.replace(/\/+$/, '');
  }
  if (import.meta.env.PROD) {
    return '';
  }
  return import.meta.env.DEV ? 'http://127.0.0.1:8000' : '';
}

export const API_BASE_URL = resolveApiBaseUrl();

export const API_ACCESS_KEYS: Record<ApiAccessMode, string | null> = {
  academic: null,
  free: 'icg_free_demo_2026',
  pro: 'icg_pro_redaksi_2026',
};

const STORAGE_MODE_KEY = 'icg_api_access_mode';
type QuotaListener = (quota: RateLimitQuota | null) => void;

let currentAccessMode: ApiAccessMode = readInitialMode();
let latestRateLimitQuota: RateLimitQuota | null = null;
const quotaListeners = new Set<QuotaListener>();

function readInitialMode(): ApiAccessMode {
  if (typeof window === 'undefined') return 'academic';
  try {
    const saved = window.sessionStorage.getItem(STORAGE_MODE_KEY);
    if (saved === 'free' || saved === 'pro' || saved === 'academic') return saved;
  } catch {
    // Abaikan apabila sessionStorage dibatasi peramban
  }
  return 'academic';
}

export function getApiAccessMode(): ApiAccessMode {
  return currentAccessMode;
}

export function getLatestRateLimitQuota(): RateLimitQuota | null {
  return latestRateLimitQuota;
}

export function setApiAccessMode(mode: ApiAccessMode): void {
  currentAccessMode = mode;
  latestRateLimitQuota = null;
  if (typeof window !== 'undefined') {
    try {
      window.sessionStorage.setItem(STORAGE_MODE_KEY, mode);
    } catch {
      // Abaikan apabila sessionStorage tidak tersedia
    }
  }
  quotaListeners.forEach((listener) => listener(latestRateLimitQuota));
}

export function subscribeRateLimitQuota(listener: QuotaListener): () => void {
  quotaListeners.add(listener);
  return () => {
    quotaListeners.delete(listener);
  };
}

function captureRateLimitHeaders(headers: Headers): void {
  const remainingRaw = headers.get('x-ratelimit-remaining');
  if (remainingRaw === null) return;
  const limitRaw = headers.get('x-ratelimit-limit');
  const retryRaw = headers.get('retry-after');
  const remaining = Number.parseInt(remainingRaw, 10);
  const limit = limitRaw !== null ? Number.parseInt(limitRaw, 10) : null;
  const retry = retryRaw !== null ? Number.parseInt(retryRaw, 10) : null;

  latestRateLimitQuota = {
    tier: headers.get('x-ratelimit-tier'),
    limit: Number.isFinite(limit) ? limit : null,
    remaining: Number.isFinite(remaining) ? remaining : null,
    retryAfterSeconds: Number.isFinite(retry) ? retry : null,
  };
  quotaListeners.forEach((listener) => listener(latestRateLimitQuota));
}

export class ApiRequestError extends Error {
  readonly code: ErrorCode;
  readonly status: number;
  readonly details: unknown | null;

  constructor(message: string, code: ErrorCode, status: number, details: unknown | null = null) {
    super(message);
    this.name = 'ApiRequestError';
    this.code = code;
    this.status = status;
    this.details = details;
  }
}

function isApiErrorPayload(payload: unknown): payload is APIErrorResponse {
  if (typeof payload !== 'object' || payload === null || !('error' in payload)) return false;
  const err = (payload as { error: unknown }).error;
  return (
    typeof err === 'object' &&
    err !== null &&
    'code' in err &&
    'message' in err &&
    typeof (err as { message: unknown }).message === 'string'
  );
}

async function buildApiError(response: Response): Promise<ApiRequestError> {
  let payload: unknown = null;
  if ((response.headers.get('content-type') ?? '').includes('application/json')) {
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }
  }
  if (isApiErrorPayload(payload)) {
    return new ApiRequestError(
      payload.error.message,
      payload.error.code,
      response.status,
      payload.error.details ?? null,
    );
  }
  return new ApiRequestError(
    `Permintaan gagal diproses oleh server (HTTP ${response.status}).`,
    'INTERNAL_ERROR',
    response.status,
    null,
  );
}

/** Fetch dengan X-API-Key aktif; melempar ApiRequestError seragam bila respons bukan 2xx. */
export async function requestRaw(path: string, init?: RequestInit): Promise<Response> {
  const activeKey = path === '/api/v1/health' ? null : API_ACCESS_KEYS[currentAccessMode];
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers: {
        Accept: 'application/json',
        ...(init?.body ? { 'Content-Type': 'application/json' } : {}),
        ...(activeKey ? { 'X-API-Key': activeKey } : {}),
        ...init?.headers,
      },
    });
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') throw err;
    const targetEndpoint =
      API_BASE_URL || (typeof window !== 'undefined' ? window.location.origin : 'server asal');
    throw new ApiRequestError(
      `Tidak dapat terhubung ke layanan API (${targetEndpoint}). Pastikan server FastAPI sedang aktif.`,
      'SERVICE_UNAVAILABLE',
      0,
      null,
    );
  }

  captureRateLimitHeaders(response.headers);
  if (!response.ok) throw await buildApiError(response);
  return response;
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await requestRaw(path, init);
  if (!(response.headers.get('content-type') ?? '').includes('application/json')) return null as T;
  try {
    return (await response.json()) as T;
  } catch {
    return null as T;
  }
}

export function fetchHealth(signal?: AbortSignal): Promise<HealthResponse> {
  return requestJson<HealthResponse>('/api/v1/health', { method: 'GET', signal });
}

export function fetchTrainingEpochs(signal?: AbortSignal): Promise<TrainingEpochsResponse> {
  return requestJson<TrainingEpochsResponse>('/api/v1/training-epochs', { method: 'GET', signal });
}

export function inspectPreprocessing(
  title: string,
  signal?: AbortSignal,
): Promise<InspectPreprocessingResponse> {
  return requestJson<InspectPreprocessingResponse>('/api/v1/inspect-preprocessing', {
    method: 'POST',
    body: JSON.stringify({ title: title.trim() }),
    signal,
  });
}

export function fetchEvaluationSummary(signal?: AbortSignal): Promise<EvaluationSummaryResponse> {
  return requestJson<EvaluationSummaryResponse>('/api/v1/evaluation-summary', { method: 'GET', signal });
}

export async function fetchConfusionMatrixBlob(signal?: AbortSignal): Promise<Blob> {
  const response = await requestRaw('/api/v1/evaluation-confusion-matrix', {
    method: 'GET',
    headers: { Accept: 'image/svg+xml' },
    signal,
  });
  return response.blob();
}

export function predictHeadline(body: PredictRequest): Promise<PredictResponse> {
  return requestJson<PredictResponse>('/api/v1/predict', {
    method: 'POST',
    body: JSON.stringify({
      title: body.title.trim(),
      body: body.body && body.body.trim().length > 0 ? body.body.trim() : null,
    }),
  });
}

export function predictUrl(body: PredictUrlRequest): Promise<PredictUrlResponse> {
  return requestJson<PredictUrlResponse>('/api/v1/predict-url', {
    method: 'POST',
    body: JSON.stringify({ url: body.url.trim() }),
  });
}

export function predictBatch(body: PredictBatchRequest): Promise<PredictBatchResponse> {
  return requestJson<PredictBatchResponse>('/api/v1/predict-batch', {
    method: 'POST',
    body: JSON.stringify({
      titles: body.titles.map((item) => item.trim()),
      save_history: Boolean(body.save_history),
    }),
  });
}

export function submitFeedback(
  body: FeedbackRequest,
  idempotencyKey: string,
): Promise<FeedbackResponse> {
  return requestJson<FeedbackResponse>('/api/v1/feedback', {
    method: 'POST',
    headers: { 'Idempotency-Key': idempotencyKey },
    body: JSON.stringify({
      title: body.title.trim(),
      predicted: body.predicted,
      actual: body.actual,
      analysis_id: body.analysis_id ?? null,
      notes: body.notes && body.notes.trim().length > 0 ? body.notes.trim() : null,
    }),
  });
}

export function fetchHistory(
  params: HistoryQueryParams = {},
  signal?: AbortSignal,
): Promise<HistoryResponse> {
  const query = new URLSearchParams();
  if (params.page !== undefined) query.set('page', String(params.page));
  if (params.page_size !== undefined) query.set('page_size', String(params.page_size));
  if (params.label) query.set('label', params.label);
  if (params.risk_category) query.set('risk_category', params.risk_category);
  if (params.source_type) query.set('source_type', params.source_type);
  if (params.q && params.q.trim().length > 0) query.set('q', params.q.trim());
  const qs = query.toString();
  return requestJson<HistoryResponse>(`/api/v1/history${qs ? `?${qs}` : ''}`, {
    method: 'GET',
    signal,
  });
}
