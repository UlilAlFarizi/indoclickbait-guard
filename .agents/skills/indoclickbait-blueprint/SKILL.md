---
name: indoclickbait-blueprint
description: >-
  Peta arsitektur, aturan isolasi wilayah kerja (ml/ read-only, pemisahan backend/ dan frontend/),
  serta rujukan kontrak utama proyek IndoClickbait Guard. Gunakan saat memulai sesi kerja baru,
  merencanakan vertical slice, atau memverifikasi batas antar-modul agar tidak terjadi perubahan lintas wilayah.
---

# IndoClickbait Guard — Blueprint Arsitektur & Isolasi Wilayah Kerja

Skill ini menjaga konsistensi arsitektur antara modul Machine Learning (`ml/`), layanan REST API (`backend/`), dan antarmuka web (`frontend/`) pada proyek **IndoClickbait Guard**.

## 1. Dokumen Acuan Tunggal (*Single Source of Truth*)

Sebelum menulis rencana atau kode di wilayah mana pun, selalu rujuk dokumen berikut di root repositori:
1. `SPEC.md` — Lingkup fitur PjBL 5 mata kuliah, 5 kategori berita target, dan tech stack yang dikunci.
2. `API_CONTRACT.md` — Kontrak skema JSON 6 endpoint `/api/v1/*`, format error tunggal, aturan idempotensi, dan tipe TypeScript.
3. `PROGRESS.md` & `napkin.md` — Status irisan pekerjaan terakhir dan daftar jebakan teknis yang dilarang diulangi.

## 2. Peta & Batas Wilayah Kerja (*Workspace Boundaries*)

Proyek dibagi menjadi tiga wilayah dengan aturan akses ketat. **Satu sesi pengerjaan hanya boleh memodifikasi satu wilayah target** (backend saja atau frontend saja):

```text
d:\indoclickbait-guard\
├── API_CONTRACT.md          # Kontrak JSON & tipe antarmuka backend <-> frontend
├── SPEC.md                  # Spesifikasi fitur & tech stack
├── ml/                      # [READ-ONLY] Pipeline ML, artefak model, & laporan Bab 4
│   ├── predictor.py         # Satu-satunya entrypoint publik ML untuk backend
│   ├── preprocessing.py     # Ekstraksi leksikal, custom stopword, PySastrawi, TF-IDF
│   └── artifacts/           # best_clickbait_pipeline.joblib & clickbait_patterns.joblib
├── backend/                 # [WILAYAH BACKEND] FastAPI + Pydantic + SQLite + BeautifulSoup4
└── frontend/                # [WILAYAH FRONTEND] React + Vite + Tailwind CSS (gaya editorial)
```

### A. Wilayah `ml/` — TERKUNCI READ-ONLY
- **Status**: Selesai & tervalidasi (`Logistic Regression` skenario `all_agree`, `Accuracy = 91,73%`, `F1 = 89,02%`, 3.313 pola di `clickbait_patterns.joblib`, evaluasi Bab 4 & uji generalisasi temporal Desember 2026 selesai).
- **Larangan Mutlak**:
  - **DILARANG** mengedit, memformat ulang, menambah, memindahkan, atau menghapus file apa pun di dalam `ml/` tanpa instruksi eksplisit dari pengguna untuk membuka kunci `ml/`.
  - **DILARANG** melatih ulang `TfidfVectorizer` atau mengakses objek internal privat (`_pipeline`, `_word_tfidf`, `_pattern_matrix`) dari luar `ml/`.
- **Kontrak Konsumsi dari `backend/`**:
  - Gunakan hanya dua fungsi publik di `ml/predictor.py`:
    - `predict_title(title: str, body: str | None = None) -> dict`
    - `predict_batch(titles: list[str]) -> list[dict]`

### B. Wilayah `backend/` — Layanan API & Persistensi
- **Tanggung Jawab**: Menyediakan ke-6 endpoint `/api/v1/*`, validasi boundary Pydantic, scraping artikel berita dengan `BeautifulSoup4`, penyimpanan SQLite (`history` & `feedback`), serta pengujian endpoint.
- **Batas Isolasi**:
  - Hanya boleh menulis/mengubah kode di `backend/` serta pengujian API terkait di `tests/` (mis. `tests/test_api*.py`).
  - **DILARANG** menyentuh file di dalam `ml/` maupun `frontend/`.
  - Wajib mengaktifkan skill `fastapi-backend-contract`.

### C. Wilayah `frontend/` — Web Dashboard Editorial
- **Tanggung Jawab**: Menyajikan antarmuka analisis judul, URL, pemeriksaan massal (*batch*), Clickbait Meter, *Explainable Highlight* kata pemicu, koreksi umpan balik, dan riwayat analisis.
- **Batas Isolasi**:
  - Hanya boleh menulis/mengubah kode di dalam `frontend/`.
  - **DILARANG** menyentuh file di dalam `ml/` maupun `backend/`, serta dilarang mengakses database SQLite secara langsung (wajib melalui HTTP REST sesuai `API_CONTRACT.md`).
  - Wajib mengaktifkan skill `editorial-ui-design`.

## 3. Prosedur Verifikasi Isolasi Sebelum Commit

Jalankan pemeriksaan berikut sebelum setiap `git commit`:
1. Pastikan `ml/` sama sekali tidak berubah:
   `git status --short ml/` dan `git diff HEAD -- ml/` harus **kosong**.
2. Pastikan tidak ada kebocoran lintas wilayah:
   - Pada tugas backend: `git status --short frontend/` harus **kosong**.
   - Pada tugas frontend: `git status --short backend/` harus **kosong**.
3. Pastikan seluruh tes regresi tetap hijau (`.\venv\Scripts\python.exe -m pytest`).
