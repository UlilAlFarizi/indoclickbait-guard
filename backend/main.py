import json
import os
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any
from urllib.parse import unquote

from fastapi import Depends, FastAPI, Header, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.routing import APIRoute
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.routing import Match

from backend.auth import (
    commercial_api_key_middleware,
    optional_api_key_header,
    reset_rate_limiter,
)

from backend.database import (
    AnalysisNotFoundError,
    IdempotencyConflictError,
    IdempotencyKeyReusedError,
    check_db_connection,
    init_db,
    insert_batch_history_records,
    insert_history_record,
    query_history,
    save_feedback,
    utc_now_iso,
)
from backend.evaluation import (
    build_evaluation_summary,
    confusion_matrix_svg_path,
    inspect_preprocessing,
)
from backend.schemas import (
    BatchPredictionItem,
    BatchSummary,
    ErrorCode,
    EvaluationSummaryResponse,
    FeedbackRequest,
    FeedbackResponse,
    HealthResponse,
    HistoryResponse,
    InspectPreprocessingRequest,
    InspectPreprocessingResponse,
    PredictBatchRequest,
    PredictBatchResponse,
    PredictionLabel,
    PredictRequest,
    PredictResponse,
    PredictUrlRequest,
    PredictUrlResponse,
    RiskCategory,
    SourceType,
    TrainingEpochsResponse,
)
from backend.scraper import ScraperError, scrape_article
from backend.benchmark_stream import (
    BenchmarkBusyError,
    BenchmarkStreamingResponse,
    open_benchmark_stream,
)
from backend.testing_stream import (
    TestingBusyError,
    TestingStreamingResponse,
    open_testing_stream,
)
from backend.training_stream import (
    DatasetMissingError,
    TrainingBusyError,
    TrainingStreamingResponse,
    open_training_stream,
)
from ml.predictor import predict_batch, predict_title

ROOT_DIR = Path(__file__).resolve().parents[1]
ARTIFACTS_DIR = ROOT_DIR / "ml" / "artifacts"
MODEL_ARTIFACT_PATH = ARTIFACTS_DIR / "best_clickbait_pipeline.joblib"
PATTERNS_ARTIFACT_PATH = ARTIFACTS_DIR / "clickbait_patterns.joblib"
METRICS_SUMMARY_PATH = ARTIFACTS_DIR / "metrics_summary.json"
EPOCH_HISTORY_PATH = ROOT_DIR / "reports" / "epoch_training_history.json"
FRONTEND_DIST_DIR = ROOT_DIR / "frontend" / "dist"

API_VERSION = "1.0.0"
ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
SPA_RESERVED_PREFIXES = {"api", "docs", "redoc"}


def get_allowed_origins() -> list[str]:
    origins = list(ALLOWED_ORIGINS)
    extra_raw = os.getenv("CORS_ALLOW_ORIGINS", "")
    for item in extra_raw.split(","):
        cleaned = item.strip().rstrip("/")
        if cleaned and cleaned not in origins:
            origins.append(cleaned)
    return origins


class DynamicCORSMiddleware(CORSMiddleware):
    def is_allowed_origin(self, origin: str) -> bool:
        allowed = get_allowed_origins()
        return "*" in allowed or origin in allowed or super().is_allowed_origin(origin)


def _is_live_testing_stream_allowed() -> bool:
    raw = os.getenv("ALLOW_LIVE_TESTING_STREAM", "true").strip().lower()
    return raw not in {"0", "false", "no", "off"}


class AppError(Exception):
    def __init__(
        self,
        status_code: int,
        code: ErrorCode,
        message: str,
        details: Any | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details


_model_meta: dict[str, Any] = {
    "warmed_up": False,
    "model_name": "Logistic Regression (all_agree)",
    "pattern_memory_count": 3313,
}


def _load_public_model_metadata() -> tuple[str, int]:
    default_name = "Logistic Regression (all_agree)"
    default_patterns = 3313
    if not METRICS_SUMMARY_PATH.is_file():
        return default_name, default_patterns
    data = json.loads(METRICS_SUMMARY_PATH.read_text(encoding="utf-8"))
    best_model = data.get("best_model", "Logistic Regression")
    scenario = data.get("production_scenario", "all_agree")
    pattern_count = int(data.get("pattern_memory_count", default_patterns))
    return f"{best_model} ({scenario})", pattern_count


def _warmup_ml_and_db() -> None:
    try:
        init_db()
    except (sqlite3.Error, OSError):
        _model_meta["db_init_failed"] = True

    if MODEL_ARTIFACT_PATH.is_file() and PATTERNS_ARTIFACT_PATH.is_file():
        try:
            model_name, pattern_count = _load_public_model_metadata()
            predict_title("Pemerintah Tetapkan Kebijakan Ekonomi Nasional Tahun Ini")
            _model_meta["warmed_up"] = True
            _model_meta["model_name"] = model_name
            _model_meta["pattern_memory_count"] = pattern_count
        except Exception:
            _model_meta["warmed_up"] = False
    else:
        _model_meta["warmed_up"] = False


@asynccontextmanager
async def lifespan(_app: FastAPI):
    reset_rate_limiter()
    _warmup_ml_and_db()
    yield
    reset_rate_limiter()


app = FastAPI(
    title="IndoClickbait Guard API",
    description="REST API deteksi clickbait dan kemiripan teks portal berita online Indonesia.",
    version=API_VERSION,
    lifespan=lifespan,
    dependencies=[Depends(optional_api_key_header)],
)

app.middleware("http")(commercial_api_key_middleware)

app.add_middleware(
    DynamicCORSMiddleware,
    allow_origins=get_allowed_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=[
        "Idempotent-Replayed",
        "Retry-After",
        "X-RateLimit-Tier",
        "X-RateLimit-Limit",
        "X-RateLimit-Remaining",
    ],
)


def _error_json(
    status_code: int,
    code: ErrorCode,
    message: str,
    details: Any | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details,
            }
        },
    )


def _translate_pydantic_issue(err: dict[str, Any]) -> str:
    err_type = err.get("type", "")
    raw_msg = str(err.get("msg", ""))
    if raw_msg.startswith("Value error, "):
        return raw_msg.removeprefix("Value error, ")
    if err_type == "missing":
        return "Field ini wajib diisi."
    if err_type == "literal_error":
        expected = err.get("ctx", {}).get("expected", "")
        return f"Nilai tidak valid. Pilihan yang diizinkan: {expected}."
    if err_type.startswith("int_"):
        return "Nilai harus berupa bilangan bulat yang valid."
    if err_type.startswith("bool_"):
        return "Nilai harus berupa boolean (true atau false)."
    if err_type == "greater_than_equal":
        limit = err.get("ctx", {}).get("ge", "")
        return f"Nilai minimal adalah {limit}."
    if err_type == "less_than_equal":
        limit = err.get("ctx", {}).get("le", "")
        return f"Nilai maksimal adalah {limit}."
    if err_type == "string_too_long":
        limit = err.get("ctx", {}).get("max_length", "")
        return f"Panjang teks tidak boleh melebihi {limit} karakter."
    if err_type == "string_too_short":
        limit = err.get("ctx", {}).get("min_length", "")
        return f"Panjang teks minimal adalah {limit} karakter."
    return "Nilai input tidak memenuhi aturan validasi."


@app.exception_handler(AppError)
async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
    return _error_json(exc.status_code, exc.code, exc.message, exc.details)


@app.exception_handler(RequestValidationError)
async def handle_validation_error(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    errors = exc.errors()
    for err in errors:
        if err.get("type") == "json_invalid":
            return _error_json(
                400,
                "BAD_REQUEST",
                "Payload JSON rusak atau tidak dapat diparse.",
                None,
            )

    details: list[dict[str, str]] = []
    for err in errors:
        loc_parts = [
            str(part)
            for part in err.get("loc", ())
            if part not in ("body", "query", "header", "path")
        ]
        field_name = ".".join(loc_parts) if loc_parts else "payload"
        details.append(
            {
                "field": field_name,
                "issue": _translate_pydantic_issue(err),
            }
        )

    primary_msg = (
        details[0]["issue"]
        if details
        else "Permintaan tidak lolos validasi skema input."
    )
    return _error_json(422, "VALIDATION_ERROR", primary_msg, details)


@app.exception_handler(StarletteHTTPException)
async def handle_http_exception(
    _request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    status_to_code: dict[int, tuple[ErrorCode, str]] = {
        400: ("BAD_REQUEST", "Permintaan tidak valid."),
        404: ("NOT_FOUND", "Sumber daya atau endpoint yang diminta tidak ditemukan."),
        405: ("BAD_REQUEST", "Metode HTTP tidak diizinkan pada endpoint ini."),
        409: ("IDEMPOTENCY_CONFLICT", "Permintaan dengan kunci idempotensi yang sama sedang diproses."),
        422: ("VALIDATION_ERROR", "Data permintaan tidak lolos validasi."),
        502: ("UPSTREAM_FETCH_ERROR", "Gagal menghubungi portal berita sumber."),
        503: ("SERVICE_UNAVAILABLE", "Layanan sedang tidak tersedia."),
        504: ("UPSTREAM_TIMEOUT", "Pengambilan halaman berita melampaui batas waktu."),
    }
    code, default_msg = status_to_code.get(
        exc.status_code,
        ("INTERNAL_ERROR", "Terjadi kesalahan internal pada server."),
    )
    msg = (
        exc.detail
        if isinstance(exc.detail, str) and exc.detail not in ("Not Found", "Method Not Allowed")
        else default_msg
    )
    return _error_json(exc.status_code, code, msg, None)


@app.exception_handler(Exception)
async def handle_unexpected_error(_request: Request, _exc: Exception) -> JSONResponse:
    return _error_json(
        500,
        "INTERNAL_ERROR",
        "Terjadi kesalahan tak terduga di sisi server.",
        None,
    )


def _ensure_ml_ready() -> None:
    if not (MODEL_ARTIFACT_PATH.is_file() and PATTERNS_ARTIFACT_PATH.is_file()):
        raise AppError(
            503,
            "SERVICE_UNAVAILABLE",
            "Artefak model Machine Learning tidak ditemukan.",
        )
    if not _model_meta["warmed_up"]:
        _warmup_ml_and_db()
        if not _model_meta["warmed_up"]:
            raise AppError(
                503,
                "SERVICE_UNAVAILABLE",
                "Model Machine Learning gagal dimuat.",
            )


@app.get("/api/v1/health", response_model=HealthResponse)
def get_health() -> HealthResponse:
    _ensure_ml_ready()
    try:
        init_db()
        db_ok = check_db_connection()
    except (sqlite3.Error, OSError) as exc:
        raise AppError(
            503,
            "SERVICE_UNAVAILABLE",
            "Koneksi database SQLite tidak dapat diakses.",
        ) from exc

    if not db_ok:
        raise AppError(
            503,
            "SERVICE_UNAVAILABLE",
            "Pemeriksaan koneksi database SQLite gagal.",
        )

    return HealthResponse(
        status="ok",
        version=API_VERSION,
        model_loaded=True,
        model_name=_model_meta["model_name"],
        pattern_memory_count=_model_meta["pattern_memory_count"],
        database_status="connected",
        timestamp=utc_now_iso(),
    )


@app.post("/api/v1/predict", response_model=PredictResponse)
def post_predict(payload: PredictRequest) -> PredictResponse:
    _ensure_ml_ready()
    prediction = predict_title(payload.title, payload.body)
    try:
        row_id, created_at = insert_history_record(
            source_type="direct",
            title=prediction["title"],
            label=prediction["label"],
            clickbait_score=prediction["clickbait_score"],
            risk_category=prediction["risk_category"],
            trigger_words=prediction["trigger_words"],
            body_similarity=prediction["body_similarity"],
            pattern_similarity=prediction["pattern_similarity"],
            inference_time_ms=prediction["inference_time_ms"],
        )
    except (sqlite3.Error, OSError) as exc:
        raise AppError(
            503,
            "SERVICE_UNAVAILABLE",
            "Gagal menyimpan riwayat analisis ke database SQLite.",
        ) from exc

    return PredictResponse(
        id=row_id,
        source_type="direct",
        created_at=created_at,
        **prediction,
    )


@app.post("/api/v1/predict-url", response_model=PredictUrlResponse)
def post_predict_url(payload: PredictUrlRequest) -> PredictUrlResponse:
    _ensure_ml_ready()
    try:
        scraped = scrape_article(payload.url)
    except ScraperError as exc:
        raise AppError(exc.status_code, exc.code, exc.message) from exc

    prediction = predict_title(scraped.title, scraped.body)
    try:
        row_id, created_at = insert_history_record(
            source_type="url",
            source_url=scraped.source_url,
            source_domain=scraped.source_domain,
            title=prediction["title"],
            label=prediction["label"],
            clickbait_score=prediction["clickbait_score"],
            risk_category=prediction["risk_category"],
            trigger_words=prediction["trigger_words"],
            body_similarity=prediction["body_similarity"],
            pattern_similarity=prediction["pattern_similarity"],
            inference_time_ms=prediction["inference_time_ms"],
        )
    except (sqlite3.Error, OSError) as exc:
        raise AppError(
            503,
            "SERVICE_UNAVAILABLE",
            "Gagal menyimpan riwayat analisis URL ke database SQLite.",
        ) from exc

    return PredictUrlResponse(
        id=row_id,
        source_type="url",
        source_url=scraped.source_url,
        source_domain=scraped.source_domain,
        body_excerpt=scraped.body_excerpt,
        scrape_time_ms=scraped.scrape_time_ms,
        created_at=created_at,
        **prediction,
    )


@app.post("/api/v1/predict-batch", response_model=PredictBatchResponse)
def post_predict_batch(payload: PredictBatchRequest) -> PredictBatchResponse:
    _ensure_ml_ready()
    raw_results = predict_batch(payload.titles)

    if payload.save_history:
        try:
            insert_batch_history_records(raw_results)
        except (sqlite3.Error, OSError) as exc:
            raise AppError(
                503,
                "SERVICE_UNAVAILABLE",
                "Gagal menyimpan riwayat batch ke database SQLite.",
            ) from exc

    items = [
        BatchPredictionItem(index=idx, **res)
        for idx, res in enumerate(raw_results)
    ]
    total_items = len(items)
    clickbait_count = sum(1 for item in items if item.label == "clickbait")
    non_clickbait_count = total_items - clickbait_count
    avg_score = round(
        sum(item.clickbait_score for item in items) / total_items,
        2,
    )
    total_inference_ms = round(
        sum(item.inference_time_ms for item in items),
        2,
    )

    summary = BatchSummary(
        total_items=total_items,
        clickbait_count=clickbait_count,
        non_clickbait_count=non_clickbait_count,
        clickbait_ratio=round(clickbait_count / total_items, 4),
        average_clickbait_score=avg_score,
        total_inference_time_ms=total_inference_ms,
    )
    return PredictBatchResponse(items=items, summary=summary)


@app.get("/api/v1/history", response_model=HistoryResponse)
def get_history(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    label: PredictionLabel | None = Query(None),
    risk_category: RiskCategory | None = Query(None),
    source_type: SourceType | None = Query(None),
    q: str | None = Query(None, max_length=200),
) -> HistoryResponse:
    try:
        rows, pagination = query_history(
            page=page,
            page_size=page_size,
            label=label,
            risk_category=risk_category,
            source_type=source_type,
            q=q,
        )
    except (sqlite3.Error, OSError) as exc:
        raise AppError(
            503,
            "SERVICE_UNAVAILABLE",
            "Gagal membaca riwayat analisis dari database SQLite.",
        ) from exc

    return HistoryResponse(data=rows, pagination=pagination)


@app.get("/api/v1/training-epochs", response_model=TrainingEpochsResponse)
def get_training_epochs() -> TrainingEpochsResponse:
    if not EPOCH_HISTORY_PATH.is_file():
        raise AppError(
            404,
            "NOT_FOUND",
            "Riwayat pelatihan per epoch belum tersedia. Jalankan python scripts/train_epoch_monitor.py terlebih dahulu.",
        )
    try:
        return TrainingEpochsResponse.model_validate_json(
            EPOCH_HISTORY_PATH.read_text(encoding="utf-8")
        )
    except (OSError, ValueError) as exc:
        raise AppError(
            503,
            "SERVICE_UNAVAILABLE",
            "Berkas riwayat pelatihan per epoch tidak dapat dibaca atau formatnya tidak valid.",
        ) from exc


@app.get("/api/v1/training-epochs/stream")
def get_training_epochs_stream(
    epochs: int = Query(25, ge=5, le=50),
    batch_size: int = Query(128, ge=16, le=1024),
) -> TrainingStreamingResponse:
    try:
        stream = open_training_stream(epochs, batch_size)
    except DatasetMissingError as exc:
        raise AppError(
            503,
            "SERVICE_UNAVAILABLE",
            "Dataset pelatihan data/processed/clickid_ready.csv belum tersedia.",
        ) from exc
    except TrainingBusyError as exc:
        raise AppError(
            409,
            "TRAINING_ALREADY_RUNNING",
            "Simulasi pelatihan lain sedang berjalan. Tunggu hingga selesai atau hentikan terlebih dahulu.",
        ) from exc
    return TrainingStreamingResponse(stream)


@app.get("/api/v1/benchmark/stream")
def get_benchmark_stream(
    iterations: int = Query(5, ge=3, le=20),
) -> BenchmarkStreamingResponse:
    _ensure_ml_ready()
    try:
        stream = open_benchmark_stream(iterations)
    except BenchmarkBusyError as exc:
        raise AppError(
            409,
            "BENCHMARK_ALREADY_RUNNING",
            "Simulasi benchmark lain sedang berjalan. Tunggu hingga selesai atau hentikan terlebih dahulu.",
        ) from exc
    return BenchmarkStreamingResponse(stream)


@app.get("/api/v1/testing/stream")
def get_testing_stream() -> TestingStreamingResponse:
    if not _is_live_testing_stream_allowed():
        raise AppError(
            403,
            "FEATURE_DISABLED",
            "Fitur Live Pytest Suite dinonaktifkan pada mode deployment publik ini.",
        )
    try:
        handle = open_testing_stream()
    except TestingBusyError as exc:
        raise AppError(
            409,
            "TEST_RUN_ALREADY_RUNNING",
            "Eksekusi pengujian pytest lain sedang berjalan. Tunggu hingga selesai atau hentikan terlebih dahulu.",
        ) from exc
    return TestingStreamingResponse(handle)


@app.post("/api/v1/inspect-preprocessing", response_model=InspectPreprocessingResponse)
def post_inspect_preprocessing(payload: InspectPreprocessingRequest) -> InspectPreprocessingResponse:
    return inspect_preprocessing(payload.title)


@app.get("/api/v1/evaluation-summary", response_model=EvaluationSummaryResponse)
def get_evaluation_summary() -> EvaluationSummaryResponse:
    return build_evaluation_summary()


@app.get("/api/v1/evaluation-confusion-matrix")
def get_evaluation_confusion_matrix() -> Response:
    path = confusion_matrix_svg_path()
    try:
        content = path.read_bytes()
    except OSError as exc:
        raise AppError(404, "NOT_FOUND", "Gambar Confusion Matrix belum tersedia.") from exc
    return Response(
        content=content,
        media_type="image/svg+xml",
        headers={
            "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'",
            "X-Content-Type-Options": "nosniff",
        },
    )


@app.post("/api/v1/feedback", response_model=FeedbackResponse, status_code=201)
def post_feedback(
    payload: FeedbackRequest,
    response: Response,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> FeedbackResponse:
    cleaned_key: str | None = None
    if idempotency_key is not None:
        cleaned_key = idempotency_key.strip()
        if len(cleaned_key) < 1 or len(cleaned_key) > 128:
            raise AppError(
                422,
                "VALIDATION_ERROR",
                "Header Idempotency-Key wajib memiliki panjang 1 hingga 128 karakter.",
                details=[
                    {
                        "field": "Idempotency-Key",
                        "issue": "Panjang header Idempotency-Key setelah dipangkas spasi harus 1..128 karakter.",
                    }
                ],
            )

    try:
        result, is_replayed = save_feedback(
            payload_dict=payload.model_dump(),
            idempotency_key=cleaned_key,
        )
    except AnalysisNotFoundError as exc:
        raise AppError(404, "NOT_FOUND", str(exc)) from exc
    except IdempotencyKeyReusedError as exc:
        raise AppError(422, "IDEMPOTENCY_KEY_REUSED", str(exc)) from exc
    except IdempotencyConflictError as exc:
        raise AppError(409, "IDEMPOTENCY_CONFLICT", str(exc)) from exc
    except (sqlite3.Error, OSError) as exc:
        raise AppError(
            503,
            "SERVICE_UNAVAILABLE",
            "Gagal menyimpan umpan balik ke database SQLite.",
        ) from exc

    if is_replayed:
        response.headers["Idempotent-Replayed"] = "true"

    return FeedbackResponse(**result)


def _is_reserved_non_spa_path(path: str) -> bool:
    cleaned = path.lstrip("/")
    if cleaned == "openapi.json":
        return True
    first_segment = cleaned.split("/", 1)[0]
    return first_segment in SPA_RESERVED_PREFIXES


class _SpaFallbackRoute(APIRoute):
    def matches(self, scope: dict[str, Any]) -> tuple[Match, dict[str, Any]]:
        if scope.get("type") == "http":
            if scope.get("method") not in {"GET", "HEAD"}:
                return Match.NONE, {}
            if _is_reserved_non_spa_path(str(scope.get("path", ""))):
                return Match.NONE, {}
            if not (FRONTEND_DIST_DIR / "index.html").is_file():
                return Match.NONE, {}
        return super().matches(scope)


def serve_frontend_spa(request: Request, full_path: str) -> FileResponse:
    dist_dir = FRONTEND_DIST_DIR.resolve()
    index_file = dist_dir / "index.html"
    if not index_file.is_file() or _is_reserved_non_spa_path(request.url.path):
        raise AppError(
            404,
            "NOT_FOUND",
            "Sumber daya atau endpoint yang diminta tidak ditemukan.",
        )

    raw_path = (request.scope.get("raw_path") or b"").decode("latin-1", errors="ignore")
    raw_unquoted = unquote(raw_path.partition("?")[0])
    if "\\" in raw_unquoted or ".." in (seg for seg in raw_unquoted.split("/") if seg):
        raise AppError(
            404,
            "NOT_FOUND",
            "Sumber daya atau endpoint yang diminta tidak ditemukan.",
        )

    rel_path = full_path.lstrip("/")
    if not rel_path:
        return FileResponse(index_file, media_type="text/html")

    if "\\" in full_path:
        raise AppError(
            404,
            "NOT_FOUND",
            "Sumber daya atau endpoint yang diminta tidak ditemukan.",
        )

    parts = [part for part in rel_path.split("/") if part]
    if any(part == ".." or part.startswith(".") for part in parts):
        raise AppError(
            404,
            "NOT_FOUND",
            "Sumber daya atau endpoint yang diminta tidak ditemukan.",
        )

    candidate = (dist_dir / rel_path).resolve()
    if not candidate.is_relative_to(dist_dir):
        raise AppError(
            404,
            "NOT_FOUND",
            "Sumber daya atau endpoint yang diminta tidak ditemukan.",
        )

    if candidate.is_file():
        return FileResponse(candidate)

    if parts[0] == "assets":
        raise AppError(
            404,
            "NOT_FOUND",
            "Aset statis tidak ditemukan.",
        )

    return FileResponse(index_file, media_type="text/html")


app.router.add_api_route(
    "/{full_path:path}",
    serve_frontend_spa,
    methods=["GET", "HEAD"],
    include_in_schema=False,
    route_class_override=_SpaFallbackRoute,
)
