"""Simulasi pelatihan per Epoch dalam memori untuk SSE (tidak menulis model maupun laporan ke disk)."""

import json
import threading
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import anyio
from starlette.responses import StreamingResponse

ROOT_DIR = Path(__file__).resolve().parents[1]
# Sama dengan ml.train.MAIN_DATA_PATH; dipakai untuk pengecekan cepat sebelum kunci diambil.
DATASET_PATH = ROOT_DIR / "data" / "processed" / "clickid_ready.csv"
TRAINING_LOCK = threading.Lock()
_split_cache: tuple[Any, Any, Any, Any] | None = None


class TrainingBusyError(Exception):
    """Simulasi lain masih berjalan."""


class DatasetMissingError(Exception):
    """Dataset pelatihan belum tersedia."""


def _load_split() -> tuple[Any, Any, Any, Any]:
    """Ekstraksi fitur hibrida sekali per proses (dipanggil hanya saat kunci dipegang)."""
    global _split_cache
    if _split_cache is None:
        from scripts.train_epoch_monitor import prepare_split

        _split_cache = prepare_split()
    return _split_cache


def _sse(data: dict[str, Any], event: str | None = None) -> str:
    head = f"event: {event}\n" if event else ""
    return f"{head}data: {json.dumps(data, ensure_ascii=False)}\n\n"


def _generate(epochs: int, batch_size: int) -> Iterator[str]:
    try:
        yield ""  # pemanasan: memastikan blok finally aktif sebelum respons dikembalikan
        yield ": menyiapkan fitur hibrida\n\n"
        try:
            from scripts.train_epoch_monitor import iter_epochs

            x_train, x_val, y_train, y_val = _load_split()
            yield _sse(
                {
                    "total_epochs": epochs,
                    "batch_size": batch_size,
                    "train_rows": int(x_train.shape[0]),
                    "val_rows": int(x_val.shape[0]),
                    "num_features": int(x_train.shape[1]),
                },
                "start",
            )
            best: dict[str, Any] | None = None
            total_ms = 0.0
            for row in iter_epochs(x_train, y_train, x_val, y_val, epochs, batch_size):
                total_ms += row["epoch_time_ms"]
                if best is None or (row["val_f1"], -row["val_loss"]) > (best["val_f1"], -best["val_loss"]):
                    best = row
                yield _sse(row)
            yield _sse(
                {
                    "total_epochs": epochs,
                    "best_epoch": best["epoch"] if best else None,
                    "best_epoch_metric": "val_f1",
                    "total_time_ms": round(total_ms, 2),
                },
                "done",
            )
        except Exception:
            yield _sse(
                {"code": "INTERNAL_ERROR", "message": "Simulasi pelatihan terhenti karena kesalahan di sisi server."},
                "error",
            )
    finally:
        TRAINING_LOCK.release()


def close_stream(stream: Iterator[str], timeout_seconds: float = 60.0) -> None:
    """Tutup generator agar `finally` melepas kunci; menunggu bila satu epoch masih dieksekusi di thread lain."""
    deadline = time.monotonic() + timeout_seconds
    while True:
        try:
            stream.close()  # type: ignore[attr-defined]
            return
        except ValueError:
            if time.monotonic() >= deadline:
                return
            time.sleep(0.05)


class TrainingStreamingResponse(StreamingResponse):
    """SSE yang menjamin generator ditutup (dan kunci dilepas) saat klien memutus koneksi."""

    def __init__(self, stream: Iterator[str]) -> None:
        super().__init__(
            stream,
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"},
        )
        self._stream = stream

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        try:
            await super().__call__(scope, receive, send)
        finally:
            with anyio.CancelScope(shield=True):
                await anyio.to_thread.run_sync(close_stream, self._stream)


def open_training_stream(epochs: int, batch_size: int) -> Iterator[str]:
    """Ambil kunci lalu kembalikan generator SSE yang melepas kunci di `finally` (termasuk saat ditutup)."""
    if not DATASET_PATH.is_file():
        raise DatasetMissingError
    if not TRAINING_LOCK.acquire(blocking=False):
        raise TrainingBusyError
    stream = _generate(epochs, batch_size)
    next(stream)
    return stream
