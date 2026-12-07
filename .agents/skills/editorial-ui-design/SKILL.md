---
name: editorial-ui-design
description: >-
  Panduan desain visual dan rekayasa frontend React + Vite + Tailwind CSS bergaya editorial
  ruang redaksi Indonesia untuk IndoClickbait Guard. Gunakan selalu saat merancang halaman,
  komponen UI, visualisasi Clickbait Meter, atau integrasi klien API di wilayah kerja frontend/.
---

# Editorial UI Design — IndoClickbait Guard

Gunakan skill ini bersama `ponytail`, `frontend-ui-engineering`, dan `indoclickbait-blueprint` setiap kali membangun atau memodifikasi antarmuka di wilayah `frontend/`.

## 1. Aturan Isolasi Wilayah `frontend/`

- Hanya buat atau ubah file di dalam folder `frontend/`.
- **DILARANG** memodifikasi file apa pun di dalam `ml/` (**READ-ONLY**) maupun `backend/`.
- Gunakan definisi tipe TypeScript dan struktur endpoint persis seperti yang dikunci di Bagian 3 & 4 `API_CONTRACT.md` (konfigurasikan base URL melalui `import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000"`).

## 2. Arah Visual: Meja Redaksi & Jurnalisme Data Indonesia

Antarmuka harus terasa seperti perkakas ruang redaksi (*newsroom verification desk*) yang tenang, tajam, dan kredibel — bukan halaman *landing page* AI generik.

### Larangan Keras (*Anti-AI Slop*)
- **Dilarang** menggunakan tema warna ungu/indigo (`indigo-*`, `purple-*`, `violet-*`), gradien mencolok, *glow* neon, *glassmorphism* berlebihan, atau kartu serba `rounded-3xl` dengan bayangan tebal.
- **Dilarang** meninggalkan teks antarmuka, placeholder, pesan kosong, pesan galat, atau data contoh berbahasa Inggris maupun *Lorem Ipsum*. Seluruh salinan (*microcopy*) wajib menggunakan Bahasa Indonesia jurnalistik yang ringkas dan natural.

### Tipografi, Warna Dasar, & Tata Letak
- **Palet Kertas & Tinta**:
  - Latar halaman: kertas hangat terang (`bg-stone-50` / `#FAF9F6`), permukaan kartu putih bersih (`bg-white`), garis pemisah struktural tegas (`border-stone-200` / `border-stone-300`).
  - Teks utama: tinta arang kontras tinggi (`text-stone-900`), teks sekunder (`text-stone-600`).
  - Aksen primer aksi redaksional: biru dongker tinta atau arang tegas (`bg-stone-900` atau `bg-slate-900` dengan hover terukur).
- **Hirarki Tipografi**:
  - Judul halaman & pratinjau judul berita yang dianalisis: font **Serif Editorial** (mis. *Newsreader* atau *Source Serif 4* dengan fallback `Georgia, serif`).
  - Kontrol navigasi, label form, dan penjelasan: **Sans-Serif** bersih (mis. *Plus Jakarta Sans* atau sistem UI).
  - Angka skor Clickbait Meter, skor Cosine Similarity, dan latensi `ms`: **Monospace** atau `tabular-nums` agar sejajar saat dibandingkan.

### Semantik Kategori Risiko (Wajib Warna + Ikon + Teks, Kontras WCAG AA >= 4.5:1)
Jangan pernah mengandalkan warna semata untuk menyampaikan status prediksi:
- **`"Informatif"`** (`clickbait_score < 50`): Lencana hijau zamrud tua (`bg-emerald-50 text-emerald-900 border-emerald-300`), batang meter `bg-emerald-700`, disertai ikon centang/verifikasi dan teks `"Informatif"`.
- **`"Clickbait Ringan"`** (`50 <= clickbait_score < 75`): Lencana ambar tua (`bg-amber-50 text-amber-900 border-amber-300`), batang meter `bg-amber-600`, disertai ikon peringatan dan teks `"Clickbait Ringan"`.
- **`"Clickbait Tinggi"`** (`clickbait_score >= 75`): Lencana merah karmisin redaksional (`bg-red-50 text-red-900 border-red-300`), batang meter `bg-red-700`, disertai ikon tanda seru/bahaya dan teks `"Clickbait Tinggi"`.

## 3. Komponen Fungsional Wajib

1. **Meja Pemeriksaan Tiga Mode**:
   - Tab aksesibel (`role="tablist"`) untuk berpindah mulus antara:
     - **Judul & Teks** (`POST /api/v1/predict` dengan input `title` wajib dan `body` opsional),
     - **Tautan Berita (URL)** (`POST /api/v1/predict-url`),
     - **Pemeriksaan Massal** (`POST /api/v1/predict-batch`, 1–100 judul dipisahkan per baris, menampilkan kartu ringkasan `summary` dan tabel `items`).
2. **Kartu Hasil & Explainable Highlight**:
   - Menampilkan **Clickbait Meter (0–100%)** lengkap dengan atribut aksesibilitas (`role="meter"`, `aria-valuemin={0}`, `aria-valuemax={100}`, `aria-valuenow`).
   - Menyorot langsung setiap kemunculan `trigger_words` di dalam teks judul berita dengan penanda editorial tipis (`bg-amber-100/80 border-b-2 border-amber-500 px-1 font-medium`) serta menampilkan daftar tag kata pemicu.
   - Menampilkan metrik **Kemiripan Judul–Isi (`body_similarity`)** jika tersedia (beserta `body_excerpt` dan `source_domain` pada mode URL) serta **Kemiripan Pola Clickbait (`pattern_similarity`)** dan waktu inferensi (`inference_time_ms`).
3. **Panel Koreksi Pengguna (`POST /api/v1/feedback`)**:
   - Memungkinkan pengguna mengonfirmasi atau mengoreksi hasil prediksi (`actual`: `"clickbait"` atau `"non-clickbait"`, ditambah `notes` opsional) dengan menyertakan `analysis_id` dan header `Idempotency-Key` stabil per aksi pengiriman.
4. **Arsip Riwayat Analisis (`GET /api/v1/history`)**:
   - Menampilkan daftar riwayat terpaginasi (`page`, `page_size`) dengan kontrol filter `label`, `risk_category`, `source_type`, dan kotak pencarian `q`.
   - Wajib menangani 4 kondisi tampilan: *skeleton loading* (`aria-busy="true"`), *empty state* informatif, *error state* yang menampilkan `error.message` dari API beserta tombol coba lagi, serta tampilan data normal.

## 4. Standar Kualitas Komponen & Verifikasi

- Jaga ukuran komponen tetap ramping (< 200 baris per file; pecah sub-komponen secara komposisional tanpa *over-engineering*).
- Pastikan seluruh elemen interaktif dapat dioperasikan penuh lewat keyboard (`Tab`, `Enter`, `Space`, panah pada tab) dan responsif dari layar `320px`, `768px`, `1024px`, hingga `1440px`.
- **Verifikasi Wajib**:
  1. Jalankan pemeriksaan tipe dan build produksi di `frontend/` (`npm run build`) hingga sukses tanpa peringatan/error.
  2. Pastikan `git status --short ml/ backend/` kosong sebelum melakukan commit.
