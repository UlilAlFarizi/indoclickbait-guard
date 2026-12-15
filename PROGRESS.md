# PROGRESS.md — Status Proyek IndoClickbait Guard

## Status Saat Ini
- Fase: Minggu 6 — Benchmark Skalabilitas & Penyempurnaan UX Editorial Selesai, Siap Black-Box & UAT
- Sudah Selesai:
  - Proposal Final PjBL selesai
  - Struktur folder proyek, `.gitignore`, `requirements.txt`, `SPEC.md`, `AGENTS.md`, `napkin.md`, dan 2 skill lokal terpasang
  - Ekstraksi dataset CLICK-ID ke `data/raw/` dan instalasi environment Python (`venv`)
  - Inspeksi daftar file (57 file) dan kolom hasil ekstrak CLICK-ID di `data/raw/CLICK-ID A Novel Dataset for Indonesian Clickbait Headlines/`
  - Pembuatan dan perapian tipe `ml/prepare_data.py` -> menghasilkan `data/processed/clickid_ready.csv` (14.966 baris bersih dengan mapping `kategori_5`)
  - Pembuatan `ml/preprocessing.py` (7 fitur leksikal teks mentah + custom stopword + PySastrawi ber-cache + TF-IDF Word 1-2 & Char 3-5)
  - Pembaruan `ml/train.py` untuk evaluasi 5-Fold Stratified CV dua skenario (`full_main` & `all_agree`), pelatihan model produksi `Logistic Regression` pada `all_agree` (`Accuracy = 91,73%`, `F1 = 89,02%`), serta ekspor bank pola `ml/artifacts/clickbait_patterns.joblib` (3.313 pola clickbait) dan `ml/artifacts/metrics_summary.json`
  - Pembuatan `ml/predictor.py` (`predict_title` & `predict_batch` tervektorisasi dengan Clickbait Meter, kategori risiko, Explainable Highlight, Headline-to-Body Cosine Similarity, dan Pattern Memory)
  - Verifikasi unit testing `pytest` pada `tests/test_preprocessing.py` dan `tests/test_predictor.py` (`8 passed`)
  - Pembuatan `ml/export_bab4.py` & ekspor artefak evaluasi Bab 4 (5-Fold Out-of-Fold Confusion Matrix `bab4_confusion_matrix.svg`, Top 15 FP/FN `bab4_misclassified_samples.csv`, dan `bab4_evaluation_report.json`)
  - Pembuatan `ml/eval_temporal_2026.py` (`--collect` & `--evaluate`), pelabelan 50 judul berita Desember 2026 di `data/external/uji_berita_2026.csv`, serta ekspor hasil generalisasi temporal ke `ml/artifacts/bab4_temporal_2026_report.json` (`Accuracy = 84,00%`, `Precision = 85,71%`, `F1 = 75,00%`)
  - Pembuatan `API_CONTRACT.md` yang mengunci skema JSON, standar error, dan tipe TypeScript untuk 6 endpoint (`/api/v1/health`, `/api/v1/predict`, `/api/v1/predict-url`, `/api/v1/predict-batch`, `/api/v1/feedback`, `/api/v1/history`)
  - Penambahan skill proyek lokal di `.agents/skills/` (`indoclickbait-blueprint`, `fastapi-backend-contract`, `editorial-ui-design`) beserta penguncian `ml/` sebagai read-only dan pemisahan wilayah kerja `backend/` vs `frontend/` di `AGENTS.md`
  - Implementasi Backend FastAPI di `backend/` (`main.py`, `schemas.py`, `database.py`, `scraper.py`) untuk 6 endpoint `/api/v1/*` sesuai `API_CONTRACT.md`, database SQLite dengan klaim `Idempotency-Key` atomik, scraper `BeautifulSoup4` anti-SSRF (validasi DNS publik per hop redirect & sanitasi entitas HTML rusak), serta 22 pengujian endpoint di `tests/test_api.py` (`pytest`: `30 passed`)
  - Implementasi Frontend Editorial Fact-Checking Desk di `frontend/` (React + TypeScript + Vite + Tailwind CSS) mencakup pemeriksaan Judul & Teks, Tautan URL, Batch CSV/teks hingga 100 judul, Clickbait Meter aksesibel, Explainable Highlight kata pemicu, perbandingan Cosine Similarity, panel feedback ber-idempotensi, serta tabel arsip riwayat terpaginasi (`npm run build` lulus tanpa error)
  - Integrasi sistem akhir: pengecualian file runtime SQLite (`data/*.db`, `data/*.db-journal`, `data/*.db-wal`) di `.gitignore` dan verifikasi keutuhan wilayah `ml/` (`git diff ml/` kosong)
  - Pembuatan & eksekusi skrip benchmark empiris `scripts/benchmark_latency.py` -> `reports/benchmark_latency.json` untuk skalabilitas `predict_batch` pada `N = [1, 5, 10, 25, 50, 100]` (`N=1` mean `3,35 ms` hingga `N=100` mean `19,05 ms`, biaya `0,1905 ms/judul`, speedup `19,41x`) serta ke-6 endpoint FastAPI (seluruh P95 `< 31 ms`, lulus SLA `< 500 ms`)
  - Penyempurnaan UX Editorial Desk di `frontend/` meliputi pembersih otomatis teks promosi *copy-paste* portal berita beserta tombol **Urungkan**, peringatan lembut URL beranda portal di tab **Cek URL**, panel **7 Sinyal Leksikal** berfont `JetBrains Mono`, animasi halus `ClickbaitMeter`, aksen garis atas kategori risiko, dan tombol **Salin Ringkasan** pada `ResultCard.tsx`
  - Implementasi simulasi paket komersial opsional di `backend/auth.py` & `backend/main.py` (`REQUIRE_API_KEY` default `"false"` agar mode akademik tetap terbuka, validasi `X-API-Key` via `hmac.compare_digest`, *sliding-window rate limiter* in-memory untuk paket `free` 10 req/menit + penolakan `/api/v1/predict-batch` `403 TIER_UPGRADE_REQUIRED` dan paket `pro` 120 req/menit, header `Retry-After` & `X-RateLimit-*` terekspos CORS, skema `APIKeyHeader` di `/docs`, serta 4 unit test terisolasi baru di `tests/test_api.py` -> `pytest`: `34 passed`)
  - Integrasi komponen mikro gaya React Bits (`CountUp`, `SpotlightCard`, dan animasi *staggered fade-slide* baris tabel) serta pemilih **Mode Akses API** (`Akademik` / `Free Demo` / `Media Pro`) dengan pemantauan sisa kuota `X-RateLimit-Remaining` di `frontend/` (seluruh 17 komponen modular `<= 200` baris, `npm run build` lulus tanpa error)
- Sedang Dikerjakan:
  - Persiapan pengujian Black-Box Web terintegrasi dan User Acceptance Testing (UAT)
- Langkah Berikutnya:
  1. Jalankan pengujian Black-Box Web terintegrasi (FastAPI + React Editorial UI) dan dokumentasikan skenario uji
  2. Laksanakan User Acceptance Testing (UAT >= 15 responden, target kepuasan >= 80%) dan finalisasi laporan PjBL
