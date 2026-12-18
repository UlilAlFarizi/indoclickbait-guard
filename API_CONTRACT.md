# API_CONTRACT.md — Kontrak Antarmuka REST API IndoClickbait Guard (v1)

Dokumen ini merupakan **acuan tunggal (*Single Source of Truth*)** yang mengunci kontrak komunikasi antara `backend/` (FastAPI + SQLite + BeautifulSoup4) dan `frontend/` (React + Vite + Tailwind CSS), serta cara `backend/` mengonsumsi modul inferensi `ml/` (**READ-ONLY**).

---

## 1. Konvensi Umum & Aturan Stabilitas

- **Base Path**: `/api/v1`
- **Alamat Pengembangan Lokal**:
  - Backend FastAPI: `http://127.0.0.1:8000` (Swagger UI: `/docs`, OpenAPI Schema: `/openapi.json`)
  - Origin Frontend (CORS diizinkan bawaan): `http://localhost:5173`, `http://127.0.0.1:5173`
- **Deployment Lokal Single-Origin (Cloudflare Tunnel)**:
  - Apabila hasil build `frontend/dist/index.html` tersedia, FastAPI otomatis menyajikan aset statis dan SPA fallback pada origin yang sama (port `8000`), dengan pengecualian tegas untuk prefix `/api`, `/docs`, `/redoc`, dan `/openapi.json`.
  - Variabel environment opsional backend:
    - `CORS_ALLOW_ORIGINS`: daftar origin tambahan dipisahkan koma (digabung dengan origin pengembangan bawaan).
    - `ALLOW_LIVE_TESTING_STREAM`: sakelar eksekusi `GET /api/v1/testing/stream` (default `"true"`; setel `"false"` saat UAT publik untuk menolak pemicuan subproses `pytest` dengan `403 FEATURE_DISABLED`).
- **Format Pertukaran Data**: `application/json; charset=utf-8`
- **Konvensi Penamaan**: `snake_case` konsisten di seluruh body JSON dan query parameter agar selaras langsung dengan output `ml.predictor` yang terkunci *read-only*, model Pydantic, serta skema SQLite.
- **Format Waktu**: String ISO-8601 UTC (`YYYY-MM-DDTHH:MM:SSZ`).
- **Aturan Perubahan Kontrak (*Hyrum's Law & Addition Over Modification*)**:
  - Dilarang mengubah nama field, mengubah tipe nilai, atau menghapus field yang sudah didefinisikan pada versi `v1`.
  - Perluasan fitur hanya boleh menambahkan field opsional (*backward-compatible*).
  - Validasi input wajib dilakukan di batas route (*system boundary*), bukan tersebar di fungsi internal.

### Ringkasan Endpoint

| Metode | Path | Tujuan | Kode Sukses |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/health` | Pemeriksaan status layanan, kesiapan model ML, dan koneksi SQLite | `200 OK` |
| `POST` | `/api/v1/predict` | Prediksi clickbait 1 judul berita (+ teks isi opsional) & simpan riwayat | `200 OK` |
| `POST` | `/api/v1/predict-url` | Scraping artikel URL portal berita via BeautifulSoup4 + prediksi & simpan riwayat | `200 OK` |
| `POST` | `/api/v1/predict-batch` | Prediksi tervektorisasi banyak judul sekaligus (1–100 judul) | `200 OK` |
| `POST` | `/api/v1/feedback` | Simpan umpan balik / koreksi label pengguna ke SQLite (mendukung `Idempotency-Key`) | `201 Created` |
| `GET` | `/api/v1/history` | Ambil daftar riwayat analisis dari SQLite dengan paginasi & filter | `200 OK` |
| `GET` | `/api/v1/training-epochs` | *(Tambahan backward-compatible)* Baca riwayat pelatihan & pengujian per Epoch dari `reports/epoch_training_history.json` | `200 OK` |
| `GET` | `/api/v1/training-epochs/stream` | *(Tambahan)* Simulasi pelatihan per Epoch real time via SSE (`text/event-stream`), hanya di memori | `200 OK` |
| `POST` | `/api/v1/inspect-preprocessing` | *(Tambahan)* Tahapan preprocessing nyata untuk satu judul | `200 OK` |
| `GET` | `/api/v1/evaluation-summary` | *(Tambahan)* Ringkasan artefak evaluasi pemodelan (baca-saja) | `200 OK` |
| `GET` | `/api/v1/evaluation-confusion-matrix` | *(Tambahan)* Gambar Confusion Matrix `image/svg+xml` | `200 OK` |
| `GET` | `/api/v1/benchmark/stream` | *(Tambahan)* Benchmark live kompleksitas Big-O & vektorisasi `predict_batch` vs sekuensial via SSE (`text/event-stream`), hanya di memori | `200 OK` |
| `GET` | `/api/v1/testing/stream` | *(Tambahan)* Eksekusi suite `pytest` live terisolasi via SSE (`text/event-stream`) dengan SQLite sementara | `200 OK` |

---

## 2. Standar Respons Error Seragam

Seluruh respons non-`2xx` (termasuk override atas `HTTPException` dan `RequestValidationError` bawaan FastAPI) **wajib** mengembalikan struktur JSON tunggal berikut:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Judul berita wajib diisi minimal 3 karakter.",
    "details": [
      {
        "field": "title",
        "issue": "Panjang teks setelah dipangkas spasi kurang dari 3 karakter."
      }
    ]
  }
}
```

- `error.code` (`string`): Kode terstruktur untuk penanganan terprogram di frontend.
- `error.message` (`string`): Pesan ringkas dalam Bahasa Indonesia natural yang aman ditampilkan langsung ke pengguna.
- `error.details` (`array | object | null`): Konteks tambahan validasi per field (atau `null` bila tidak ada rincian tambahan; dilarang membocorkan *stack trace* atau path internal server).

### Pemetaan Kode Error & Status HTTP

| HTTP Status | `error.code` | Kondisi Pemicu |
| :--- | :--- | :--- |
| `400 Bad Request` | `BAD_REQUEST` | Payload JSON rusak atau header wajib tidak dapat diparse |
| `401 Unauthorized` | `UNAUTHORIZED_API_KEY` | Header `X-API-Key` kosong, tidak dikenali, atau tidak aktif saat autentikasi paket diaktifkan |
| `403 Forbidden` | `TIER_UPGRADE_REQUIRED` | Kunci paket `free` mengakses endpoint khusus paket `pro` (`/api/v1/predict-batch`) |
| `403 Forbidden` | `FEATURE_DISABLED` | Eksekusi `GET /api/v1/testing/stream` dinonaktifkan melalui `ALLOW_LIVE_TESTING_STREAM=false` |
| `404 Not Found` | `NOT_FOUND` | Endpoint atau `analysis_id` yang dirujuk pada `/feedback` tidak ditemukan |
| `409 Conflict` | `IDEMPOTENCY_CONFLICT` | Request dengan `Idempotency-Key` yang sama masih berstatus *in-flight* |
| `409 Conflict` | `TRAINING_ALREADY_RUNNING` | Simulasi pelatihan `/training-epochs/stream` lain masih berjalan |
| `409 Conflict` | `BENCHMARK_ALREADY_RUNNING` | Simulasi benchmark `/benchmark/stream` lain masih berjalan |
| `409 Conflict` | `TEST_RUN_ALREADY_RUNNING` | Eksekusi pengujian `/testing/stream` lain masih berjalan |
| `422 Unprocessable Entity` | `VALIDATION_ERROR` | Field tidak lolos validasi skema/batas panjang/rentang nilai |
| `422 Unprocessable Entity` | `UNSUPPORTED_URL` | Skema URL bukan `http`/`https` atau mengarah ke host lokal/IP privat (proteksi SSRF) |
| `422 Unprocessable Entity` | `EXTRACTION_FAILED` | Halaman web berhasil diunduh tetapi judul berita yang valid gagal diekstrak |
| `422 Unprocessable Entity` | `IDEMPOTENCY_KEY_REUSED` | `Idempotency-Key` yang sama dikirim ulang dengan isi payload berbeda |
| `429 Too Many Requests` | `RATE_LIMIT_EXCEEDED` | Kuota permintaan per menit paket `X-API-Key` telah melampaui batas *sliding window* |
| `502 Bad Gateway` | `UPSTREAM_FETCH_ERROR` | Portal berita target menolak koneksi atau mengembalikan status HTTP gagal |
| `503 Service Unavailable` | `SERVICE_UNAVAILABLE` | Artefak model ML gagal dimuat atau koneksi database SQLite terputus |
| `504 Gateway Timeout` | `UPSTREAM_TIMEOUT` | Pengambilan halaman URL melampaui batas waktu (timeout 8 detik) |
| `500 Internal Server Error` | `INTERNAL_ERROR` | Kesalahan tak terduga di sisi server |

---

## 3. Spesifikasi Detail 6 Endpoint

### 3.1 `GET /api/v1/health`

Memeriksa kesiapan layanan API, pemuatan pipeline produksi `best_clickbait_pipeline.joblib` beserta bank pola `clickbait_patterns.joblib`, dan konektivitas SQLite.

- **Request**: Tanpa query parameter dan tanpa body.
- **Response `200 OK`**:

```json
{
  "status": "ok",
  "version": "1.0.0",
  "model_loaded": true,
  "model_name": "Logistic Regression (all_agree)",
  "pattern_memory_count": 3313,
  "database_status": "connected",
  "timestamp": "2026-12-07T14:30:00Z"
}
```

- **Kondisi Gagal**: Jika artefak ML tidak ditemukan atau SQLite gagal diakses, kembalikan `503 Service Unavailable` menggunakan format error standar dengan `error.code = "SERVICE_UNAVAILABLE"`.

---

### 3.2 `POST /api/v1/predict`

Menganalisis satu judul berita secara langsung melalui `ml.predictor.predict_title(title, body)` dan mencatat hasilnya ke tabel riwayat SQLite dengan `source_type = "direct"`.

- **Aturan Validasi Input**:
  - `title` (`string`, wajib): dipangkas spasi di awal/akhir (`strip()`), panjang `3..500` karakter.
  - `body` (`string | null`, opsional, default `null`): dipangkas spasi; string kosong `""` dinormalisasi menjadi `null`, panjang maksimal `50000` karakter.
- **Request Body**:

```json
{
  "title": "Ternyata Ini Rahasia Timnas Indonesia Menang Telak, Nomor 3 Bikin Kaget!",
  "body": "Timnas Indonesia meraih kemenangan tiga gol tanpa balas berkat strategi pressing tinggi dan kedisiplinan lini pertahanan sejak babak pertama."
}
```

- **Response `200 OK`**:

```json
{
  "id": 101,
  "source_type": "direct",
  "title": "Ternyata Ini Rahasia Timnas Indonesia Menang Telak, Nomor 3 Bikin Kaget!",
  "label": "clickbait",
  "clickbait_score": 94.62,
  "risk_category": "Clickbait Tinggi",
  "trigger_words": [
    "ternyata",
    "rahasia",
    "nomor 3",
    "bikin kaget"
  ],
  "body_similarity": 0.1842,
  "pattern_similarity": 0.6731,
  "inference_time_ms": 4.15,
  "created_at": "2026-12-07T14:31:10Z"
}
```

- **Kamus Nilai Prediksi**:
  - `label`: `"clickbait"` (probabilitas >= 0.50) atau `"non-clickbait"` (probabilitas < 0.50).
  - `clickbait_score`: angka `0.0` s.d. `100.0` (persentase Clickbait Meter, dibulatkan 2 desimal).
  - `risk_category`:
    - `"Informatif"` jika `clickbait_score < 50.0`
    - `"Clickbait Ringan"` jika `50.0 <= clickbait_score < 75.0`
    - `"Clickbait Tinggi"` jika `clickbait_score >= 75.0`
  - `trigger_words`: array string huruf kecil berisi kata/frasa pemicu rasa penasaran untuk *Explainable Highlight* (`[]` bila tidak ditemukan).
  - `body_similarity`: angka `0.0` s.d. `1.0` (4 desimal) bila `body` disertakan, atau `null` bila `body` bernilai `null`.
  - `pattern_similarity`: angka `0.0` s.d. `1.0` (4 desimal), kemiripan kosinus maksimum judul terhadap bank pola clickbait.
  - `inference_time_ms`: durasi eksekusi model ML dalam milidetik (2 desimal).

---

### 3.3 `POST /api/v1/predict-url`

Mengunduh halaman berita dari URL publik menggunakan `requests` + `BeautifulSoup4`, mengekstrak judul dan isi artikel (termasuk sanitasi double `html.unescape()` serta pembersihan entitas `nbsp` rusak), menjalankan `ml.predictor.predict_title(title, body)`, dan menyimpan riwayat ke SQLite dengan `source_type = "url"`.

- **Aturan Validasi & Keamanan Input**:
  - `url` (`string`, wajib, panjang maks `2048` karakter): wajib berskema `http://` atau `https://` dengan domain publik valid.
  - Tolak alamat lokal/privat (`localhost`, `127.0.0.0/8`, `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `169.254.0.0/16`, `::1`) dengan `422 UNSUPPORTED_URL`.
  - Batasi timeout unduhan `8` detik (`504 UPSTREAM_TIMEOUT` bila lewat, mengikuti `DEFAULT_TIMEOUT_SECONDS = 8.0` di `backend/scraper.py`) dan ukuran pembacaan respons maksimal `2 MB`.
  - Apabila halaman tidak memiliki judul berita valid (< 3 karakter setelah dibersihkan), kembalikan `422 EXTRACTION_FAILED`.
- **Request Body**:

```json
{
  "url": "https://nasional.kompas.com/read/2026/12/07/14000011/pemerintah-tetapkan-aturan-baru-subsidi-energi-2027"
}
```

- **Response `200 OK`**:

```json
{
  "id": 102,
  "source_type": "url",
  "source_url": "https://nasional.kompas.com/read/2026/12/07/14000011/pemerintah-tetapkan-aturan-baru-subsidi-energi-2027",
  "source_domain": "nasional.kompas.com",
  "title": "Pemerintah Tetapkan Aturan Baru Subsidi Energi 2027",
  "body_excerpt": "Pemerintah resmi menetapkan skema baru penyaluran subsidi energi tepat sasaran mulai Januari 2027 mendatang...",
  "label": "non-clickbait",
  "clickbait_score": 8.34,
  "risk_category": "Informatif",
  "trigger_words": [],
  "body_similarity": 0.5418,
  "pattern_similarity": 0.2194,
  "inference_time_ms": 4.02,
  "scrape_time_ms": 312.45,
  "created_at": "2026-12-07T14:32:05Z"
}
```

- **Catatan Field Tambahan URL**:
  - `source_url` (`string`): URL final yang dianalisis.
  - `source_domain` (`string`): hostname portal berita dalam huruf kecil (tanpa port).
  - `body_excerpt` (`string | null`): ringkasan teks bersih hingga 280 karakter pertama artikel (`null` bila paragraf isi gagal ditemukan, yang otomatis membuat `body_similarity` bernilai `null`).
  - `scrape_time_ms` (`number`): waktu pengunduhan dan parsing HTML dalam milidetik (terpisah dari `inference_time_ms`).

---

### 3.4 `POST /api/v1/predict-batch`

Menganalisis sekumpulan judul berita sekaligus secara tervektorisasi melalui `ml.predictor.predict_batch(titles)` untuk kebutuhan pemeriksaan redaksi massal maupun benchmark latensi (10, 50, dan 100 judul).

- **Aturan Validasi Input**:
  - `titles` (`string[]`, wajib): berisi `1..100` judul; setiap elemen dipangkas spasi dan wajib memiliki panjang `3..500` karakter.
  - `save_history` (`boolean`, opsional, default `false`): jika `true`, seluruh item ikut dicatat ke tabel riwayat SQLite dengan `source_type = "batch"`.
- **Request Body**:

```json
{
  "titles": [
    "Bank Indonesia Pertahankan Suku Bunga Acuan di Level 5,75 Persen",
    "Waduh! Begini Potret Terbaru Rumah Mewah Artis Ini yang Bikin Melongo!"
  ],
  "save_history": false
}
```

- **Response `200 OK`**:

```json
{
  "items": [
    {
      "index": 0,
      "title": "Bank Indonesia Pertahankan Suku Bunga Acuan di Level 5,75 Persen",
      "label": "non-clickbait",
      "clickbait_score": 6.12,
      "risk_category": "Informatif",
      "trigger_words": [],
      "body_similarity": null,
      "pattern_similarity": 0.1985,
      "inference_time_ms": 1.84
    },
    {
      "index": 1,
      "title": "Waduh! Begini Potret Terbaru Rumah Mewah Artis Ini yang Bikin Melongo!",
      "label": "clickbait",
      "clickbait_score": 97.45,
      "risk_category": "Clickbait Tinggi",
      "trigger_words": [
        "waduh",
        "begini",
        "potret",
        "bikin melongo"
      ],
      "body_similarity": null,
      "pattern_similarity": 0.7812,
      "inference_time_ms": 1.84
    }
  ],
  "summary": {
    "total_items": 2,
    "clickbait_count": 1,
    "non_clickbait_count": 1,
    "clickbait_ratio": 0.5,
    "average_clickbait_score": 51.79,
    "total_inference_time_ms": 3.68
  }
}
```

---

### 3.5 `POST /api/v1/feedback`

Mencatat koreksi atau konfirmasi label dari pengguna terhadap suatu judul berita ke tabel `feedback` di SQLite.

- **Aturan Validasi Input**:
  - `title` (`string`, wajib): dipangkas spasi, panjang `3..500` karakter.
  - `predicted` (`"clickbait" | "non-clickbait"`, wajib): label hasil prediksi sistem.
  - `actual` (`"clickbait" | "non-clickbait"`, wajib): label seharusnya menurut penilaian pengguna.
  - `analysis_id` (`integer | null`, opsional, default `null`): rujukan ke `id` pada tabel riwayat analisis; apabila diisi namun ID tidak ditemukan di database, kembalikan `404 NOT_FOUND`.
  - `notes` (`string | null`, opsional, default `null`): catatan alasan pengguna, dipangkas spasi, maksimal `500` karakter.
- **Kontrak Idempotensi**:
  - Mendukung header opsional `Idempotency-Key` (`string`, `1..128` karakter).
  - Bila header dikirim, backend wajib mengklaim key secara atomik dengan constraint `UNIQUE` beserta hash payload:
    - Key sama & payload identik yang telah selesai -> kembalikan `201 Created` berisi respons tersimpan dengan header `Idempotent-Replayed: true`.
    - Key sama & payload berbeda -> tolak dengan `422 IDEMPOTENCY_KEY_REUSED`.
    - Key sama sedang diproses bersamaan -> tolak dengan `409 IDEMPOTENCY_CONFLICT`.
- **Request Body**:

```json
{
  "title": "Begini Penjelasan BMKG soal Cuaca Panas di Jawa Timur Pekan Ini",
  "predicted": "clickbait",
  "actual": "non-clickbait",
  "analysis_id": 101,
  "notes": "Kata 'begini' dipakai pada konteks penjelasan resmi BMKG yang informatif."
}
```

- **Response `201 Created`**:

```json
{
  "id": 15,
  "analysis_id": 101,
  "title": "Begini Penjelasan BMKG soal Cuaca Panas di Jawa Timur Pekan Ini",
  "predicted": "clickbait",
  "actual": "non-clickbait",
  "is_correction": true,
  "notes": "Kata 'begini' dipakai pada konteks penjelasan resmi BMKG yang informatif.",
  "created_at": "2026-12-07T14:35:22Z"
}
```

---

### 3.6 `GET /api/v1/history`

Mengambil daftar riwayat analisis yang tersimpan di SQLite secara terpaginasi, diurutkan dari entri terbaru (`created_at DESC, id DESC`).

- **Query Parameters**:
  - `page` (`integer`, opsional, default `1`, minimal `1`).
  - `page_size` (`integer`, opsional, default `20`, rentang `1..100`).
  - `label` (`"clickbait" | "non-clickbait"`, opsional): filter berdasarkan label prediksi.
  - `risk_category` (`"Informatif" | "Clickbait Ringan" | "Clickbait Tinggi"`, opsional): filter kategori risiko.
  - `source_type` (`"direct" | "url" | "batch"`, opsional): filter berdasarkan kanal input.
  - `q` (`string`, opsional, maks `200` karakter): pencarian teks (*case-insensitive*) pada `title` atau `source_domain`.
- **Contoh Request**:
  `GET /api/v1/history?page=1&page_size=20&label=clickbait`
- **Response `200 OK`**:

```json
{
  "data": [
    {
      "id": 101,
      "source_type": "direct",
      "source_url": null,
      "source_domain": null,
      "title": "Ternyata Ini Rahasia Timnas Indonesia Menang Telak, Nomor 3 Bikin Kaget!",
      "label": "clickbait",
      "clickbait_score": 94.62,
      "risk_category": "Clickbait Tinggi",
      "trigger_words": [
        "ternyata",
        "rahasia",
        "nomor 3",
        "bikin kaget"
      ],
      "body_similarity": 0.1842,
      "pattern_similarity": 0.6731,
      "inference_time_ms": 4.15,
      "created_at": "2026-12-07T14:31:10Z"
    }
  ],
  "pagination": {
    "page": 1,
    "page_size": 20,
    "total_items": 1,
    "total_pages": 1,
    "has_next": false,
    "has_prev": false
  }
}
```

- **Perilaku Kosong**: Apabila belum ada riwayat yang cocok dengan filter, kembalikan `200 OK` dengan `"data": []`, `"total_items": 0`, `"total_pages": 0`, `"has_next": false`, dan `"has_prev": false`.

---

### 3.7 `GET /api/v1/training-epochs` (Tambahan Backward-Compatible)

Endpoint baca-saja untuk pemantauan proses pelatihan per Epoch (masukan dosen). Membaca berkas `reports/epoch_training_history.json` hasil `python scripts/train_epoch_monitor.py` tanpa menjalankan pelatihan ulang.

- **Request**: Tanpa query parameter dan tanpa body.
- **Response `200 OK`**: `generated_at` (ISO-8601 UTC), `config` (objek konfigurasi pelatihan), `best_epoch` (Epoch dengan `val_f1` tertinggi), `best_epoch_metric` (`"val_f1"`), dan `history` (array 25 objek berisi `epoch`, `train_loss`, `val_loss`, `train_accuracy`, `val_accuracy`, `val_precision`, `val_recall`, `val_f1` berskala `0.0`–`1.0`, serta `epoch_time_ms`).
- **Kondisi Gagal**: `404 NOT_FOUND` bila skrip belum pernah dijalankan; `503 SERVICE_UNAVAILABLE` bila berkas rusak atau formatnya tidak valid.

---

### 3.8 `GET /api/v1/training-epochs/stream` (Tambahan Backward-Compatible)

Simulasi pelatihan `SGDClassifier(loss="log_loss")` (`partial_fit`) pada `data/processed/clickid_ready.csv`, disiarkan sebagai Server-Sent Events. Seluruh proses berjalan **di memori**: tidak menulis `*.joblib` maupun `reports/epoch_training_history.json`.

- **Query**: `epochs` (`integer`, default `25`, rentang `5..50`) dan `batch_size` (`integer`, default `128`, rentang `16..1024`).
- **Header respons**: `Content-Type: text/event-stream`, `Cache-Control: no-cache, no-transform`, `X-Accel-Buffering: no`.
- **Urutan event**: `event: start` (`total_epochs`, `batch_size`, `train_rows`, `val_rows`, `num_features`), lalu satu `data: {...}` per Epoch selesai (field `EpochMetrics`), ditutup `event: done` (`total_epochs`, `best_epoch`, `best_epoch_metric`, `total_time_ms`). Kegagalan di tengah aliran dikirim sebagai `event: error` (`code`, `message`).
- **Kunci**: hanya satu simulasi pada satu waktu. Simulasi kedua ditolak `409 TRAINING_ALREADY_RUNNING`; kunci dilepas saat selesai maupun saat klien memutus koneksi. Dataset belum ada -> `503 SERVICE_UNAVAILABLE`. Klien wajib memakai `fetch` + `ReadableStream` agar `X-API-Key` dapat dikirim.

---

### 3.9 `POST /api/v1/inspect-preprocessing` (Tambahan Backward-Compatible)

- **Request**: `{ "title": "..." }` (`3..500` karakter setelah `strip()`).
- **Response `200 OK`**: `raw_title`; `lexical_features` (objek 7 fitur dari teks mentah: `jumlah_seru`, `jumlah_tanya`, `rasio_all_caps`, `panjang_karakter`, `jumlah_kata`, `diawali_angka`, `skor_kata_pemicu`); `cleaned_stemmed_text` (kata penunjuk dipertahankan, stem PySastrawi); `trigger_words`; `hybrid_summary` (`lexical_dim`, `token_count`, `word_ngram_total`, `word_ngram_unique`, `char_ngram_total`, `char_ngram_unique`, `estimated_nonzero_features` = batas atas sebelum penyaringan `min_df`).

---

### 3.10 `GET /api/v1/evaluation-summary` (Tambahan Backward-Compatible)

Membaca artefak yang sudah ada tanpa menulis apa pun. Berkas belum ada/rusak **tidak** menyebabkan 500: nilainya `null` dan alasannya dicatat di `unavailable`.

- **Response `200 OK`**: `metrics_summary`, `evaluation_report`, `temporal_2026` (objek JSON apa adanya atau `null`); `misclassified_samples` (maks. 5 *False Positive* + 5 *False Negative*, field `error_type`, `rank`, `fold`, `title`, `actual_label`, `predicted_label`, `clickbait_score_pct`, `trigger_words[]`, atau `null`); `confusion_matrix_url` (`"/api/v1/evaluation-confusion-matrix"` atau `null`); `benchmark_latency` (tanpa blok `environment`, atau `null`); `unavailable` (peta kunci -> pesan Bahasa Indonesia).

### 3.11 `GET /api/v1/evaluation-confusion-matrix` (Tambahan Backward-Compatible)

Mengembalikan `ml/artifacts/bab4_confusion_matrix.svg` sebagai `image/svg+xml` dengan `Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'` dan `X-Content-Type-Options: nosniff`. `404 NOT_FOUND` bila berkas belum ada. Frontend wajib menampilkannya lewat tag `<img>` (blob URL), bukan injeksi HTML.

---

### 3.12 `GET /api/v1/benchmark/stream` (Tambahan Backward-Compatible)

Menjalankan benchmark skalabilitas algoritma secara *real-time* di memori: membandingkan eksekusi tervektorisasi `ml.predictor.predict_batch` terhadap pemanggilan sekuensial `ml.predictor.predict_title` pada ukuran batch `N = [1, 5, 10, 25, 50, 100]` (mengambil sampel judul dari `data/processed/clickid_ready.csv`, dengan fallback otomatis ke korpus judul bawaan bila berkas belum tersedia). Tidak menimpa `reports/benchmark_latency.json` maupun `*.joblib`.

- **Query**: `iterations` (`integer`, opsional, default `5`, rentang `3..20`).
- **Header respons**: `Content-Type: text/event-stream`, `Cache-Control: no-cache, no-transform`, `X-Accel-Buffering: no`.
- **Urutan event SSE**:
  - `event: start` -> `{ "batch_sizes": [1, 5, 10, 25, 50, 100], "iterations": iterations, "sla_target_ms": 500.0, "complexity": { "preprocessing": "O(m)", "tfidf_transform": "O(m)", "linear_classifier": "O(s)", "pattern_memory_cosine": "O(k * s), k = 3313" } }`
  - `data: {...}` per ukuran `N` selesai -> `{ "batch_size": N, "batch_mean_ms", "batch_p95_ms", "sequential_mean_ms", "cost_per_title_ms", "throughput_titles_per_sec", "vectorization_speedup", "within_sla" }`
  - `event: done` -> `{ "max_speedup", "batch_100_mean_ms", "all_within_sla", "total_time_ms" }`
  - `event: error` (bila terjadi kegagalan internal di tengah aliran) -> `{ "code": "INTERNAL_ERROR", "message": "..." }`
- **Kunci**: hanya satu benchmark aktif pada satu waktu (`409 BENCHMARK_ALREADY_RUNNING` bila sedang berjalan); kunci otomatis dilepas saat selesai maupun saat klien memutus koneksi.

---

### 3.13 `GET /api/v1/testing/stream` (Tambahan Backward-Compatible)

Menjalankan suite pengujian `pytest -v --tb=short -o console_output_style=classic -k "not test_testing_stream_live"` di dalam subproses terisolasi (`PYTHONUNBUFFERED=1`, `REQUIRE_API_KEY=false`, dan `INDOCLICKBAIT_DB_PATH` diarahkan ke file SQLite sementara di dalam `tempfile.TemporaryDirectory()` agar `data/indoclickbait.db` tidak pernah tersentuh), lalu menyiarkan hasil tiap test case baris demi baris melalui Server-Sent Events.

- **Request**: Tanpa query parameter dan tanpa body.
- **Header respons**: `Content-Type: text/event-stream`, `Cache-Control: no-cache, no-transform`, `X-Accel-Buffering: no`.
- **Urutan event SSE**:
  - `event: start` -> `{ "suite_files": ["tests/test_preprocessing.py", "tests/test_predictor.py", "tests/test_api.py"], "isolated_db": true }`
  - `data: {...}` tiap 1 test case selesai -> `{ "index", "nodeid", "file", "category", "test_name", "status" ("PASSED" | "FAILED" | "SKIPPED"), "progress_pct" }` dengan pengelompokan `category`: `NLP Preprocessing`, `ML Predictor`, `REST API Contract`, `Anti-SSRF Security`, `Idempotency`, `Commercial Auth & Rate Limiter`, dan `SSE Streaming`.
  - `event: done` -> `{ "total", "passed", "failed", "skipped", "pass_rate_pct", "duration_sec", "exit_code" }`
  - `event: error` (bila subproses gagal dijalankan) -> `{ "code": "INTERNAL_ERROR", "message": "..." }`
- **Kunci & Pembersihan**: bila `ALLOW_LIVE_TESTING_STREAM=false`, permintaan langsung ditolak dengan `403 FEATURE_DISABLED` sebelum membuat subproses atau mengunci runner. Saat aktif (default `"true"`), hanya satu eksekusi test aktif pada satu waktu (`409 TEST_RUN_ALREADY_RUNNING` bila sedang berjalan). Apabila klien memutus koneksi di tengah eksekusi, subproses anak dihentikan (`terminate()`/`kill()`), direktori sementara dibersihkan, dan kunci dilepas di blok `finally`.

---

## 4. Kontrak Tipe TypeScript (Acuan Frontend)

Frontend `frontend/src/` wajib menyelaraskan definisi tipe klien HTTP dengan kontrak berikut tanpa mengubah nama properti:

```typescript
export type PredictionLabel = 'clickbait' | 'non-clickbait';
export type RiskCategory = 'Informatif' | 'Clickbait Ringan' | 'Clickbait Tinggi';
export type SourceType = 'direct' | 'url' | 'batch';

export type ErrorCode =
  | 'BAD_REQUEST'
  | 'UNAUTHORIZED_API_KEY'
  | 'TIER_UPGRADE_REQUIRED'
  | 'FEATURE_DISABLED'
  | 'RATE_LIMIT_EXCEEDED'
  | 'TRAINING_ALREADY_RUNNING'
  | 'BENCHMARK_ALREADY_RUNNING'
  | 'TEST_RUN_ALREADY_RUNNING'
  | 'NOT_FOUND'
  | 'IDEMPOTENCY_CONFLICT'
  | 'VALIDATION_ERROR'
  | 'UNSUPPORTED_URL'
  | 'EXTRACTION_FAILED'
  | 'IDEMPOTENCY_KEY_REUSED'
  | 'UPSTREAM_FETCH_ERROR'
  | 'SERVICE_UNAVAILABLE'
  | 'UPSTREAM_TIMEOUT'
  | 'INTERNAL_ERROR';

export interface APIErrorResponse {
  error: {
    code: ErrorCode;
    message: string;
    details: unknown | null;
  };
}

export interface HealthResponse {
  status: 'ok';
  version: string;
  model_loaded: boolean;
  model_name: string;
  pattern_memory_count: number;
  database_status: 'connected';
  timestamp: string;
}

export interface BasePredictionResult {
  title: string;
  label: PredictionLabel;
  clickbait_score: number;
  risk_category: RiskCategory;
  trigger_words: string[];
  body_similarity: number | null;
  pattern_similarity: number;
  inference_time_ms: number;
}

export interface PredictRequest {
  title: string;
  body?: string | null;
}

export interface PredictResponse extends BasePredictionResult {
  id: number;
  source_type: 'direct';
  created_at: string;
}

export interface PredictUrlRequest {
  url: string;
}

export interface PredictUrlResponse extends BasePredictionResult {
  id: number;
  source_type: 'url';
  source_url: string;
  source_domain: string;
  body_excerpt: string | null;
  scrape_time_ms: number;
  created_at: string;
}

export interface PredictBatchRequest {
  titles: string[];
  save_history?: boolean;
}

export interface BatchPredictionItem extends BasePredictionResult {
  index: number;
}

export interface PredictBatchResponse {
  items: BatchPredictionItem[];
  summary: {
    total_items: number;
    clickbait_count: number;
    non_clickbait_count: number;
    clickbait_ratio: number;
    average_clickbait_score: number;
    total_inference_time_ms: number;
  };
}

export interface FeedbackRequest {
  title: string;
  predicted: PredictionLabel;
  actual: PredictionLabel;
  analysis_id?: number | null;
  notes?: string | null;
}

export interface FeedbackResponse {
  id: number;
  analysis_id: number | null;
  title: string;
  predicted: PredictionLabel;
  actual: PredictionLabel;
  is_correction: boolean;
  notes: string | null;
  created_at: string;
}

export interface HistoryItem extends BasePredictionResult {
  id: number;
  source_type: SourceType;
  source_url: string | null;
  source_domain: string | null;
  created_at: string;
}

export interface HistoryQueryParams {
  page?: number;
  page_size?: number;
  label?: PredictionLabel;
  risk_category?: RiskCategory;
  source_type?: SourceType;
  q?: string;
}

export interface HistoryResponse {
  data: HistoryItem[];
  pagination: {
    page: number;
    page_size: number;
    total_items: number;
    total_pages: number;
    has_next: boolean;
    has_prev: boolean;
  };
}

export interface EpochMetrics {
  epoch: number;
  train_loss: number;
  val_loss: number;
  train_accuracy: number;
  val_accuracy: number;
  val_precision: number;
  val_recall: number;
  val_f1: number;
  epoch_time_ms: number;
}

export interface TrainingEpochsResponse {
  generated_at: string;
  config: Record<string, unknown>;
  best_epoch: number;
  best_epoch_metric: string;
  history: EpochMetrics[];
}

export interface TrainingStreamStart {
  total_epochs: number;
  batch_size: number;
  train_rows: number;
  val_rows: number;
  num_features: number;
}

export interface TrainingStreamDone {
  total_epochs: number;
  best_epoch: number | null;
  best_epoch_metric: string;
  total_time_ms: number;
}

export interface InspectPreprocessingResponse {
  raw_title: string;
  lexical_features: Record<string, number>;
  cleaned_stemmed_text: string;
  trigger_words: string[];
  hybrid_summary: {
    lexical_dim: number;
    token_count: number;
    word_ngram_total: number;
    word_ngram_unique: number;
    char_ngram_total: number;
    char_ngram_unique: number;
    estimated_nonzero_features: number;
  };
}

export interface MisclassifiedSample {
  error_type: string;
  rank: number;
  fold: number;
  title: string;
  actual_label: string;
  predicted_label: string;
  clickbait_score_pct: number;
  trigger_words: string[];
}

export interface EvaluationSummaryResponse {
  metrics_summary: Record<string, unknown> | null;
  evaluation_report: Record<string, unknown> | null;
  temporal_2026: Record<string, unknown> | null;
  misclassified_samples: MisclassifiedSample[] | null;
  confusion_matrix_url: string | null;
  benchmark_latency: Record<string, unknown> | null;
  unavailable: Record<string, string>;
}

export interface BenchmarkComplexity {
  preprocessing: string;
  tfidf_transform: string;
  linear_classifier: string;
  pattern_memory_cosine: string;
}

export interface BenchmarkStreamStart {
  batch_sizes: number[];
  iterations: number;
  sla_target_ms: number;
  complexity: BenchmarkComplexity;
}

export interface BenchmarkStreamRow {
  batch_size: number;
  batch_mean_ms: number;
  batch_p95_ms: number;
  sequential_mean_ms: number;
  cost_per_title_ms: number;
  throughput_titles_per_sec: number;
  vectorization_speedup: number;
  within_sla: boolean;
}

export interface BenchmarkStreamDone {
  max_speedup: number;
  batch_100_mean_ms: number | null;
  all_within_sla: boolean;
  total_time_ms: number;
}

export type TestCaseStatus = 'PASSED' | 'FAILED' | 'SKIPPED';

export interface TestingStreamStart {
  suite_files: string[];
  isolated_db: boolean;
}

export interface TestingStreamCase {
  index: number;
  nodeid: string;
  file: string;
  category: string;
  test_name: string;
  status: TestCaseStatus;
  progress_pct: number;
}

export interface TestingStreamDone {
  total: number;
  passed: number;
  failed: number;
  skipped: number;
  pass_rate_pct: number;
  duration_sec: number;
  exit_code: number;
}
```
