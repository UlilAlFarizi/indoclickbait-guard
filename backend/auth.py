from collections import deque
import hmac
import math
import os
import threading
import time
from typing import Any, Literal

from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader

TierName = Literal["free", "pro"]

DEFAULT_API_KEYS_SPEC = "icg_free_demo_2026:free,icg_pro_redaksi_2026:pro"
TIER_LIMITS_PER_MINUTE: dict[TierName, int] = {
    "free": 10,
    "pro": 120,
}
WINDOW_SECONDS = 60.0

EXEMPT_PATHS = {
    "/api/v1/health",
    "/docs",
    "/docs/oauth2-redirect",
    "/redoc",
    "/openapi.json",
}

optional_api_key_header = APIKeyHeader(
    name="X-API-Key",
    scheme_name="CommercialAPIKey",
    description=(
        "Kunci paket komersial opsional (contoh: icg_free_demo_2026 untuk Free Demo "
        "atau icg_pro_redaksi_2026 untuk Media Pro)."
    ),
    auto_error=False,
)

_rate_lock = threading.Lock()
_request_windows: dict[str, deque[float]] = {}


def reset_rate_limiter() -> None:
    with _rate_lock:
        _request_windows.clear()


def _is_api_key_required() -> bool:
    raw = os.getenv("REQUIRE_API_KEY", "false").strip().lower()
    return raw in {"1", "true", "yes", "on"}


def _load_configured_keys() -> list[tuple[str, TierName]]:
    raw_spec = os.getenv("INDOCLICKBAIT_API_KEYS", DEFAULT_API_KEYS_SPEC).strip()
    if not raw_spec:
        raw_spec = DEFAULT_API_KEYS_SPEC

    parsed: list[tuple[str, TierName]] = []
    for item in raw_spec.split(","):
        entry = item.strip()
        if not entry:
            continue
        if ":" in entry:
            key_part, tier_part = entry.split(":", 1)
            token = key_part.strip()
            tier_norm = tier_part.strip().lower()
        else:
            token = entry
            tier_norm = "free"

        if not token:
            continue
        tier: TierName = "pro" if tier_norm == "pro" else "free"
        parsed.append((token, tier))
    return parsed


def _match_api_key(provided_key: str) -> tuple[str, TierName] | None:
    provided_bytes = provided_key.encode("utf-8")
    matched: tuple[str, TierName] | None = None

    for token, tier in _load_configured_keys():
        token_ok = hmac.compare_digest(provided_bytes, token.encode("utf-8"))
        spec_ok = hmac.compare_digest(provided_bytes, f"{token}:{tier}".encode("utf-8"))
        if (token_ok or spec_ok) and matched is None:
            matched = (token, tier)

    return matched


def _peek_remaining(token: str, limit: int, now: float) -> int:
    cutoff = now - WINDOW_SECONDS
    with _rate_lock:
        bucket = _request_windows.get(token)
        if not bucket:
            return limit
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        return max(0, limit - len(bucket))


def _consume_quota(token: str, limit: int, now: float) -> tuple[bool, int, int]:
    cutoff = now - WINDOW_SECONDS
    with _rate_lock:
        bucket = _request_windows.setdefault(token, deque())
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

        if len(bucket) >= limit:
            retry_after = max(1, math.ceil(WINDOW_SECONDS - (now - bucket[0])))
            return False, 0, retry_after

        bucket.append(now)
        remaining = max(0, limit - len(bucket))
        return True, remaining, 0


def _auth_error_response(
    status_code: int,
    code: str,
    message: str,
    details: Any | None = None,
    headers: dict[str, str] | None = None,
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
        headers=headers,
    )


def _is_exempt_from_api_key(normalized_path: str) -> bool:
    """Bebaskan health check, dokumentasi OpenAPI, serta seluruh path non-API (SPA `/` & `/assets/*`)."""
    return normalized_path in EXEMPT_PATHS or not normalized_path.startswith("/api/v1/")


async def commercial_api_key_middleware(request: Request, call_next):
    if request.method == "OPTIONS":
        return await call_next(request)

    normalized_path = request.url.path.rstrip("/") or "/"
    if _is_exempt_from_api_key(normalized_path):
        return await call_next(request)

    require_key = _is_api_key_required()
    raw_header = request.headers.get("X-API-Key")
    provided_key = raw_header.strip() if raw_header is not None else ""

    if not require_key and raw_header is None:
        return await call_next(request)

    if not provided_key:
        return _auth_error_response(
            status_code=401,
            code="UNAUTHORIZED_API_KEY",
            message=(
                "Header X-API-Key wajib disertakan untuk mengakses layanan ini. "
                "Gunakan kunci paket Free Demo atau Media Pro yang valid."
            ),
        )

    matched = _match_api_key(provided_key)
    if matched is None:
        return _auth_error_response(
            status_code=401,
            code="UNAUTHORIZED_API_KEY",
            message="Kunci X-API-Key tidak dikenali atau tidak aktif.",
        )

    canonical_token, tier = matched
    limit = TIER_LIMITS_PER_MINUTE[tier]
    now = time.monotonic()

    if tier == "free" and normalized_path == "/api/v1/predict-batch":
        remaining = _peek_remaining(canonical_token, limit, now)
        return _auth_error_response(
            status_code=403,
            code="TIER_UPGRADE_REQUIRED",
            message=(
                "Pemeriksaan massal (/api/v1/predict-batch) khusus untuk paket Media Pro. "
                "Silakan beralih ke kunci paket Media Pro untuk memproses hingga 100 judul sekaligus."
            ),
            details={"current_tier": tier, "required_tier": "pro"},
            headers={
                "X-RateLimit-Tier": tier,
                "X-RateLimit-Limit": str(limit),
                "X-RateLimit-Remaining": str(remaining),
            },
        )

    allowed, remaining, retry_after = _consume_quota(canonical_token, limit, now)
    if not allowed:
        return _auth_error_response(
            status_code=429,
            code="RATE_LIMIT_EXCEEDED",
            message=(
                f"Kuota paket {tier.upper()} ({limit} permintaan/menit) telah habis. "
                f"Silakan coba kembali dalam {retry_after} detik."
            ),
            details={
                "tier": tier,
                "limit_per_minute": limit,
                "retry_after_seconds": retry_after,
            },
            headers={
                "Retry-After": str(retry_after),
                "X-RateLimit-Tier": tier,
                "X-RateLimit-Limit": str(limit),
                "X-RateLimit-Remaining": "0",
            },
        )

    response = await call_next(request)
    response.headers["X-RateLimit-Tier"] = tier
    response.headers["X-RateLimit-Limit"] = str(limit)
    response.headers["X-RateLimit-Remaining"] = str(remaining)
    return response
