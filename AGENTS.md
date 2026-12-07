# AGENTS.md — IndoClickbait Guard

## Ritual Wajib Awal Sesi
1. Baca `PROGRESS.md` untuk mengetahui status pekerjaan terakhir.
2. Baca `napkin.md` agar tidak mengulangi kesalahan sebelumnya.
3. Baca `SPEC.md` sebagai acuan tunggal fitur dan tech stack.
4. Ajukan rencana singkat (daftar file & langkah) dan tunggu persetujuan saya sebelum mengedit kode.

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
