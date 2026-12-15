"""Benchmark empiris skalabilitas vektorisasi predict_batch dan latensi 6 endpoint FastAPI.

Mengukur:
1. Skalabilitas vektorisasi `ml.predictor.predict_batch` pada N = [1, 5, 10, 25, 50, 100]
   (mean, median, p95, biaya per judul, throughput, serta speedup terhadap loop sekuensial).
2. Latensi end-to-end 6 endpoint `/api/v1/*` FastAPI menggunakan database SQLite sementara
   dan stub HTML lokal untuk `/api/v1/predict-url` tanpa akses jaringan luar.

Output JSON disimpan ke `reports/benchmark_latency.json`.
"""

from __future__ import annotations

import csv
import json
import math
import os
import platform
import socket
import statistics
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from unittest.mock import patch

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from fastapi.testclient import TestClient  # noqa: E402
from ml.predictor import predict_batch, predict_title  # noqa: E402

EXTERNAL_CSV_PATH = ROOT_DIR / "data" / "external" / "uji_berita_2026.csv"
REPORT_PATH = ROOT_DIR / "reports" / "benchmark_latency.json"
SLA_TARGET_MS = 500.0
BATCH_SIZES = [1, 5, 10, 25, 50, 100]
BATCH_ITERATIONS = 30
SEQUENTIAL_ITERATIONS = 10
ENDPOINT_ITERATIONS = 25

CURATED_INDONESIAN_HEADLINES: list[str] = [
    # Politik & Pemerintahan
    "Pemerintah Tetapkan Skema Baru Penyaluran Subsidi Energi Tepat Sasaran Tahun Depan",
    "TERUNGKAP! Begini Detik-Detik Rapat Panas di Parlemen yang Bikin Publik Heboh!",
    "Komisi Pemilihan Umum Rampungkan Rekapitulasi Suara Tingkat Provinsi Tepat Waktu",
    "Tak Disangka! Ternyata Ini Alasan Mengejutkan Pejabat Daerah Itu Mundur Mendadak",
    "DPR Gelar Rapat Paripurna Pengesahan Rancangan Undang-Undang Perlindungan Data",
    "Inilah 5 Poin Penting Aturan Baru Reformasi Birokrasi yang Wajib Diketahui ASN!",
    "Kementerian Dalam Negeri Dorong Digitalisasi Layanan Administrasi Kependudukan Daerah",
    "Heboh! Pernyataan Tegas Menteri Ini di Sidang Kabinet Langsung Jadi Sorotan",
    "Mahkamah Konstitusi Bacakan Putusan Uji Materi Undang-Undang Administrasi Publik",
    "Jangan Sampai Keliru, Begini Cara Cek Status Penerima Bantuan Pendidikan Nasional!",
    # Ekonomi & Bisnis
    "Bank Indonesia Pertahankan Suku Bunga Acuan di Level 5,75 Persen Bulan Ini",
    "7 Fakta Kenaikan Harga Emas Pekan Ini, Nomor 4 Bikin Investor Melongo!",
    "Kementerian Keuangan Laporkan Realisasi Pendapatan Negara Tumbuh Positif",
    "Waduh! Gara-Gara Kebijakan Baru Ini Harga Saham Emiten Ritel Langsung Anjlok?",
    "OJK Catat Pertumbuhan Kredit Perbankan Nasional Tembus Dua Digit Akhir Kuartal",
    "Siapa Sangka! Sosok Pengusaha Muda Ini Rintis Ekspor Kopi Nusantara dari Desa",
    "Indeks Harga Saham Gabungan Ditutup Menguat pada Perdagangan Akhir Pekan",
    "Terungkap! Rahasia Mengatur Arus Kas Usaha Kecil agar Tahan Gejolak Inflasi",
    "Badan Pusat Statistik Umumkan Neraca Perdagangan Indonesia Kembali Mencetak Surplus",
    "Simak 6 Strategi Investasi Surat Berharga Negara bagi Pemula di Tahun Ini!",
    # Olahraga
    "Timnas Indonesia Raih Kemenangan Tiga Gol Tanpa Balas pada Laga Kualifikasi",
    "Ternyata Ini Rahasia Pelatih Timnas Indonesia Menang Telak, Nomor 3 Bikin Kaget!",
    "Persatuan Bulu Tangkis Seluruh Indonesia Umumkan Skuad Resmi Turnamen Asia",
    "Siapa Sangka! Sosok Pemain Muda Ini Bikin Suporter Lawan Terdiam di Stadion!",
    "Timnas Bulu Tangkis Beregu Putra Melaju ke Babak Semifinal Kejuaraan Internasional",
    "Bikin Haru! Begini Perjuangan Atlet Panjat Tebing Indonesia Meraih Medali Emas",
    "Operator Kompetisi Sepak Bola Nasional Terapkan Teknologi Video Wasit Secara Penuh",
    "Mengejutkan! Ini Dia 4 Calon Lawan Berat Wakil Indonesia di Perempat Final",
    "Pelatih Kepala Pastikan Kondisi Fisik Penjaga Gawang Utama Siap Tampil Besok",
    "Geger! Keputusan Wasit di Menit Akhir Pertandingan Ini Bikin Penonton Geram!",
    # Hiburan & Selebritas
    "Festival Film Indonesia Umumkan Daftar Nominasi Resmi dari Lima Belas Kategori",
    "Intip 5 Potret Rumah Mewah Artis Terkenal Ini yang Bikin Netizen Salfok!",
    "Konser Musik Orkestra Nasional Digelar di Taman Ismail Marzuki Akhir Pekan Ini",
    "Astaga! Begini Pengakuan Mengejutkan Selebritas Itu Usai Viral di Media Sosial",
    "Film Dokumenter Karya Sutradara Muda Indonesia Tembus Seleksi Festival Internasional",
    "Bikin Baper! Potret Kebersamaan Pasangan Aktor Ini Banjir Doa dari Penggemar",
    "Museum Nasional Gelar Pameran Arsip Musik Populer Nusantara Lintas Generasi",
    "Tak Disangka, Ternyata Ini Profesi Lama Komedian Terkenal Sebelum Masuk Televisi!",
    "Adaptasi Novel Sastra Klasik Indonesia Resmi Mulai Proses Pengambilan Gambar",
    "Waduh! Penampilan Baru Penyanyi Ini di Atas Panggung Bikin Warganet Pangling!",
    # Teknologi & Sains
    "Badan Riset Nasional Luncurkan Satelit Pemantau Cuaca Maritim Generasi Terbaru",
    "Hati-Hati! Ini Dia 6 Ciri Aplikasi Palsu yang Diam-Diam Bikin Saldo Terkuras!",
    "Peneliti Institut Teknologi Bandung Kembangkan Baterai Ramah Lingkungan Berbahan Lokal",
    "Bikin Merinding! Ternyata Begini Cara Kerja Algoritma Deepfake yang Sedang Viral",
    "BMKG Prakirakan Hujan Lebat Disertai Angin Kencang di Sejumlah Wilayah Pesisir",
    "Intip 5 Fitur Keamanan Tersembunyi di Peramban Modern yang Jarang Diketahui!",
    "Kementerian Komunikasi Perluas Jaringan Serat Optik ke Wilayah Kepulauan Terluar",
    "Terkuak! Penyebab Gangguan Pusat Data Regional yang Sempat Bikin Pengguna Panik",
    "Tim Astronomi Observatorium Bosscha Amati Fenomena Gerhana Bulan Sebagian Malam Ini",
    "Awas! Modus Penipuan Pesan Singkat Berkedok Kurir Paket Ini Kembali Marak!",
]

SAMPLE_BODY_TEXT = (
    "Pemerintah bersama Bank Indonesia dan Kementerian Keuangan resmi menyepakati langkah "
    "koordinasi kebijakan fiskal serta moneter guna menjaga stabilitas daya beli masyarakat. "
    "Keputusan tersebut diumumkan setelah rapat terbatas lintas kementerian di Jakarta dengan "
    "mempertimbangkan laju inflasi pangan domestik serta ketahanan cadangan devisa nasional."
)

LOCAL_STUB_HTML = """<!doctype html>
<html lang="id">
  <head>
    <meta charset="utf-8" />
    <meta
      property="og:title"
      content="Pemerintah&amp;nbsp;Tetapkan Skema Baru Subsidi Energi Tepat Sasaran 2027"
    />
    <title>Pemerintah Tetapkan Skema Baru Subsidi Energi Tepat Sasaran 2027 - Portal Berita</title>
  </head>
  <body>
    <header><nav>Menu Utama Redaksi Nasional Ekonomi Teknologi</nav></header>
    <article class="article-content-detail">
      <h1>Pemerintah Tetapkan Skema Baru Subsidi Energi Tepat Sasaran 2027</h1>
      <p>
        Pemerintah resmi menetapkan skema baru penyaluran subsidi energi tepat sasaran mulai
        Januari mendatang bagi rumah tangga berpenghasilan rendah di seluruh provinsi Indonesia.
      </p>
      <p>
        Kebijakan tersebut disusun bersama Kementerian Keuangan serta Kementerian Energi dan Sumber
        Daya Mineral untuk memperkuat akurasi basis data penerima manfaat sekaligus menjaga
        kesinambungan fiskal nasional.
      </p>
      <p>
        Evaluasi berkala akan dilakukan setiap triwulan bekerja sama dengan pemerintah daerah dan
        lembaga pengawas independen agar distribusi energi bersubsidi berjalan transparan.
      </p>
    </article>
  </body>
</html>
""".encode("utf-8")


class _StubHTTPResponse:
    """Respons HTTP in-memory untuk menguji pipeline BeautifulSoup4 tanpa jaringan luar."""

    def __init__(self, body_bytes: bytes) -> None:
        self.status_code = 200
        self._body_bytes = body_bytes
        self.headers = {"Content-Type": "text/html; charset=utf-8"}
        self.encoding = "utf-8"
        self.apparent_encoding = "utf-8"

    def iter_content(self, chunk_size: int = 16384):
        for idx in range(0, len(self._body_bytes), chunk_size):
            yield self._body_bytes[idx : idx + chunk_size]

    def close(self) -> None:
        return None


def load_corpus_100() -> list[str]:
    titles: list[str] = []
    if EXTERNAL_CSV_PATH.is_file():
        with EXTERNAL_CSV_PATH.open("r", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                title = (row.get("title") or "").strip()
                if len(title) >= 3 and title not in titles:
                    titles.append(title)

    for item in CURATED_INDONESIAN_HEADLINES:
        if len(titles) >= 100:
            break
        if item not in titles:
            titles.append(item)

    idx = 0
    base = list(titles)
    while len(titles) < 100:
        titles.append(f"{base[idx % len(base)]} (Arsip Pemantauan {idx + 1})")
        idx += 1

    return titles[:100]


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


def _summarize_timings(samples_ms: list[float]) -> dict[str, Any]:
    ordered = sorted(samples_ms)
    mean_val = statistics.fmean(ordered)
    median_val = statistics.median(ordered)
    p95_val = _percentile(ordered, 95.0)
    stdev_val = statistics.stdev(ordered) if len(ordered) > 1 else 0.0
    return {
        "iterations": len(ordered),
        "mean_ms": round(mean_val, 3),
        "median_ms": round(median_val, 3),
        "p95_ms": round(p95_val, 3),
        "min_ms": round(ordered[0], 3),
        "max_ms": round(ordered[-1], 3),
        "stdev_ms": round(stdev_val, 3),
        "within_500ms_target": bool(p95_val < SLA_TARGET_MS),
    }


def _measure_runs(fn: Callable[[int], None], iterations: int) -> list[float]:
    timings: list[float] = []
    for idx in range(iterations):
        t0 = time.perf_counter()
        fn(idx)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        timings.append(elapsed_ms)
    return timings


def benchmark_vectorized_batch(corpus: list[str]) -> tuple[float, list[dict[str, Any]]]:
    t_warm = time.perf_counter()
    predict_title(corpus[0], SAMPLE_BODY_TEXT)
    cold_start_ms = round((time.perf_counter() - t_warm) * 1000.0, 3)

    # Warm-up korpus penuh agar seluruh ukuran batch N diuji dalam kondisi steady-state setara
    predict_batch(corpus)

    scalability_rows: list[dict[str, Any]] = []
    for n_items in BATCH_SIZES:
        titles_n = corpus[:n_items]

        batch_samples = _measure_runs(
            lambda _i, payload=titles_n: predict_batch(payload),
            BATCH_ITERATIONS,
        )
        seq_samples = _measure_runs(
            lambda _i, payload=titles_n: [predict_title(title) for title in payload],
            SEQUENTIAL_ITERATIONS,
        )

        stats = _summarize_timings(batch_samples)
        seq_mean_ms = statistics.fmean(seq_samples)
        cost_per_title_ms = stats["mean_ms"] / n_items
        throughput = (n_items / stats["mean_ms"]) * 1000.0 if stats["mean_ms"] > 0 else 0.0
        speedup = seq_mean_ms / stats["mean_ms"] if stats["mean_ms"] > 0 else 1.0

        scalability_rows.append(
            {
                "batch_size": n_items,
                **stats,
                "cost_per_title_ms": round(cost_per_title_ms, 4),
                "throughput_titles_per_sec": round(throughput, 2),
                "sequential_mean_ms": round(seq_mean_ms, 3),
                "vectorization_speedup": round(speedup, 2),
            }
        )

    return cold_start_ms, scalability_rows


def benchmark_fastapi_endpoints(corpus: list[str]) -> list[dict[str, Any]]:
    def stub_public_getaddrinfo(_host: str, port: int | None, *_args: Any, **_kwargs: Any):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", port or 443))]

    def stub_requests_get(_url: str, **_kwargs: Any) -> _StubHTTPResponse:
        return _StubHTTPResponse(LOCAL_STUB_HTML)

    previous_db_env = os.environ.get("INDOCLICKBAIT_DB_PATH")
    endpoint_results: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="indoclickbait_bench_") as tmp_dir:
        temp_db_path = Path(tmp_dir) / "benchmark_temp.db"
        os.environ["INDOCLICKBAIT_DB_PATH"] = str(temp_db_path)
        try:
            from backend.main import app

            with (
                patch("socket.getaddrinfo", side_effect=stub_public_getaddrinfo),
                patch("requests.get", side_effect=stub_requests_get),
                TestClient(app) as client,
            ):
                warm_health = client.get("/api/v1/health")
                assert warm_health.status_code == 200
                seed_pred = client.post(
                    "/api/v1/predict",
                    json={"title": corpus[0], "body": SAMPLE_BODY_TEXT},
                )
                assert seed_pred.status_code == 200
                seed_analysis_id = int(seed_pred.json()["id"])

                # 1. GET /api/v1/health
                def call_health(_idx: int) -> None:
                    resp = client.get("/api/v1/health")
                    assert resp.status_code == 200

                endpoint_results.append(
                    {
                        "endpoint": "GET /api/v1/health",
                        "scenario": "Pemeriksaan status layanan, model ML, dan koneksi SQLite",
                        "expected_status": 200,
                        **_summarize_timings(_measure_runs(call_health, ENDPOINT_ITERATIONS)),
                    }
                )

                # 2. POST /api/v1/predict
                def call_predict(idx: int) -> None:
                    resp = client.post(
                        "/api/v1/predict",
                        json={
                            "title": corpus[idx % len(corpus)],
                            "body": SAMPLE_BODY_TEXT,
                        },
                    )
                    assert resp.status_code == 200

                endpoint_results.append(
                    {
                        "endpoint": "POST /api/v1/predict",
                        "scenario": "Prediksi 1 judul + Cosine Similarity isi + simpan SQLite",
                        "expected_status": 200,
                        **_summarize_timings(_measure_runs(call_predict, ENDPOINT_ITERATIONS)),
                    }
                )

                # 3. POST /api/v1/predict-url
                def call_predict_url(idx: int) -> None:
                    resp = client.post(
                        "/api/v1/predict-url",
                        json={
                            "url": f"https://ekonomi.portalberita.co.id/read/2026/12/16/artikel-{idx}"
                        },
                    )
                    assert resp.status_code == 200

                endpoint_results.append(
                    {
                        "endpoint": "POST /api/v1/predict-url",
                        "scenario": "Ekstraksi stub HTML lokal via BeautifulSoup4 + prediksi + SQLite",
                        "expected_status": 200,
                        **_summarize_timings(_measure_runs(call_predict_url, ENDPOINT_ITERATIONS)),
                    }
                )

                # 4. POST /api/v1/predict-batch (N = 10, 50, 100 sesuai SPEC.md)
                for batch_n in (10, 50, 100):
                    batch_titles = corpus[:batch_n]

                    def call_predict_batch(_idx: int, titles: list[str] = batch_titles) -> None:
                        resp = client.post(
                            "/api/v1/predict-batch",
                            json={"titles": titles, "save_history": False},
                        )
                        assert resp.status_code == 200

                    endpoint_results.append(
                        {
                            "endpoint": "POST /api/v1/predict-batch",
                            "scenario": f"Prediksi batch tervektorisasi N={batch_n} judul (save_history=False)",
                            "batch_size": batch_n,
                            "expected_status": 200,
                            **_summarize_timings(
                                _measure_runs(call_predict_batch, ENDPOINT_ITERATIONS)
                            ),
                        }
                    )

                # 5. POST /api/v1/feedback
                def call_feedback(idx: int) -> None:
                    resp = client.post(
                        "/api/v1/feedback",
                        json={
                            "title": corpus[0],
                            "predicted": "non-clickbait",
                            "actual": "non-clickbait",
                            "analysis_id": seed_analysis_id,
                            "notes": "Konfirmasi label pada pengujian benchmark latensi.",
                        },
                        headers={"Idempotency-Key": f"bench-feedback-key-{idx:04d}"},
                    )
                    assert resp.status_code == 201

                endpoint_results.append(
                    {
                        "endpoint": "POST /api/v1/feedback",
                        "scenario": "Simpan umpan balik ber-Idempotency-Key atomik ke SQLite",
                        "expected_status": 201,
                        **_summarize_timings(_measure_runs(call_feedback, ENDPOINT_ITERATIONS)),
                    }
                )

                # 6. GET /api/v1/history
                def call_history(_idx: int) -> None:
                    resp = client.get("/api/v1/history?page=1&page_size=20")
                    assert resp.status_code == 200

                endpoint_results.append(
                    {
                        "endpoint": "GET /api/v1/history",
                        "scenario": "Ambil daftar riwayat analisis terpaginasi (20 entri terbaru)",
                        "expected_status": 200,
                        **_summarize_timings(_measure_runs(call_history, ENDPOINT_ITERATIONS)),
                    }
                )
        finally:
            if previous_db_env is None:
                os.environ.pop("INDOCLICKBAIT_DB_PATH", None)
            else:
                os.environ["INDOCLICKBAIT_DB_PATH"] = previous_db_env

    return endpoint_results


def _print_console_report(
    cold_start_ms: float,
    batch_rows: list[dict[str, Any]],
    endpoint_rows: list[dict[str, Any]],
) -> None:
    print("=" * 94)
    print("BENCHMARK SKALABILITAS & LATENSI — INDOCLICKBAIT GUARD")
    print("=" * 94)
    print(f"Cold-start pemuatan artefak ML : {cold_start_ms:.2f} ms")
    print(f"Target batas atas SLA request  : < {SLA_TARGET_MS:.0f} ms\n")

    print("[1] Skalabilitas Vektorisasi ml.predictor.predict_batch (100 Judul Unik)")
    print("-" * 94)
    print(
        f"{'N':>4} | {'Mean (ms)':>9} | {'Median':>9} | {'P95 (ms)':>9} | "
        f"{'Biaya/Judul':>11} | {'Throughput':>14} | {'Speedup':>8}"
    )
    print("-" * 94)
    for row in batch_rows:
        print(
            f"{row['batch_size']:>4} | "
            f"{row['mean_ms']:>9.3f} | "
            f"{row['median_ms']:>9.3f} | "
            f"{row['p95_ms']:>9.3f} | "
            f"{row['cost_per_title_ms']:>8.4f} ms | "
            f"{row['throughput_titles_per_sec']:>9.2f} j/dt | "
            f"{row['vectorization_speedup']:>7.2f}x"
        )

    print("\n[2] Latensi 6 Endpoint FastAPI (SQLite Sementara + Stub HTML Lokal)")
    print("-" * 94)
    print(
        f"{'Endpoint & Skenario':<48} | {'Mean':>9} | {'Median':>9} | {'P95':>9} | {'SLA':>6}"
    )
    print("-" * 94)
    for row in endpoint_rows:
        label = row["endpoint"]
        if "batch_size" in row:
            label = f"{label} (N={row['batch_size']})"
        sla_text = "LULUS" if row["within_500ms_target"] else "LEWAT"
        print(
            f"{label:<48} | "
            f"{row['mean_ms']:>9.3f} | "
            f"{row['median_ms']:>9.3f} | "
            f"{row['p95_ms']:>9.3f} | "
            f"{sla_text:>6}"
        )
    print("=" * 94)


def main() -> int:
    corpus = load_corpus_100()
    cold_start_ms, batch_rows = benchmark_vectorized_batch(corpus)
    endpoint_rows = benchmark_fastapi_endpoints(corpus)

    all_batch_ok = all(row["within_500ms_target"] for row in batch_rows)
    all_endpoints_ok = all(row["within_500ms_target"] for row in endpoint_rows)

    n1_mean = next(r["mean_ms"] for r in batch_rows if r["batch_size"] == 1)
    n100_row = next(r for r in batch_rows if r["batch_size"] == 100)

    report_payload: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "environment": {
            "python_version": platform.python_version(),
            "platform": platform.platform(),
            "processor": platform.processor(),
        },
        "sla_target_ms": SLA_TARGET_MS,
        "corpus_unique_titles": len(corpus),
        "complexity_reference": {
            "preprocessing": "O(m)",
            "tfidf_transform": "O(m)",
            "linear_classifier_inference": "O(s)",
            "pattern_memory_cosine_similarity": "O(k * s), k = 3313 pola clickbait",
        },
        "cold_start_warmup_ms": cold_start_ms,
        "predict_batch_scalability": batch_rows,
        "fastapi_endpoints": endpoint_rows,
        "summary": {
            "single_item_batch_mean_ms": n1_mean,
            "batch_100_mean_ms": n100_row["mean_ms"],
            "batch_100_cost_per_title_ms": n100_row["cost_per_title_ms"],
            "batch_100_throughput_titles_per_sec": n100_row["throughput_titles_per_sec"],
            "batch_100_vectorization_speedup": n100_row["vectorization_speedup"],
            "batch_100_vs_single_time_ratio": round(n100_row["mean_ms"] / n1_mean, 2)
            if n1_mean > 0
            else None,
            "distinct_fastapi_endpoints_tested": 6,
            "all_batch_sizes_under_500ms": all_batch_ok,
            "all_endpoints_under_500ms": all_endpoints_ok,
        },
    }

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        json.dumps(report_payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    _print_console_report(cold_start_ms, batch_rows, endpoint_rows)
    print(f"Laporan JSON tersimpan di: {REPORT_PATH}")
    return 0 if (all_batch_ok and all_endpoints_ok) else 1


if __name__ == "__main__":
    raise SystemExit(main())
