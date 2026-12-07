# PROGRESS.md — Status Proyek IndoClickbait Guard

## Status Saat Ini
- Fase: Minggu 4–5 — Kontrak API & Isolasi Wilayah Kerja Terkunci, Siap Implementasi `backend/` dan `frontend/`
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
- Sedang Dikerjakan:
  - Siap memulai irisan vertikal implementasi `backend/` FastAPI berdasarkan `API_CONTRACT.md`
- Langkah Berikutnya:
  1. Buat backend FastAPI (`/api/v1/health`, `/api/v1/predict`, `/api/v1/predict-url` dengan BeautifulSoup4, `/api/v1/predict-batch`, `/api/v1/feedback`, `/api/v1/history`) + SQLite & pengujian endpoint (`pytest` / `httpx`) sesuai `API_CONTRACT.md`
  2. Buat skrip benchmark kompleksitas & latency (1 judul, URL scraping, serta batch 10, 50, dan 100 judul)
  3. Buat Web Dashboard React + Vite + Tailwind CSS di `frontend/` sesuai `API_CONTRACT.md` dan skill `editorial-ui-design`
