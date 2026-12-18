"""Benchmark live skalabilitas algoritma & Big-O di memori untuk SSE (tanpa menulis berkas laporan)."""

import csv
import json
import math
import statistics
import threading
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import anyio
from starlette.responses import StreamingResponse

from ml.predictor import predict_batch, predict_title

ROOT_DIR = Path(__file__).resolve().parents[1]
DATASET_PATH = ROOT_DIR / "data" / "processed" / "clickid_ready.csv"
BENCHMARK_LOCK = threading.Lock()

SLA_TARGET_MS = 500.0
BATCH_SIZES = [1, 5, 10, 25, 50, 100]
COMPLEXITY_SPEC = {
    "preprocessing": "O(m)",
    "tfidf_transform": "O(m)",
    "linear_classifier": "O(s)",
    "pattern_memory_cosine": "O(k * s), k = 3313",
}

FALLBACK_HEADLINES: list[str] = [
    "Pemerintah Tetapkan Skema Baru Penyaluran Subsidi Energi Tepat Sasaran Tahun Depan",
    "TERUNGKAP! Begini Detik-Detik Rapat Panas di Parlemen yang Bikin Publik Heboh!",
    "Bank Indonesia Pertahankan Suku Bunga Acuan di Level 5,75 Persen Bulan Ini",
    "7 Fakta Kenaikan Harga Emas Pekan Ini, Nomor 4 Bikin Investor Melongo!",
    "Timnas Indonesia Raih Kemenangan Tiga Gol Tanpa Balas pada Laga Kualifikasi",
    "Ternyata Ini Rahasia Pelatih Timnas Indonesia Menang Telak, Nomor 3 Bikin Kaget!",
    "Festival Film Indonesia Umumkan Daftar Nominasi Resmi dari Lima Belas Kategori",
    "Intip 5 Potret Rumah Mewah Artis Terkenal Ini yang Bikin Netizen Salfok!",
    "Badan Riset Nasional Luncurkan Satelit Pemantau Cuaca Maritim Generasi Terbaru",
    "Hati-Hati! Ini Dia 6 Ciri Aplikasi Palsu yang Diam-Diam Bikin Saldo Terkuras!",
    "Kementerian Keuangan Laporkan Realisasi Pendapatan Negara Tumbuh Positif",
    "Waduh! Gara-Gara Kebijakan Baru Ini Harga Saham Emiten Ritel Langsung Anjlok?",
    "BMKG Prakirakan Hujan Lebat Disertai Angin Kencang di Sejumlah Wilayah Pesisir",
    "Tak Disangka! Ternyata Ini Alasan Mengejutkan Pejabat Daerah Itu Mundur Mendadak",
    "DPR Gelar Rapat Paripurna Pengesahan Rancangan Undang-Undang Perlindungan Data",
    "Siapa Sangka! Sosok Pemain Muda Ini Bikin Suporter Lawan Terdiam di Stadion!",
    "OJK Catat Pertumbuhan Kredit Perbankan Nasional Tembus Dua Digit Akhir Kuartal",
    "Astaga! Begini Pengakuan Mengejutkan Selebritas Itu Usai Viral di Media Sosial",
    "Peneliti Institut Teknologi Bandung Kembangkan Baterai Ramah Lingkungan Berbahan Lokal",
    "Awas! Modus Penipuan Pesan Singkat Berkedok Kurir Paket Ini Kembali Marak!",
]

_corpus_cache: tuple[str, list[str]] | None = None


class BenchmarkBusyError(Exception):
    """Benchmark live lain masih berjalan."""


def _sse(data: dict[str, Any], event: str | None = None) -> str:
    head = f"event: {event}\n" if event else ""
    return f"{head}data: {json.dumps(data, ensure_ascii=False)}\n\n"


def _percentile(sorted_values: list[float], pct: float) -> float:
    if not sorted_values:
        return 0.0
    if len(sorted_values) == 1:
        return sorted_values[0]
    rank = (pct / 100.0) * (len(sorted_values) - 1)
    low = math.floor(rank)
    high = math.ceil(rank)
    if low == high:
        return sorted_values[low]
    weight = rank - low
    return sorted_values[low] * (1.0 - weight) + sorted_values[high] * weight


def _load_corpus_100() -> list[str]:
    global _corpus_cache
    cache_key = f"{DATASET_PATH}:{DATASET_PATH.is_file()}"
    if _corpus_cache is not None and _corpus_cache[0] == cache_key:
        return _corpus_cache[1]

    titles: list[str] = []
    seen: set[str] = set()
    if DATASET_PATH.is_file():
        try:
            csv.field_size_limit(max(csv.field_size_limit(), 10 * 1024 * 1024))
            with DATASET_PATH.open("r", encoding="utf-8", errors="replace") as fh:
                reader = csv.reader(fh)
                header = next(reader, None)
                title_idx = header.index("title") if header and "title" in header else 0
                for row in reader:
                    if len(row) <= title_idx:
                        continue
                    candidate = row[title_idx].strip()
                    if 3 <= len(candidate) <= 500 and candidate not in seen:
                        seen.add(candidate)
                        titles.append(candidate)
                        if len(titles) >= 100:
                            break
        except (OSError, csv.Error):
            pass

    for fallback in FALLBACK_HEADLINES:
        if len(titles) >= 100:
            break
        if fallback not in seen:
            seen.add(fallback)
            titles.append(fallback)

    idx = 0
    base = list(titles) or list(FALLBACK_HEADLINES)
    while len(titles) < 100:
        titles.append(f"{base[idx % len(base)]} (Sampel Benchmark {idx + 1})")
        idx += 1

    corpus = titles[:100]
    _corpus_cache = (cache_key, corpus)
    return corpus


def _generate(iterations: int) -> Iterator[str]:
    try:
        yield ""
        yield ": menyiapkan korpus benchmark\n\n"
        try:
            t_total = time.perf_counter()
            corpus = _load_corpus_100()
            predict_title(corpus[0])
            predict_batch(corpus[:10])

            yield _sse(
                {
                    "batch_sizes": list(BATCH_SIZES),
                    "iterations": iterations,
                    "sla_target_ms": SLA_TARGET_MS,
                    "complexity": dict(COMPLEXITY_SPEC),
                },
                "start",
            )

            rows: list[dict[str, Any]] = []
            for n_items in BATCH_SIZES:
                subset = corpus[:n_items]
                batch_samples: list[float] = []
                for _ in range(iterations):
                    t0 = time.perf_counter()
                    predict_batch(subset)
                    batch_samples.append((time.perf_counter() - t0) * 1000.0)

                seq_samples: list[float] = []
                for _ in range(iterations):
                    t0 = time.perf_counter()
                    for title in subset:
                        predict_title(title)
                    seq_samples.append((time.perf_counter() - t0) * 1000.0)

                ordered_batch = sorted(batch_samples)
                raw_batch_mean = statistics.fmean(ordered_batch)
                raw_batch_p95 = _percentile(ordered_batch, 95.0)
                raw_seq_mean = statistics.fmean(seq_samples)

                cost_per_title = raw_batch_mean / n_items
                throughput = (n_items / raw_batch_mean) * 1000.0 if raw_batch_mean > 0 else 0.0
                speedup = raw_seq_mean / raw_batch_mean if raw_batch_mean > 0 else 1.0
                within_sla = bool(raw_batch_p95 < SLA_TARGET_MS)

                row = {
                    "batch_size": n_items,
                    "batch_mean_ms": round(raw_batch_mean, 3),
                    "batch_p95_ms": round(raw_batch_p95, 3),
                    "sequential_mean_ms": round(raw_seq_mean, 3),
                    "cost_per_title_ms": round(cost_per_title, 4),
                    "throughput_titles_per_sec": round(throughput, 2),
                    "vectorization_speedup": round(speedup, 2),
                    "within_sla": within_sla,
                }
                rows.append(row)
                yield _sse(row)

            batch_100 = next((r["batch_mean_ms"] for r in rows if r["batch_size"] == 100), None)
            yield _sse(
                {
                    "max_speedup": round(max((r["vectorization_speedup"] for r in rows), default=1.0), 2),
                    "batch_100_mean_ms": batch_100,
                    "all_within_sla": all(r["within_sla"] for r in rows),
                    "total_time_ms": round((time.perf_counter() - t_total) * 1000.0, 2),
                },
                "done",
            )
        except Exception:
            yield _sse(
                {
                    "code": "INTERNAL_ERROR",
                    "message": "Benchmark live terhenti karena kesalahan di sisi server.",
                },
                "error",
            )
    finally:
        BENCHMARK_LOCK.release()


def close_stream(stream: Iterator[str], timeout_seconds: float = 60.0) -> None:
    deadline = time.monotonic() + timeout_seconds
    while True:
        try:
            stream.close()  # type: ignore[attr-defined]
            return
        except ValueError:
            if time.monotonic() >= deadline:
                return
            time.sleep(0.05)


class BenchmarkStreamingResponse(StreamingResponse):
    """SSE yang menjamin generator ditutup dan kunci dilepas saat klien memutus koneksi."""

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


def open_benchmark_stream(iterations: int) -> Iterator[str]:
    if not BENCHMARK_LOCK.acquire(blocking=False):
        raise BenchmarkBusyError
    stream = _generate(iterations)
    next(stream)
    return stream
