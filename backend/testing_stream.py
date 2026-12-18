"""Runner pytest live terisolasi via SSE dengan SQLite sementara (data/indoclickbait.db tidak disentuh)."""

import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import anyio
from starlette.responses import StreamingResponse

ROOT_DIR = Path(__file__).resolve().parents[1]
TESTING_LOCK = threading.Lock()

SUITE_FILES = [
    "tests/test_preprocessing.py",
    "tests/test_predictor.py",
    "tests/test_api.py",
]

SELECTED_RE = re.compile(r"(\d+)\s+selected\b")
COLLECTED_RE = re.compile(r"collected\s+(\d+)\s+items?\b")
CASE_RE = re.compile(
    r"^(tests[\\/][^:\s]+::.+?)\s+(PASSED|FAILED|SKIPPED|ERROR)(?:\s+\[\s*(\d+)%\])?\s*$"
)
DURATION_RE = re.compile(r"\bin\s+(\d+(?:\.\d+)?)s\b")


class TestingBusyError(Exception):
    """Eksekusi pengujian live lain masih berjalan."""


@dataclass
class TestingStreamHandle:
    stream: Iterator[str]
    abort: Callable[[], None]


def _sse(data: dict[str, Any], event: str | None = None) -> str:
    head = f"event: {event}\n" if event else ""
    return f"{head}data: {json.dumps(data, ensure_ascii=False)}\n\n"


def classify_test_category(file_path: str, test_name: str) -> str:
    file_norm = file_path.replace("\\", "/").lower()
    name_norm = test_name.lower()
    if file_norm.endswith("test_preprocessing.py"):
        return "NLP Preprocessing"
    if file_norm.endswith("test_predictor.py"):
        return "ML Predictor"
    if "ssrf" in name_norm:
        return "Anti-SSRF Security"
    if "idempotency" in name_norm:
        return "Idempotency"
    if name_norm.startswith("test_auth_") or "rate_limit" in name_norm or "api_key" in name_norm:
        return "Commercial Auth & Rate Limiter"
    if "_stream" in name_norm:
        return "SSE Streaming"
    return "REST API Contract"


def _terminate_process(proc: Any) -> None:
    if proc is None or proc.poll() is not None:
        return
    try:
        proc.terminate()
        proc.wait(timeout=3.0)
    except Exception:
        try:
            proc.kill()
            proc.wait(timeout=2.0)
        except Exception:
            pass


def _generate(proc_holder: dict[str, Any]) -> Iterator[str]:
    temp_dir: tempfile.TemporaryDirectory[str] | None = None
    try:
        yield ""
        yield ": menyiapkan subproses pytest terisolasi\n\n"
        try:
            t0 = time.perf_counter()
            temp_dir = tempfile.TemporaryDirectory(
                prefix="indoclickbait_pytest_",
                ignore_cleanup_errors=True,
            )
            isolated_db = Path(temp_dir.name) / "isolated_pytest.db"

            env = os.environ.copy()
            env["INDOCLICKBAIT_DB_PATH"] = str(isolated_db)
            env["PYTHONUNBUFFERED"] = "1"
            env["REQUIRE_API_KEY"] = "false"
            env["ALLOW_LIVE_TESTING_STREAM"] = "true"

            cmd = [
                sys.executable,
                "-m",
                "pytest",
                "-v",
                "--tb=short",
                "-o",
                "console_output_style=classic",
                "-k",
                "not test_testing_stream_live",
            ]

            proc = subprocess.Popen(
                cmd,
                cwd=str(ROOT_DIR),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
            )
            proc_holder["proc"] = proc

            yield _sse(
                {
                    "suite_files": list(SUITE_FILES),
                    "isolated_db": True,
                },
                "start",
            )

            expected_total = 0
            index = 0
            passed = 0
            failed = 0
            skipped = 0
            parsed_duration: float | None = None

            if proc.stdout is not None:
                for raw_line in proc.stdout:
                    line = raw_line.strip()
                    if not line:
                        continue

                    sel_match = SELECTED_RE.search(line)
                    if sel_match:
                        expected_total = int(sel_match.group(1))
                    else:
                        col_match = COLLECTED_RE.search(line)
                        if col_match and expected_total == 0:
                            expected_total = int(col_match.group(1))

                    case_match = CASE_RE.match(line)
                    if case_match:
                        nodeid = case_match.group(1).replace("\\", "/")
                        raw_status = case_match.group(2)
                        status = "FAILED" if raw_status == "ERROR" else raw_status
                        parts = nodeid.split("::")
                        file_part = parts[0]
                        test_name = "::".join(parts[1:])

                        index += 1
                        if status == "PASSED":
                            passed += 1
                        elif status == "FAILED":
                            failed += 1
                        else:
                            skipped += 1

                        if expected_total > 0:
                            progress_pct = round(min(100.0, (index / expected_total) * 100.0), 1)
                        elif case_match.group(3):
                            progress_pct = float(case_match.group(3))
                        else:
                            progress_pct = 0.0

                        yield _sse(
                            {
                                "index": index,
                                "nodeid": nodeid,
                                "file": file_part,
                                "category": classify_test_category(file_part, test_name),
                                "test_name": test_name,
                                "status": status,
                                "progress_pct": progress_pct,
                            }
                        )
                        continue

                    if line.startswith("=") and line.endswith("="):
                        dur_match = DURATION_RE.search(line)
                        if dur_match:
                            parsed_duration = round(float(dur_match.group(1)), 2)

            exit_code = int(proc.wait(timeout=10.0) or 0)
            total = passed + failed + skipped
            pass_rate_pct = round((passed / total) * 100.0, 2) if total > 0 else 0.0
            duration_sec = (
                parsed_duration
                if parsed_duration is not None
                else round(time.perf_counter() - t0, 2)
            )
            yield _sse(
                {
                    "total": total,
                    "passed": passed,
                    "failed": failed,
                    "skipped": skipped,
                    "pass_rate_pct": pass_rate_pct,
                    "duration_sec": duration_sec,
                    "exit_code": exit_code,
                },
                "done",
            )
        except Exception:
            yield _sse(
                {
                    "code": "INTERNAL_ERROR",
                    "message": "Eksekusi suite pytest terhenti karena kesalahan di sisi server.",
                },
                "error",
            )
    finally:
        _terminate_process(proc_holder.get("proc"))
        proc_obj = proc_holder.get("proc")
        if proc_obj is not None and getattr(proc_obj, "stdout", None) is not None:
            try:
                proc_obj.stdout.close()
            except Exception:
                pass
        if temp_dir is not None:
            try:
                temp_dir.cleanup()
            except OSError:
                pass
        TESTING_LOCK.release()


def close_testing_stream(handle: TestingStreamHandle, timeout_seconds: float = 30.0) -> None:
    handle.abort()
    deadline = time.monotonic() + timeout_seconds
    while True:
        try:
            handle.stream.close()  # type: ignore[attr-defined]
            return
        except ValueError:
            if time.monotonic() >= deadline:
                return
            time.sleep(0.05)


class TestingStreamingResponse(StreamingResponse):
    """SSE yang menghentikan subproses pytest dan melepas kunci saat klien memutus koneksi."""

    def __init__(self, handle: TestingStreamHandle) -> None:
        super().__init__(
            handle.stream,
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"},
        )
        self._handle = handle

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        try:
            await super().__call__(scope, receive, send)
        finally:
            with anyio.CancelScope(shield=True):
                await anyio.to_thread.run_sync(close_testing_stream, self._handle)


def open_testing_stream() -> TestingStreamHandle:
    if not TESTING_LOCK.acquire(blocking=False):
        raise TestingBusyError
    proc_holder: dict[str, Any] = {"proc": None}

    def abort() -> None:
        _terminate_process(proc_holder.get("proc"))

    stream = _generate(proc_holder)
    next(stream)
    return TestingStreamHandle(stream=stream, abort=abort)
