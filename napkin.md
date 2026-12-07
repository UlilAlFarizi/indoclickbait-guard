# Napkin — Catatan Pembelajaran & Larangan Proyek

## Aturan Kurasi
- Baca di awal setiap sesi; simpan maksimal 10 poin per kategori.
- Format: `[YYYY-MM-DD] Masalah -> Lakukan sebaliknya: ...`

## Data & ML
- [2026-12-07] Menebak nama file/kolom CSV CLICK-ID -> Lakukan sebaliknya: inspeksi langsung isi folder `data/raw/` dan `df.columns` dulu sebelum menulis kode.
- [2026-12-07] Melakukan case folding/hapus tanda baca sebelum ekstraksi fitur leksikal -> Lakukan sebaliknya: selalu ekstrak tanda baca (`!`, `?`) dan rasio ALL CAPS dari teks mentah terlebih dahulu.

## Kode & Git
- [2026-12-07] Commit tanpa verifikasi -> Lakukan sebaliknya: jalankan tes atau skrip pengecekan dulu sebelum commit, dan jangan commit `data/raw/` atau `venv/`.
