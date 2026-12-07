import hashlib
import json
import math
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

ROOT_DIR = Path(__file__).resolve().parents[1]
DEFAULT_DB_PATH = ROOT_DIR / "data" / "indoclickbait.db"

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS analysis_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_type TEXT NOT NULL,
    source_url TEXT,
    source_domain TEXT,
    title TEXT NOT NULL,
    label TEXT NOT NULL,
    clickbait_score REAL NOT NULL,
    risk_category TEXT NOT NULL,
    trigger_words_json TEXT NOT NULL,
    body_similarity REAL,
    pattern_similarity REAL NOT NULL,
    inference_time_ms REAL NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_history_created_id
    ON analysis_history(created_at DESC, id DESC);

CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    analysis_id INTEGER,
    title TEXT NOT NULL,
    predicted TEXT NOT NULL,
    actual TEXT NOT NULL,
    is_correction INTEGER NOT NULL,
    notes TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (analysis_id) REFERENCES analysis_history(id)
);

CREATE TABLE IF NOT EXISTS idempotency_keys (
    idempotency_key TEXT PRIMARY KEY,
    request_hash TEXT NOT NULL,
    status TEXT NOT NULL,
    response_json TEXT,
    created_at TEXT NOT NULL
);
"""


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def get_db_path() -> Path:
    raw = os.environ.get("INDOCLICKBAIT_DB_PATH", "").strip()
    return Path(raw) if raw else DEFAULT_DB_PATH


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    db_path = get_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=10.0)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        yield conn
    finally:
        conn.close()


def init_db() -> None:
    with get_connection() as conn:
        conn.executescript(SCHEMA_SQL)
        conn.commit()


def check_db_connection() -> bool:
    with get_connection() as conn:
        row = conn.execute("SELECT 1 AS ok").fetchone()
        return bool(row and row["ok"] == 1)


def insert_history_record(
    *,
    source_type: str,
    title: str,
    label: str,
    clickbait_score: float,
    risk_category: str,
    trigger_words: list[str],
    body_similarity: float | None,
    pattern_similarity: float,
    inference_time_ms: float,
    source_url: str | None = None,
    source_domain: str | None = None,
) -> tuple[int, str]:
    created_at = utc_now_iso()
    trigger_json = json.dumps(trigger_words, ensure_ascii=False)
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO analysis_history (
                source_type, source_url, source_domain, title, label,
                clickbait_score, risk_category, trigger_words_json,
                body_similarity, pattern_similarity, inference_time_ms, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                source_type,
                source_url,
                source_domain,
                title,
                label,
                clickbait_score,
                risk_category,
                trigger_json,
                body_similarity,
                pattern_similarity,
                inference_time_ms,
                created_at,
            ),
        )
        conn.commit()
        row_id = int(cursor.lastrowid)
    return row_id, created_at


def insert_batch_history_records(items: list[dict[str, Any]]) -> None:
    if not items:
        return
    created_at = utc_now_iso()
    rows = [
        (
            "batch",
            None,
            None,
            item["title"],
            item["label"],
            item["clickbait_score"],
            item["risk_category"],
            json.dumps(item["trigger_words"], ensure_ascii=False),
            item["body_similarity"],
            item["pattern_similarity"],
            item["inference_time_ms"],
            created_at,
        )
        for item in items
    ]
    with get_connection() as conn:
        conn.executemany(
            """
            INSERT INTO analysis_history (
                source_type, source_url, source_domain, title, label,
                clickbait_score, risk_category, trigger_words_json,
                body_similarity, pattern_similarity, inference_time_ms, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )
        conn.commit()


def _escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def query_history(
    *,
    page: int = 1,
    page_size: int = 20,
    label: str | None = None,
    risk_category: str | None = None,
    source_type: str | None = None,
    q: str | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    clauses: list[str] = []
    params: list[Any] = []

    if label:
        clauses.append("label = ?")
        params.append(label)
    if risk_category:
        clauses.append("risk_category = ?")
        params.append(risk_category)
    if source_type:
        clauses.append("source_type = ?")
        params.append(source_type)
    if q and q.strip():
        escaped = f"%{_escape_like(q.strip().lower())}%"
        clauses.append(
            "(LOWER(title) LIKE ? ESCAPE '\\' OR LOWER(COALESCE(source_domain, '')) LIKE ? ESCAPE '\\')"
        )
        params.extend([escaped, escaped])

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    offset = (page - 1) * page_size

    with get_connection() as conn:
        count_row = conn.execute(
            f"SELECT COUNT(*) AS cnt FROM analysis_history {where_sql}",
            params,
        ).fetchone()
        total_items = int(count_row["cnt"]) if count_row else 0

        if total_items == 0:
            return [], {
                "page": page,
                "page_size": page_size,
                "total_items": 0,
                "total_pages": 0,
                "has_next": False,
                "has_prev": False,
            }

        total_pages = math.ceil(total_items / page_size)
        rows = conn.execute(
            f"""
            SELECT
                id, source_type, source_url, source_domain, title, label,
                clickbait_score, risk_category, trigger_words_json,
                body_similarity, pattern_similarity, inference_time_ms, created_at
            FROM analysis_history
            {where_sql}
            ORDER BY created_at DESC, id DESC
            LIMIT ? OFFSET ?
            """,
            [*params, page_size, offset],
        ).fetchall()

    data = [
        {
            "id": int(r["id"]),
            "source_type": r["source_type"],
            "source_url": r["source_url"],
            "source_domain": r["source_domain"],
            "title": r["title"],
            "label": r["label"],
            "clickbait_score": float(r["clickbait_score"]),
            "risk_category": r["risk_category"],
            "trigger_words": json.loads(r["trigger_words_json"]),
            "body_similarity": (
                float(r["body_similarity"]) if r["body_similarity"] is not None else None
            ),
            "pattern_similarity": float(r["pattern_similarity"]),
            "inference_time_ms": float(r["inference_time_ms"]),
            "created_at": r["created_at"],
        }
        for r in rows
    ]

    pagination = {
        "page": page,
        "page_size": page_size,
        "total_items": total_items,
        "total_pages": total_pages,
        "has_next": page < total_pages,
        "has_prev": page > 1,
    }
    return data, pagination


class AnalysisNotFoundError(Exception):
    def __init__(self, analysis_id: int) -> None:
        super().__init__(f"Riwayat analisis dengan ID {analysis_id} tidak ditemukan.")
        self.analysis_id = analysis_id


class IdempotencyKeyReusedError(Exception):
    """Idempotency-Key dipakai ulang dengan isi payload berbeda."""


class IdempotencyConflictError(Exception):
    """Idempotency-Key yang sama masih berstatus in_progress."""


def compute_feedback_hash(payload_dict: dict[str, Any]) -> str:
    canonical = json.dumps(
        {
            "title": payload_dict.get("title"),
            "predicted": payload_dict.get("predicted"),
            "actual": payload_dict.get("actual"),
            "analysis_id": payload_dict.get("analysis_id"),
            "notes": payload_dict.get("notes"),
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _insert_feedback_tx(
    conn: sqlite3.Connection,
    payload_dict: dict[str, Any],
) -> dict[str, Any]:
    analysis_id = payload_dict.get("analysis_id")
    if analysis_id is not None:
        exists = conn.execute(
            "SELECT 1 FROM analysis_history WHERE id = ?",
            (analysis_id,),
        ).fetchone()
        if exists is None:
            raise AnalysisNotFoundError(int(analysis_id))

    created_at = utc_now_iso()
    is_correction = payload_dict["predicted"] != payload_dict["actual"]
    cursor = conn.execute(
        """
        INSERT INTO feedback (
            analysis_id, title, predicted, actual, is_correction, notes, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            analysis_id,
            payload_dict["title"],
            payload_dict["predicted"],
            payload_dict["actual"],
            1 if is_correction else 0,
            payload_dict.get("notes"),
            created_at,
        ),
    )
    feedback_id = int(cursor.lastrowid)
    return {
        "id": feedback_id,
        "analysis_id": analysis_id,
        "title": payload_dict["title"],
        "predicted": payload_dict["predicted"],
        "actual": payload_dict["actual"],
        "is_correction": is_correction,
        "notes": payload_dict.get("notes"),
        "created_at": created_at,
    }


def save_feedback(
    *,
    payload_dict: dict[str, Any],
    idempotency_key: str | None = None,
) -> tuple[dict[str, Any], bool]:
    if idempotency_key is None:
        with get_connection() as conn:
            result = _insert_feedback_tx(conn, payload_dict)
            conn.commit()
            return result, False

    req_hash = compute_feedback_hash(payload_dict)
    with get_connection() as conn:
        try:
            conn.execute(
                """
                INSERT INTO idempotency_keys (
                    idempotency_key, request_hash, status, response_json, created_at
                )
                VALUES (?, ?, 'in_progress', NULL, ?)
                """,
                (idempotency_key, req_hash, utc_now_iso()),
            )
            conn.commit()
        except sqlite3.IntegrityError as exc:
            existing = conn.execute(
                """
                SELECT request_hash, status, response_json
                FROM idempotency_keys
                WHERE idempotency_key = ?
                """,
                (idempotency_key,),
            ).fetchone()
            if existing is None:
                raise IdempotencyConflictError(
                    "Permintaan dengan Idempotency-Key yang sama sedang diproses."
                ) from exc
            if existing["request_hash"] != req_hash:
                raise IdempotencyKeyReusedError(
                    "Idempotency-Key yang sama tidak boleh dikirim ulang dengan isi payload berbeda."
                ) from exc
            if existing["status"] != "completed" or not existing["response_json"]:
                raise IdempotencyConflictError(
                    "Permintaan dengan Idempotency-Key yang sama masih berstatus sedang diproses."
                ) from exc
            return json.loads(existing["response_json"]), True

        try:
            result = _insert_feedback_tx(conn, payload_dict)
            conn.execute(
                """
                UPDATE idempotency_keys
                SET status = 'completed', response_json = ?
                WHERE idempotency_key = ?
                """,
                (json.dumps(result, ensure_ascii=False), idempotency_key),
            )
            conn.commit()
            return result, False
        except Exception:
            conn.rollback()
            conn.execute(
                "DELETE FROM idempotency_keys WHERE idempotency_key = ? AND status = 'in_progress'",
                (idempotency_key,),
            )
            conn.commit()
            raise
