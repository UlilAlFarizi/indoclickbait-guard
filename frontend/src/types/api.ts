export type PredictionLabel = 'clickbait' | 'non-clickbait';
export type RiskCategory = 'Informatif' | 'Clickbait Ringan' | 'Clickbait Tinggi';
export type SourceType = 'direct' | 'url' | 'batch';

export type ErrorCode =
  | 'BAD_REQUEST'
  | 'UNAUTHORIZED_API_KEY'
  | 'TIER_UPGRADE_REQUIRED'
  | 'NOT_FOUND'
  | 'IDEMPOTENCY_CONFLICT'
  | 'VALIDATION_ERROR'
  | 'UNSUPPORTED_URL'
  | 'EXTRACTION_FAILED'
  | 'IDEMPOTENCY_KEY_REUSED'
  | 'RATE_LIMIT_EXCEEDED'
  | 'UPSTREAM_FETCH_ERROR'
  | 'SERVICE_UNAVAILABLE'
  | 'UPSTREAM_TIMEOUT'
  | 'INTERNAL_ERROR';

export type ApiAccessMode = 'academic' | 'free' | 'pro';

export interface RateLimitQuota {
  tier: string | null;
  limit: number | null;
  remaining: number | null;
  retryAfterSeconds: number | null;
}

export interface APIErrorResponse {
  error: {
    code: ErrorCode;
    message: string;
    details: unknown | null;
  };
}

export interface HealthResponse {
  status: 'ok';
  version: string;
  model_loaded: boolean;
  model_name: string;
  pattern_memory_count: number;
  database_status: 'connected';
  timestamp: string;
}

export interface BasePredictionResult {
  title: string;
  label: PredictionLabel;
  clickbait_score: number;
  risk_category: RiskCategory;
  trigger_words: string[];
  body_similarity: number | null;
  pattern_similarity: number;
  inference_time_ms: number;
}

export interface PredictRequest {
  title: string;
  body?: string | null;
}

export interface PredictResponse extends BasePredictionResult {
  id: number;
  source_type: 'direct';
  created_at: string;
}

export interface PredictUrlRequest {
  url: string;
}

export interface PredictUrlResponse extends BasePredictionResult {
  id: number;
  source_type: 'url';
  source_url: string;
  source_domain: string;
  body_excerpt: string | null;
  scrape_time_ms: number;
  created_at: string;
}

export interface PredictBatchRequest {
  titles: string[];
  save_history?: boolean;
}

export interface BatchPredictionItem extends BasePredictionResult {
  index: number;
}

export interface PredictBatchResponse {
  items: BatchPredictionItem[];
  summary: {
    total_items: number;
    clickbait_count: number;
    non_clickbait_count: number;
    clickbait_ratio: number;
    average_clickbait_score: number;
    total_inference_time_ms: number;
  };
}

export interface FeedbackRequest {
  title: string;
  predicted: PredictionLabel;
  actual: PredictionLabel;
  analysis_id?: number | null;
  notes?: string | null;
}

export interface FeedbackResponse {
  id: number;
  analysis_id: number | null;
  title: string;
  predicted: PredictionLabel;
  actual: PredictionLabel;
  is_correction: boolean;
  notes: string | null;
  created_at: string;
}

export interface HistoryItem extends BasePredictionResult {
  id: number;
  source_type: SourceType;
  source_url: string | null;
  source_domain: string | null;
  created_at: string;
}

export interface HistoryQueryParams {
  page?: number;
  page_size?: number;
  label?: PredictionLabel;
  risk_category?: RiskCategory;
  source_type?: SourceType;
  q?: string;
}

export interface HistoryResponse {
  data: HistoryItem[];
  pagination: {
    page: number;
    page_size: number;
    total_items: number;
    total_pages: number;
    has_next: boolean;
    has_prev: boolean;
  };
}

export type SingleAnalysisResult = PredictResponse | PredictUrlResponse | HistoryItem;

export interface EpochMetrics {
  epoch: number;
  train_loss: number;
  val_loss: number;
  train_accuracy: number;
  val_accuracy: number;
  val_precision: number;
  val_recall: number;
  val_f1: number;
  epoch_time_ms: number;
}

export interface TrainingEpochsResponse {
  generated_at: string;
  config: Record<string, unknown>;
  best_epoch: number;
  best_epoch_metric: string;
  history: EpochMetrics[];
}
