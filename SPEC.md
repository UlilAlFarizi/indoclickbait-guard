# SPEC.md — IndoClickbait Guard

## Ringkasan
Sistem deteksi clickbait dan kemiripan teks pada portal berita online Indonesia berbasis Hybrid ML + RESTful API + Web Dashboard.

## 5 Kategori Berita Target
1. Hiburan & Selebritas
2. Olahraga
3. Politik & Pemerintahan
4. Ekonomi & Bisnis
5. Teknologi & Sains

## Integrasi 5 Mata Kuliah PjBL
1. **Pengenalan Pola (Hybrid Feature Extraction)**:
   - Fitur Leksikal (diekstraksi dari teks MENTAH sebelum case folding): jumlah `!`, jumlah `?`, rasio ALL CAPS, panjang karakter & jumlah kata, angka di awal judul (listicle), skor kata pemicu rasa penasaran ("ternyata", "begini", "bikin kaget", "nomor 3").
   - Fitur TF-IDF: Word N-Gram (1-2) + Character N-Gram (3-5).
   - Digabung via `ColumnTransformer`/`FeatureUnion`, divalidasi `5-Fold Stratified Cross-Validation`.
2. **Pemrosesan Bahasa Alami (NLP)**:
   - Dataset utama: CLICK-ID (~15.000 judul berlabel + artikel raw) di `data/raw/`.
   - Preprocessing: ekstraksi leksikal -> case folding -> cleaning noise -> tokenisasi -> custom stopword (PERTAHANKAN kata penunjuk seperti "ini", "begini", "ternyata") -> stemming PySastrawi.
   - Bandingkan 3 model: Logistic Regression, Linear SVM, Multinomial Naive Bayes. Target Accuracy & F1-Score >= 85%.
   - Cosine Similarity: (a) Headline-to-Body Checker untuk input URL, (b) Pattern Memory terhadap pola clickbait tersimpan.
3. **Analisis Algoritma**:
   - Kompleksitas waktu: preprocessing O(m), TF-IDF inferensi O(m), inferensi model linear O(s), Cosine Similarity O(k * s).
   - Benchmark latency: 1 judul (< 500 ms), URL scraping, serta batch 10, 50, dan 100 judul.
4. **Desain & Penggunaan API (FastAPI + Pydantic + Swagger UI)**:
   - `GET /api/v1/health`
   - `POST /api/v1/predict` -> `{ "title": "...", "body": "..." (opsional) }`
   - `POST /api/v1/predict-url` -> `{ "url": "https://..." }` (scraping via BeautifulSoup4)
   - `POST /api/v1/predict-batch` -> `{ "titles": ["...", "..."] }`
   - `POST /api/v1/feedback` -> `{ "title": "...", "predicted": "...", "actual": "..." }`
   - Output prediksi mencakup: label, probabilitas Clickbait Meter (0-100%), kategori risiko, daftar kata pemicu (Explainable Highlight), dan skor Cosine Similarity.
5. **Pengujian Perangkat Lunak**:
   - Unit Testing (`pytest`), API Testing (Postman/Hoppscotch), Black-Box Web, dan UAT (>= 15 responden, target >= 80%).

## Frontend & Database
- Frontend: React + Vite + Tailwind CSS (gaya editorial bersih, Bahasa Indonesia natural).
- Database: SQLite (pengembangan lokal) / Supabase PostgreSQL untuk riwayat analisis & feedback.
