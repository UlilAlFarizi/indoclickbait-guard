# PROGRESS.md — Status Proyek IndoClickbait Guard

## Status Saat Ini
- Fase: Minggu 3 — Persiapan Awal & Setup Environment
- Sudah Selesai:
  - Proposal Final PjBL selesai
  - Struktur folder proyek, `.gitignore`, `requirements.txt`, `SPEC.md`, `AGENTS.md`, `napkin.md`, dan 2 skill lokal terpasang
- Sedang Dikerjakan:
  - Ekstraksi dataset CLICK-ID ke `data/raw/` dan instalasi environment Python
- Langkah Berikutnya:
  1. Inspeksi nama file dan kolom hasil ekstrak CLICK-ID di `data/raw/`
  2. Buat `ml/prepare_data.py` untuk gabung `annotated` + `raw` dan mapping ke 5 kategori
  3. Buat `ml/preprocessing.py` dan `ml/train.py` (Hybrid Features + 3 model + 5-Fold CV)
