---
name: fastapi-backend-contract
description: >-
  Panduan implementasi dan verifikasi backend FastAPI, Pydantic, SQLite, dan scraper BeautifulSoup4
  untuk IndoClickbait Guard berdasarkan API_CONTRACT.md. Gunakan selalu saat membangun, mengubah,
  atau menguji endpoint /api/v1/* dan logika database di wilayah kerja backend/.
---

# FastAPI Backend Contract — IndoClickbait Guard

Gunakan skill ini bersama `ponytail`, `api-and-interface-design`, dan `indoclickbait-blueprint` setiap kali mengerjakan tugas di wilayah `backend/`.

## 1. Aturan Isolasi Wilayah `backend/`

- Hanya buat atau ubah file di dalam `backend/` dan pengujian API di `tests/` (mis. `tests/test_api.py`).
- **DILARANG** memodifikasi file apa pun di dalam `ml/` (**READ-ONLY**) atau `frontend/`.
- Panggil inferensi ML semata-mata melalui antarmuka publik:
  ```python
  from ml.predictor import predict_batch, predict_title
  ```
- Jangan membungkus ulang atau mengubah logika skor/kategori risiko yang sudah dikembalikan `predict_title` dan `predict_batch`.

## 2. Kepatuhan Penuh pada `API_CONTRACT.md`

Seluruh route wajib berada di bawah prefix `/api/v1` dan mematuhi skema request, response, nama field `snake_case`, serta kode status HTTP di `API_CONTRACT.md`:

1. `GET /api/v1/health` -> `200 OK` (atau `503 SERVICE_UNAVAILABLE` bila artefak ML / SQLite gagal diakses).
2. `POST /api/v1/predict` -> `200 OK`, validasi `title` (`3..500` karakter setelah `strip()`), `body` opsional (`<= 50000` karakter), simpan ke SQLite (`source_type = "direct"`).
3. `POST /api/v1/predict-url` -> `200 OK`, scraping URL berita publik, jalankan `predict_title(title, body)`, simpan ke SQLite (`source_type = "url"`), sertakan `source_url`, `source_domain`, `body_excerpt`, dan `scrape_time_ms`.
4. `POST /api/v1/predict-batch` -> `200 OK`, validasi `titles` (`1..100` item, masing-masing `3..500` karakter), panggil `predict_batch(titles)` secara tervektorisasi (bukan loop `predict_title`), kembalikan `{ items, summary }`.
5. `POST /api/v1/feedback` -> `201 Created`, simpan koreksi pengguna ke tabel `feedback`, validasi keberadaan `analysis_id` (`404 NOT_FOUND` bila ID rujukan tidak ada), dan patuhi header opsional `Idempotency-Key`.
6. `GET /api/v1/history` -> `200 OK`, daftar riwayat terurut `created_at DESC, id DESC` dengan paginasi `{ data, pagination }` dan filter `page`, `page_size`, `label`, `risk_category`, `source_type`, `q`.

### Penanganan Error & CORS
- Daftarkan *exception handler* khusus untuk `RequestValidationError`, `HTTPException`, dan `Exception` tak terduga agar **setiap** respons gagal memakai pembungkus `{ "error": { "code", "message", "details" } }` berbahasa Indonesia tanpa membocorkan stack trace.
- Konfigurasikan `CORSMiddleware` untuk mengizinkan origin pengembangan frontend (`http://localhost:5173` dan `http://127.0.0.1:5173`).

## 3. Standar Scraping URL (`BeautifulSoup4`) & Keamanan Boundary

Perlakukan setiap input URL dan HTML portal berita eksternal sebagai *untrusted data*:
1. **Proteksi SSRF**: Hanya terima skema `http` dan `https`. Tolak hostname `localhost` serta resolusi IP loopback, link-local, multicast, atau jaringan privat (`127.0.0.0/8`, `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `169.254.0.0/16`, `::1`) dengan `422 UNSUPPORTED_URL`.
2. **Batas Jaringan**: Gunakan `timeout=10` detik (`504 UPSTREAM_TIMEOUT`), tangkap kegagalan koneksi/status upstream sebagai `502 UPSTREAM_FETCH_ERROR`, dan batasi ukuran pembacaan body HTML maksimal `2 MB`.
3. **Sanitasi Entitas HTML Portal Indonesia (Aturan `napkin.md`)**:
   - Beberapa portal Indonesia meninggalkan entitas ganda atau rusak seperti `amp;nbsp;`.
   - Selalu jalankan `html.unescape(html.unescape(raw_text))`, hapus pola `r"(?:&?amp;)?nbsp;"`, dan rapikan whitespace berlebih pada judul maupun paragraf isi.
4. **Urutan Ekstraksi**:
   - Judul: prioritaskan `meta[property="og:title"]` / `<h1>` utama artikel / `<title>` (bersihkan embel-embel nama portal bila perlu). Jika hasil akhir `< 3` karakter, kembalikan `422 EXTRACTION_FAILED`.
   - Isi berita: gabungkan paragraf `<p>` bermakna di dalam `<article>` atau kontainer utama berita; potong `body_excerpt` hingga 280 karakter bersih untuk respons API.

## 4. Standar SQLite & Idempotensi Atomik

- Gunakan modul standar `sqlite3` (tanpa ORM berat sesuai prinsip `ponytail`) dengan query berparameter `?` dan `trigger_words` disimpan dalam format JSON (`json.dumps` / `json.loads`).
- Sediakan konfigurasi path SQLite melalui environment variable (mis. `INDOCLICKBAIT_DB_PATH`, default `data/indoclickbait.db`) agar pengujian `pytest` dapat menyuntikkan database sementara (`tmp_path`) tanpa mengotori data lokal.
- Untuk `Idempotency-Key` pada `POST /api/v1/feedback`:
  - Klaim key dalam **satu operasi atomik** menggunakan kolom ber-constraint `UNIQUE` bersama hash SHA-256 payload (jangan melakukan `SELECT` diikuti `INSERT`).
  - Jika key sudah ada dengan hash berbeda -> kembalikan `422 IDEMPOTENCY_KEY_REUSED`.
  - Jika key sudah selesai dengan hash sama -> kembalikan respons tersimpan (`201 Created` + header `Idempotent-Replayed: true`).

## 5. Verifikasi Wajib Sesi Backend

1. Jalankan suite pengujian menggunakan `TestClient` / `httpx`:
   `.\venv\Scripts\python.exe -m pytest`
2. Pastikan seluruh contoh respons cocok dengan skema di `API_CONTRACT.md` (termasuk format error `422`, `404`, dan `409`).
3. Pastikan `git status --short ml/ frontend/` kosong sebelum melakukan commit.
