# Napkin — Catatan Pembelajaran & Larangan Proyek

## Aturan Kurasi
- Baca di awal setiap sesi; simpan maksimal 10 poin per kategori.
- Format: `[YYYY-MM-DD] Masalah -> Lakukan sebaliknya: ...`

## Data & ML
- [2026-12-07] Menebak nama file/kolom CSV CLICK-ID -> Lakukan sebaliknya: inspeksi langsung isi folder `data/raw/` dan `df.columns` dulu sebelum menulis kode.
- [2026-12-07] Melakukan case folding/hapus tanda baca sebelum ekstraksi fitur leksikal -> Lakukan sebaliknya: selalu ekstrak tanda baca (`!`, `?`) dan rasio ALL CAPS dari teks mentah terlebih dahulu.
- [2026-12-07] Mengasumsikan pola nama `annotated_<source>.csv` atau adanya file CSV gabungan di `raw/combined/` -> Lakukan sebaliknya: baca dari `annotated/combined/csv/main.csv` atau gunakan `glob("*.csv")` di `raw/csv/` karena ada typo bawaan `annoated_pos_metro.csv` dan `raw/combined/` hanya berisi arsip `.zip`.
- [2026-12-07] Mengasumsikan kolom `category` di `raw/csv/` sudah terstandar -> Lakukan sebaliknya: normalisasi huruf kecil & spasi serta manfaatkan `sub-category`/`source` saat memetakan 111 variasi kategori mentah ke 5 kategori target di `SPEC.md`.
- [2026-12-07] Menganggap seluruh baris CSV CLICK-ID bersih dari baris rusak -> Lakukan sebaliknya: selalu buang baris `title` bernilai `NaN` (ada di `annotated_sindonews.csv`) dan baris duplikat header `title == "title"` (ada di `raw/csv/detikNews.csv`).
- [2026-12-07] Memfilter ulang hasil stemming terhadap stopword bawaan Sastrawi menghapus kata dasar bermakna (mis. `"penjelasan"` -> `"jelas"`, `"kejadian"` -> `"jadi"`) -> Lakukan sebaliknya: jalankan `CUSTOM_STOPWORDS` hanya sebelum stemming PySastrawi dan pertahankan kata penunjuk/partikel clickbait di `RETAINED_WORDS`.
- [2026-12-07] Melatih ulang `TfidfVectorizer` pada setiap request kemiripan teks -> Lakukan sebaliknya: gunakan langsung komponen `word_tfidf` yang sudah terlatih di dalam `best_clickbait_pipeline.joblib` untuk `body_similarity` maupun `pattern_similarity`, serta jalankan `predict_batch` secara vektorisasi.
- [2026-12-07] Beberapa RSS/HTML portal Indonesia (mis. Okezone) mengandung entitas ganda atau rusak seperti `amp;nbsp;` -> Lakukan sebaliknya: gunakan double `html.unescape()` dan bersihkan pola `(?:&?amp;)?nbsp;` saat mengekstrak judul dari RSS maupun URL scraping.

## Backend, Frontend & Integrasi
- [2026-12-07] Memvalidasi URL hanya di awal request membuka celah SSRF lewat HTTP redirect atau IPv4-mapped IPv6 -> Lakukan sebaliknya: matikan auto-redirect dan validasi ulang setiap hop `Location` beserta resolusi IP publik (tolak loopback, link-local, dan IP privat termasuk `::ffff:127.0.0.1`).
- [2026-12-07] Mengklaim `Idempotency-Key` dengan `SELECT` lalu `INSERT` memicu race condition TOCTOU dan mengunci key saat request gagal validasi (mis. `404` pada `analysis_id`) -> Lakukan sebaliknya: klaim key secara atomik lewat constraint `UNIQUE` di SQLite dan lepaskan key bila validasi bisnis gagal sebelum respons sukses disimpan.
- [2026-12-07] Menjalankan backend FastAPI lokal menghasilkan file runtime SQLite (`data/*.db`, `*.db-journal`, `*.db-wal`) yang rawan ikut ter-commit -> Lakukan sebaliknya: daftarkan `data/*.db*` di `.gitignore` dan arahkan `INDOCLICKBAIT_DB_PATH` ke `tmp_path` selama pengujian `pytest`.
- [2026-12-07] Mengembangkan `backend/` dan `frontend/` secara paralel tanpa kontrak terkunci berisiko menimbulkan drift field JSON atau perubahan tak sengaja di `ml/` -> Lakukan sebaliknya: kunci skema di `API_CONTRACT.md`, jaga `ml/` tetap read-only (`git diff ml/` kosong), dan pisahkan commit atomik per wilayah kerja.
- [2026-12-16] Mendaftarkan middleware HTTP `X-API-Key` setelah `CORSMiddleware` membuat error `401/403/429` kehilangan header CORS dan menyembunyikan sisa kuota dari frontend -> Lakukan sebaliknya: daftarkan middleware auth sebelum `app.add_middleware(CORSMiddleware, ...)` (urutan LIFO Starlette) dan daftarkan `X-RateLimit-*` serta `Retry-After` pada `expose_headers`.
- [2026-12-16] Memanggil `hmac.compare_digest(str, str)` langsung pada header mentah gagal saat menerima karakter non-ASCII dan state rate limiter in-memory dapat bocor antar-tes -> Lakukan sebaliknya: encode string ke UTF-8 `bytes` sebelum `hmac.compare_digest` dan bersihkan bucket rate limiter pada `lifespan` aplikasi.
- [2026-12-16] `git add`/`git commit` di sandbox gagal `Unable to create .git/index.lock: Permission denied` -> Lakukan sebaliknya: jalankan hanya langkah `git add` dan `git commit` dengan izin di luar sandbox, sisanya (pytest, build, skrip) tetap di sandbox.
- [2026-12-16] Skrip pelatihan memakai `matplotlib` padahal tidak ada di `requirements.txt` -> Lakukan sebaliknya: impor `matplotlib` secara opsional (`try/except ImportError`) dan tetap simpan JSON & CSV; jangan menambah dependensi tanpa izin.
- [2026-12-17] `StreamingResponse` Starlette tidak segera memanggil `.close()` pada generator sinkron ketika klien SSE memutus koneksi di tengah aliran sehingga `threading.Lock` di `finally` tertahan -> Lakukan sebaliknya: tutup generator secara eksplisit via `anyio.to_thread.run_sync` di dalam `finally` ber-`CancelScope(shield=True)` pada subclass `StreamingResponse`.
- [2026-12-18] Menyiarkan `event: start` pada SSE runner subproses sebelum `subprocess.Popen` dibuat membuat pembatalan koneksi awal melewatkan terminasi proses anak -> Lakukan sebaliknya: buat dan daftarkan objek `Popen` terlebih dahulu sebelum `yield` `event: start`, serta jalankan pytest anak dengan `PYTHONUNBUFFERED=1`, `REQUIRE_API_KEY=false`, `-o console_output_style=classic`, dan `INDOCLICKBAIT_DB_PATH` sementara.

## Kode & Git
- [2026-12-07] Commit tanpa verifikasi -> Lakukan sebaliknya: jalankan tes atau skrip pengecekan dulu sebelum commit, dan jangan commit `data/raw/` atau `venv/`.
- [2026-12-07] Ukuran `data/processed/clickid_ready.csv` mencapai ~29 MB karena menyertakan teks artikel penuh (`content`) -> Lakukan sebaliknya: pastikan `data/processed/*.csv` masuk `.gitignore` sebelum melakukan `git commit`.
- [2026-12-29] Notebook Colab mengandalkan `ml/artifacts/*.joblib` padahal `*.joblib` di-`.gitignore` sehingga `git clone` di Colab tidak memuatnya (22 tes gagal tanpa model) -> Lakukan sebaliknya: sediakan berkas `.joblib` lewat Google Drive/`files.upload()` (sel Bab 1.2), dan verifikasi kesiapan dengan `git archive HEAD` (bukan hanya direktori kerja lokal).
- [2026-12-29] Klaim "111 kategori / 12 portal" tidak cocok dengan `clickid_ready.csv` lokal (103 nilai kategori, 19 nilai sumber) -> Lakukan sebaliknya: hitung dari data bila tersedia dan jangan menuliskan angka kategori yang tidak terverifikasi.
- [2026-12-29] `git clone` lokal gagal di sandbox (`sh.exe NtCreateDirectoryObject`) -> Lakukan sebaliknya: pakai `git archive -o x.zip HEAD` untuk mensimulasikan clone bersih.
