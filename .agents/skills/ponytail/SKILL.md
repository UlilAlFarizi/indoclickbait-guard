---
name: ponytail
description: Mencegah kode bertele-tele dan over-engineering. Gunakan selalu sebelum menulis atau mengubah kode.
---

# Ponytail — Prinsip Kode Ringkas & Bersih

1. Tulis solusi paling sederhana yang memenuhi kebutuhan di `SPEC.md`.
2. Gunakan fitur standar bawaan (Python, Scikit-learn Pipeline, FastAPI, HTML/Tailwind) sebelum membuat abstraksi atau wrapper sendiri.
3. Jangan membuat file, kelas, atau fungsi pembantu tambahan jika logikanya cukup ditulis bersih dalam beberapa baris.
4. Dilarang meninggalkan kode mati, komentar placeholder (`# TODO`, `pass`), atau dependensi yang tidak dipakai.
