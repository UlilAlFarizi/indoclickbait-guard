from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, field_validator

PredictionLabel = Literal["clickbait", "non-clickbait"]
RiskCategory = Literal["Informatif", "Clickbait Ringan", "Clickbait Tinggi"]
SourceType = Literal["direct", "url", "batch"]

ErrorCode = Literal[
    "BAD_REQUEST",
    "UNAUTHORIZED_API_KEY",
    "TRAINING_ALREADY_RUNNING",
    "BENCHMARK_ALREADY_RUNNING",
    "TEST_RUN_ALREADY_RUNNING",
    "TIER_UPGRADE_REQUIRED",
    "FEATURE_DISABLED",
    "NOT_FOUND",
    "IDEMPOTENCY_CONFLICT",
    "VALIDATION_ERROR",
    "UNSUPPORTED_URL",
    "EXTRACTION_FAILED",
    "IDEMPOTENCY_KEY_REUSED",
    "RATE_LIMIT_EXCEEDED",
    "UPSTREAM_FETCH_ERROR",
    "SERVICE_UNAVAILABLE",
    "UPSTREAM_TIMEOUT",
    "INTERNAL_ERROR",
]


def _validate_clean_title(value: Any) -> str:
    if not isinstance(value, str):
        raise ValueError("Judul berita harus berupa teks string.")
    cleaned = value.strip()
    if len(cleaned) < 3:
        raise ValueError("Panjang teks setelah dipangkas spasi kurang dari 3 karakter.")
    if len(cleaned) > 500:
        raise ValueError("Judul berita tidak boleh melebihi 500 karakter.")
    return cleaned


class ErrorDetail(BaseModel):
    field: str
    issue: str


class ErrorBody(BaseModel):
    code: ErrorCode
    message: str
    details: Any | None = None


class APIErrorResponse(BaseModel):
    error: ErrorBody


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    version: str = "1.0.0"
    model_loaded: bool
    model_name: str
    pattern_memory_count: int
    database_status: Literal["connected"] = "connected"
    timestamp: str


class BasePredictionResult(BaseModel):
    title: str
    label: PredictionLabel
    clickbait_score: float
    risk_category: RiskCategory
    trigger_words: list[str]
    body_similarity: float | None
    pattern_similarity: float
    inference_time_ms: float


class PredictRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    title: str
    body: str | None = None

    @field_validator("title", mode="before")
    @classmethod
    def validate_title(cls, value: Any) -> str:
        return _validate_clean_title(value)

    @field_validator("body", mode="before")
    @classmethod
    def validate_body(cls, value: Any) -> str | None:
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError("Isi artikel harus berupa teks string atau null.")
        cleaned = value.strip()
        if not cleaned:
            return None
        if len(cleaned) > 50000:
            raise ValueError("Isi artikel tidak boleh melebihi 50.000 karakter.")
        return cleaned


class PredictResponse(BaseModel):
    id: int
    source_type: Literal["direct"] = "direct"
    title: str
    label: PredictionLabel
    clickbait_score: float
    risk_category: RiskCategory
    trigger_words: list[str]
    body_similarity: float | None
    pattern_similarity: float
    inference_time_ms: float
    created_at: str


class PredictUrlRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    url: str

    @field_validator("url", mode="before")
    @classmethod
    def validate_url(cls, value: Any) -> str:
        if not isinstance(value, str):
            raise ValueError("URL harus berupa teks string.")
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("URL berita wajib diisi.")
        if len(cleaned) > 2048:
            raise ValueError("Panjang URL tidak boleh melebihi 2048 karakter.")
        return cleaned


class PredictUrlResponse(BaseModel):
    id: int
    source_type: Literal["url"] = "url"
    source_url: str
    source_domain: str
    title: str
    body_excerpt: str | None
    label: PredictionLabel
    clickbait_score: float
    risk_category: RiskCategory
    trigger_words: list[str]
    body_similarity: float | None
    pattern_similarity: float
    inference_time_ms: float
    scrape_time_ms: float
    created_at: str


class PredictBatchRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    titles: list[str]
    save_history: bool = False

    @field_validator("titles", mode="before")
    @classmethod
    def validate_titles(cls, value: Any) -> list[str]:
        if not isinstance(value, list):
            raise ValueError("Daftar judul harus berupa array string.")
        if len(value) < 1:
            raise ValueError("Daftar judul wajib berisi minimal 1 judul berita.")
        if len(value) > 100:
            raise ValueError("Daftar judul maksimal berisi 100 judul berita per permintaan.")
        cleaned_list: list[str] = []
        for idx, item in enumerate(value):
            if not isinstance(item, str):
                raise ValueError(f"Judul pada indeks {idx} harus berupa teks string.")
            cleaned = item.strip()
            if len(cleaned) < 3:
                raise ValueError(
                    f"Judul pada indeks {idx} kurang dari 3 karakter setelah dipangkas spasi."
                )
            if len(cleaned) > 500:
                raise ValueError(f"Judul pada indeks {idx} melebihi batas 500 karakter.")
            cleaned_list.append(cleaned)
        return cleaned_list


class BatchPredictionItem(BaseModel):
    index: int
    title: str
    label: PredictionLabel
    clickbait_score: float
    risk_category: RiskCategory
    trigger_words: list[str]
    body_similarity: float | None
    pattern_similarity: float
    inference_time_ms: float


class BatchSummary(BaseModel):
    total_items: int
    clickbait_count: int
    non_clickbait_count: int
    clickbait_ratio: float
    average_clickbait_score: float
    total_inference_time_ms: float


class PredictBatchResponse(BaseModel):
    items: list[BatchPredictionItem]
    summary: BatchSummary


class FeedbackRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    title: str
    predicted: PredictionLabel
    actual: PredictionLabel
    analysis_id: int | None = None
    notes: str | None = None

    @field_validator("title", mode="before")
    @classmethod
    def validate_title(cls, value: Any) -> str:
        return _validate_clean_title(value)

    @field_validator("analysis_id")
    @classmethod
    def validate_analysis_id(cls, value: int | None) -> int | None:
        if value is not None and value < 1:
            raise ValueError("ID analisis harus berupa bilangan bulat positif.")
        return value

    @field_validator("notes", mode="before")
    @classmethod
    def validate_notes(cls, value: Any) -> str | None:
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError("Catatan harus berupa teks string atau null.")
        cleaned = value.strip()
        if not cleaned:
            return None
        if len(cleaned) > 500:
            raise ValueError("Catatan alasan tidak boleh melebihi 500 karakter.")
        return cleaned


class FeedbackResponse(BaseModel):
    id: int
    analysis_id: int | None
    title: str
    predicted: PredictionLabel
    actual: PredictionLabel
    is_correction: bool
    notes: str | None
    created_at: str


class HistoryItem(BaseModel):
    id: int
    source_type: SourceType
    source_url: str | None
    source_domain: str | None
    title: str
    label: PredictionLabel
    clickbait_score: float
    risk_category: RiskCategory
    trigger_words: list[str]
    body_similarity: float | None
    pattern_similarity: float
    inference_time_ms: float
    created_at: str


class PaginationMeta(BaseModel):
    page: int
    page_size: int
    total_items: int
    total_pages: int
    has_next: bool
    has_prev: bool


class HistoryResponse(BaseModel):
    data: list[HistoryItem]
    pagination: PaginationMeta


class EpochMetrics(BaseModel):
    epoch: int
    train_loss: float
    val_loss: float
    train_accuracy: float
    val_accuracy: float
    val_precision: float
    val_recall: float
    val_f1: float
    epoch_time_ms: float


class TrainingEpochsResponse(BaseModel):
    generated_at: str
    config: dict[str, Any]
    best_epoch: int
    best_epoch_metric: str
    history: list[EpochMetrics]


class InspectPreprocessingRequest(BaseModel):
    title: str

    @field_validator("title", mode="before")
    @classmethod
    def validate_title(cls, value: Any) -> str:
        return _validate_clean_title(value)


class HybridFeatureSummary(BaseModel):
    lexical_dim: int
    token_count: int
    word_ngram_total: int
    word_ngram_unique: int
    char_ngram_total: int
    char_ngram_unique: int
    estimated_nonzero_features: int


class InspectPreprocessingResponse(BaseModel):
    raw_title: str
    lexical_features: dict[str, float]
    cleaned_stemmed_text: str
    trigger_words: list[str]
    hybrid_summary: HybridFeatureSummary


class MisclassifiedSample(BaseModel):
    error_type: str
    rank: int
    fold: int
    title: str
    actual_label: str
    predicted_label: str
    clickbait_score_pct: float
    trigger_words: list[str]


class EvaluationSummaryResponse(BaseModel):
    metrics_summary: dict[str, Any] | None
    evaluation_report: dict[str, Any] | None
    temporal_2026: dict[str, Any] | None
    misclassified_samples: list[MisclassifiedSample] | None
    confusion_matrix_url: str | None
    benchmark_latency: dict[str, Any] | None
    unavailable: dict[str, str]
