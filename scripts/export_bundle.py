"""Ekspor paket berbagi offline IndoClickbait Guard ke dist_share/.

Pemakaian (dari root proyek):
    python scripts/export_bundle.py [--skip-data]
"""

import argparse
import hashlib
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "dist_share"
ZIP_PATH = OUT_DIR / "indoclickbait-guard-share.zip"
SHA_PATH = OUT_DIR / "indoclickbait-guard-share.sha256"
PARENT = "indoclickbait-guard"

INCLUDE_DIRS = ["backend", "frontend", "ml", "scripts", "tests", "reports", "data/external"]
DATA_DIRS = ["data/processed"]
INCLUDE_FILES = [
    "pyproject.toml", "requirements.txt", "requirements-lock.txt",
    ".env.example", "API_CONTRACT.md", "SPEC.md",
]

SKIP_DIR_NAMES = {"venv", ".venv", "node_modules", ".git", "__pycache__", ".pytest_cache", "dist_share"}
SKIP_DIR_PATHS = {"frontend/dist"}
SKIP_SUFFIXES = (".pyc", ".db", ".db-journal", ".db-wal")
SKIP_FILE_NAMES = {".env", ".env.local"}

# Folder yang di-ignore Git: yang ikut masuk dan yang dilewati.
IGNORED_INCLUDED = ["ml/artifacts", "data/processed"]
IGNORED_SKIPPED = ["venv", "frontend/node_modules", "frontend/dist", "data/raw", ".pytest_cache"]

README_SHARE = """# IndoClickbait Guard — Panduan Instalasi Paket Berbagi

Paket ini berisi kode sumber, model terlatih (`ml/artifacts/*.joblib`), laporan, dan data olahan.
Tidak ada `venv/`, `node_modules/`, maupun database; semuanya dibuat ulang di komputer Anda.

## Prasyarat
- Python 3.14.0 (versi yang dipakai saat paket dibuat; 3.12 ke atas seharusnya cukup,
  tetapi `requirements-lock.txt` dikunci untuk 3.14.0)
- Node.js 20 LTS atau lebih baru beserta npm

## 1. Backend (FastAPI)
Jalankan di folder `indoclickbait-guard/`.

Windows (PowerShell):
```
python -m venv venv
venv\\Scripts\\activate
pip install -r requirements-lock.txt
uvicorn backend.main:app --port 8000
```

Linux / macOS:
```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements-lock.txt
uvicorn backend.main:app --port 8000
```

Dokumentasi Swagger tersedia di http://127.0.0.1:8000/docs

## 2. Frontend (React + Vite)
Buka terminal kedua:
```
cd frontend
npm install
npm run dev
```
Buka http://localhost:5173 di peramban.

## 3. Pengujian (opsional)
```
pytest
```

## Pengingat
- Database SQLite `data/indoclickbait.db` dibuat otomatis saat backend pertama kali dijalankan.
- Salin `.env.example` menjadi `.env` hanya bila ingin mengubah pengaturan; jangan bagikan `.env` asli.
- Backend harus berjalan di port 8000 agar frontend dapat terhubung.
"""


def is_skipped(path: Path) -> bool:
    rel = path.relative_to(ROOT).as_posix()
    if any(rel == p or rel.startswith(p + "/") for p in SKIP_DIR_PATHS):
        return True
    if any(part in SKIP_DIR_NAMES for part in path.relative_to(ROOT).parts[:-1]):
        return True
    return path.name in SKIP_FILE_NAMES or path.name.endswith(SKIP_SUFFIXES)


def collect(skip_data: bool) -> list[Path]:
    dirs = INCLUDE_DIRS + ([] if skip_data else DATA_DIRS)
    files: list[Path] = []
    for name in dirs:
        base = ROOT / name
        if base.is_dir():
            files += [p for p in sorted(base.rglob("*")) if p.is_file() and not is_skipped(p)]
    for name in INCLUDE_FILES:
        if (ROOT / name).is_file():
            files.append(ROOT / name)
    return files


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description="Ekspor paket berbagi offline IndoClickbait Guard.")
    parser.add_argument("--skip-data", action="store_true", help="Lewati data/processed/ agar paket lebih kecil.")
    args = parser.parse_args()

    files = collect(args.skip_data)
    OUT_DIR.mkdir(exist_ok=True)
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in files:
            archive.write(path, f"{PARENT}/{path.relative_to(ROOT).as_posix()}")
        archive.writestr(f"{PARENT}/README_SHARE.md", README_SHARE)

    SHA_PATH.write_text(f"{sha256_of(ZIP_PATH)}  {ZIP_PATH.name}\n", encoding="utf-8")

    skipped = list(IGNORED_SKIPPED) + (["data/processed"] if args.skip_data else [])
    included = [d for d in IGNORED_INCLUDED if not (args.skip_data and d == "data/processed")]
    print(f"Jumlah berkas di arsip : {len(files) + 1}")
    print("Folder ter-ignore yang IKUT masuk:")
    for name in included:
        count = sum(1 for p in files if p.relative_to(ROOT).as_posix().startswith(name + "/"))
        print(f"  + {name}/ ({count} berkas)")
    print("Folder ter-ignore yang DILEWATI:")
    for name in skipped:
        print(f"  - {name}/")
    print("Berkas runtime dilewati : data/*.db, *.db-journal, *.db-wal, .env, *.pyc")
    print(f"SHA-256                : {SHA_PATH.read_text(encoding='utf-8').split()[0]}")
    print(f"Ukuran akhir zip       : {ZIP_PATH.stat().st_size / (1024 * 1024):.2f} MB")
    print(f"Arsip                  : {ZIP_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
