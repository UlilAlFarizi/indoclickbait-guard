export type PredictionLabel = 'clickbait' | 'non-clickbait';
export type RiskCategory = 'Informatif' | 'Clickbait Ringan' | 'Clickbait Tinggi';
export type SourceType = 'direct' | 'url' | 'batch';

export type ErrorCode =
  | 'BAD_REQUEST'
  | 'UNAUTHORIZED_API_KEY'
  | 'TRAINING_ALREADY_RUNNING'
  | 'BENCHMARK_ALREADY_RUNNING'
  | 'TEST_RUN_ALREADY_RUNNING'
  | 'TIER_UPGRADE_REQUIRED'
  | 'FEATURE_DISABLED'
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

export interface TrainingStreamStart {
  total_epochs: number;
  batch_size: number;
  train_rows: number;
  val_rows: number;
  num_features: number;
}

export interface TrainingStreamDone {
  total_epochs: number;
  best_epoch: number | null;
  best_epoch_metric: string;
  total_time_ms: number;
}

export interface InspectPreprocessingResponse {
  raw_title: string;
  lexical_features: Record<string, number>;
  cleaned_stemmed_text: string;
  trigger_words: string[];
  hybrid_summary: {
    lexical_dim: number;
    token_count: number;
    word_ngram_total: number;
    word_ngram_unique: number;
    char_ngram_total: number;
    char_ngram_unique: number;
    estimated_nonzero_features: number;
  };
}

export interface MisclassifiedSample {
  error_type: string;
  rank: number;
  fold: number;
  title: string;
  actual_label: string;
  predicted_label: string;
  clickbait_score_pct: number;
  trigger_words: string[];
}

export interface ModelScores {
  accuracy_mean: number;
  precision_mean: number;
  recall_mean: number;
  f1_mean: number;
  f1_std: number;
  cv_seconds: number;
}

export interface ScenarioSummary {
  dataset_rows: number;
  models: Record<string, ModelScores>;
}

export interface MetricsSummary {
  production_scenario: string;
  best_model: string;
  scenarios: Record<string, ScenarioSummary>;
}

export interface OofMetrics {
  accuracy: number;
  precision: number;
  recall: number;
  f1: number;
  roc_auc: number;
}

export interface EvaluationReport {
  evaluation_method: string;
  total_samples: number;
  oof_metrics: OofMetrics;
  confusion_matrix: { tn: number; fp: number; fn: number; tp: number };
}

export interface TemporalReport {
  total_samples: number;
  metrics: { accuracy: number; precision: number; recall: number; f1: number };
  misclassified_count?: number;
}

export interface BenchmarkBatchRow {
  batch_size: number;
  mean_ms: number;
  p95_ms: number;
  cost_per_title_ms: number;
  sequential_mean_ms?: number;
  throughput_titles_per_sec?: number;
  vectorization_speedup?: number;
  within_500ms_target?: boolean;
}

export interface BenchmarkEndpointRow {
  endpoint: string;
  mean_ms: number;
  p95_ms: number;
  within_500ms_target: boolean;
}

export interface BenchmarkLatency {
  sla_target_ms: number;
  predict_batch_scalability: BenchmarkBatchRow[];
  fastapi_endpoints: BenchmarkEndpointRow[];
  summary: Record<string, number | boolean>;
}

export interface EvaluationSummaryResponse {
  metrics_summary: MetricsSummary | null;
  evaluation_report: EvaluationReport | null;
  temporal_2026: TemporalReport | null;
  misclassified_samples: MisclassifiedSample[] | null;
  confusion_matrix_url: string | null;
  benchmark_latency: BenchmarkLatency | null;
  unavailable: Record<string, string>;
}

export interface BenchmarkComplexity {
  preprocessing: string;
  tfidf_transform: string;
  linear_classifier: string;
  pattern_memory_cosine: string;
}

export interface BenchmarkStreamStart {
  batch_sizes: number[];
  iterations: number;
  sla_target_ms: number;
  complexity: BenchmarkComplexity;
}

export interface BenchmarkStreamRow {
  batch_size: number;
  batch_mean_ms: number;
  batch_p95_ms: number;
  sequential_mean_ms: number;
  cost_per_title_ms: number;
  throughput_titles_per_sec: number;
  vectorization_speedup: number;
  within_sla: boolean;
}

export interface BenchmarkStreamDone {
  max_speedup: number;
  batch_100_mean_ms: number | null;
  all_within_sla: boolean;
  total_time_ms: number;
}

export type TestCaseStatus = 'PASSED' | 'FAILED' | 'SKIPPED';

export interface TestingStreamStart {
  suite_files: string[];
  isolated_db: boolean;
}

export interface TestingStreamCase {
  index: number;
  nodeid: string;
  file: string;
  category: string;
  test_name: string;
  status: TestCaseStatus;
  progress_pct: number;
}

export interface TestingStreamDone {
  total: number;
  passed: number;
  failed: number;
  skipped: number;
  pass_rate_pct: number;
  duration_sec: number;
  exit_code: number;
}
