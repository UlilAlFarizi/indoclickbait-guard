# PROGRESS.md — Status Proyek IndoClickbait Guard

## Status Saat Ini
- Fase: Minggu 3–4 — Pipeline Hybrid ML & Evaluasi Model
- Sudah Selesai:
  - Proposal Final PjBL selesai
  - Struktur folder proyek, `.gitignore`, `requirements.txt`, `SPEC.md`, `AGENTS.md`, `napkin.md`, dan 2 skill lokal terpasang
  - Ekstraksi dataset CLICK-ID ke `data/raw/` dan instalasi environment Python (`venv`)
  - Inspeksi daftar file (57 file) dan kolom hasil ekstrak CLICK-ID di `data/raw/CLICK-ID A Novel Dataset for Indonesian Clickbait Headlines/`
  - Pembuatan dan verifikasi `ml/prepare_data.py` -> menghasilkan `data/processed/clickid_ready.csv` (14.966 baris bersih dengan mapping `kategori_5`, termasuk `lifestyle` & `beauty` ke `Hiburan & Selebritas`)
  - Pembuatan `ml/preprocessing.py` (7 fitur leksikal teks mentah + custom stopword + PySastrawi ber-cache + TF-IDF Word 1-2 & Char 3-5) beserta unit test `tests/test_preprocessing.py` (`4 passed`)
  - Pembuatan `ml/train.py` & evaluasi 5-Fold Stratified CV 3 model -> artefak terbaik (`Logistic Regression`) tersimpan di `ml/artifacts/best_clickbait_pipeline.joblib` dan `ml/artifacts/metrics_summary.json`
- Sedang Dikerjakan:
  - Evaluasi hasil baseline `main` vs konsensus `all_agree` dan persiapan modul Cosine Similarity & API
- Langkah Berikutnya:
  1. Buat modul Cosine Similarity (`Headline-to-Body Checker` & `Pattern Memory` pola clickbait) beserta skrip benchmark latency (1, 10, 50, 100 judul)
  2. Buat backend FastAPI (`/api/v1/health`, `/predict`, `/predict-url`, `/predict-batch`, `/feedback`) + penyimpanan SQLite & unit test API
  3. Buat Web Dashboard React + Vite + Tailwind CSS
