# AGENTS.md — IndoClickbait Guard

## Ritual Wajib Awal Sesi
1. Baca `PROGRESS.md` untuk mengetahui status pekerjaan terakhir.
2. Baca `napkin.md` agar tidak mengulangi kesalahan sebelumnya.
3. Baca `SPEC.md` sebagai acuan tunggal fitur dan tech stack, serta `API_CONTRACT.md` untuk seluruh tugas API/UI.
4. Ajukan rencana singkat (daftar file & langkah) dan tunggu persetujuan saya sebelum mengedit kode.

## Batas Wilayah Kerja & Kontrak Antarmuka
- **`ml/` TERKUNCI READ-ONLY**: Dilarang mengedit, memformat ulang, menambah, atau menghapus file apa pun di dalam `ml/` tanpa izin eksplisit pengguna. Konsumsi inferensi dari luar `ml/` hanya boleh mengimpor `predict_title` dan `predict_batch` dari `ml.predictor`.
- **Pemisahan `backend/` dan `frontend/`**: Satu sesi hanya boleh mengubah satu wilayah kerja target:
  - Tugas `backend/` wajib menggunakan skill `indoclickbait-blueprint` dan `fastapi-backend-contract`, hanya menyentuh `backend/` (serta `tests/` untuk pengujian API), dan dilarang mengubah `frontend/` maupun `ml/`.
  - Tugas `frontend/` wajib menggunakan skill `indoclickbait-blueprint` dan `editorial-ui-design`, hanya menyentuh `frontend/`, dan dilarang mengubah `backend/` maupun `ml/`.
- **Kontrak Terkunci**: Seluruh komunikasi antara `backend/` dan `frontend/` wajib mematuhi skema JSON 6 endpoint (`/api/v1/health`, `/api/v1/predict`, `/api/v1/predict-url`, `/api/v1/predict-batch`, `/api/v1/feedback`, `/api/v1/history`) di `API_CONTRACT.md`.

## Aturan Kode (Ponytail + Anti-AI Slop)
- Gunakan skill `ponytail` dan `git-workflow-and-versioning` di `.agents/skills/`.
- Kerjakan 1 tugas kecil per sesi (vertical slice), jangan membuat semua modul sekaligus.
- Dilarang mengganti tech stack di `SPEC.md` tanpa izin.
- Dilarang meninggalkan kode terpotong, `TODO`, atau dummy data berbahasa Inggris.
- Wajib jalankan verifikasi nyata (`pytest`, skrip evaluasi, atau build) dan tampilkan output terminalnya.

## Ritual Wajib Akhir Sesi
1. Perbarui `PROGRESS.md` (apa yang selesai & langkah selanjutnya).
2. Jika ada error atau koreksi penting, catat ke `napkin.md`.
3. Tampilkan ringkasan: CHANGES MADE, THINGS I DIDN'T TOUCH, dan POTENTIAL CONCERNS.
