# PROGRESS.md — Status Proyek IndoClickbait Guard

## Status Saat Ini
- Fase: Minggu 3 — Persiapan Awal & Pipeline Data
- Sudah Selesai:
  - Proposal Final PjBL selesai
  - Struktur folder proyek, `.gitignore`, `requirements.txt`, `SPEC.md`, `AGENTS.md`, `napkin.md`, dan 2 skill lokal terpasang
  - Ekstraksi dataset CLICK-ID ke `data/raw/` dan instalasi environment Python (`venv`)
  - Inspeksi daftar file (57 file) dan kolom hasil ekstrak CLICK-ID di `data/raw/CLICK-ID A Novel Dataset for Indonesian Clickbait Headlines/`
  - Pembuatan dan verifikasi `ml/prepare_data.py` -> menghasilkan `data/processed/clickid_ready.csv` (14.966 baris bersih dengan mapping `kategori_5`)
- Sedang Dikerjakan:
  - Persiapan pembuatan `ml/preprocessing.py` dan `ml/train.py`
- Langkah Berikutnya:
  1. Buat `ml/preprocessing.py` (ekstraksi fitur leksikal dari teks mentah + custom stopword + stemming PySastrawi) beserta unit test `pytest`
  2. Buat `ml/train.py` (Hybrid Features TF-IDF Word/Char + Leksikal, perbandingan Logistic Regression, Linear SVM, Multinomial NB dengan 5-Fold Stratified CV)
