"""Bangun notebook presentasi Colab IndoClickbait Guard (nbformat 4).

Pemakaian (dari root proyek):
    python scripts/build_colab_notebook.py

Keluaran: notebooks/IndoClickbait_Guard_Presentasi_Colab.ipynb
Skrip ini hanya menulis ke notebooks/; direktori ml/ tidak disentuh.
"""

from __future__ import annotations

import ast
from pathlib import Path

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

ROOT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_PATH = ROOT_DIR / "notebooks" / "IndoClickbait_Guard_Presentasi_Colab.ipynb"

CELLS: list = []


def bab(teks: str) -> None:
    CELLS.append(new_markdown_cell(teks.strip()))


def narasi(judul: str, tujuan: str, poin: str, tambahan: str = "") -> None:
    isi = f"### {judul}\n\n**Tujuan:** {tujuan}\n\n"
    if tambahan:
        isi += tambahan.strip() + "\n\n"
    isi += f"> **Poin Penjelasan untuk Presenter:** {poin}"
    CELLS.append(new_markdown_cell(isi))


def kode(sumber: str) -> None:
    CELLS.append(new_code_cell(sumber.strip("\n")))


# ---------------------------------------------------------------------------
# JUDUL
# ---------------------------------------------------------------------------
bab("""
# IndoClickbait Guard — Presentasi End-to-End (Google Colab)

**Siklus rekayasa:** Preprocessing → Training → Hyperparameter Tuning → Evaluasi → Unit Testing (`pytest`) → Jembatan FastAPI/Web.

| Mode | Flag | Isi |
|---|---|---|
| **Demo Cepat (default)** | `RUN_FULL_CSV_TRAINING = False` | Memakai artefak `ml/artifacts/*.joblib`, laporan JSON resmi, dan data sintetis kecil. Seluruh sel selesai dalam hitungan detik. |
| **Mode Penuh (opsional)** | `RUN_FULL_CSV_TRAINING = True` | Memuat `data/processed/clickid_ready.csv` (Google Drive / `files.upload()`), lalu menjalankan training, komparasi 3 algoritma, dan tuning dari CSV. |

**Cara pakai:** jalankan sel dari atas ke bawah (`Runtime → Run all`). Ubah flag di sel pertama Bab 1 bila ingin Mode Penuh.

> **Penting sebelum demo:** file `*.joblib` masuk `.gitignore` sehingga **tidak ikut** `git clone`. Simpan `best_clickbait_pipeline.joblib` dan `clickbait_patterns.joblib` di Google Drive (`MyDrive/IndoClickbait_Guard/`) atau siapkan untuk `files.upload()`. Sel Bab 1 akan mencarinya otomatis.
""")

# ---------------------------------------------------------------------------
# BAB 1
# ---------------------------------------------------------------------------
bab("## Bab 1 — Setup Lingkungan, Clone Repo & Cek Artefak")

narasi(
    "Bab 1.1 — Deteksi Lingkungan, Clone Repo & Instal Dependensi",
    "Menyiapkan folder kerja (Colab atau lokal), menginstal dependensi, dan menentukan `RUN_FULL_CSV_TRAINING`.",
    "Sel ini mendeteksi otomatis apakah kita berjalan di Colab atau di laptop. Di Colab, repositori di-clone lalu dependensi diinstal, "
    "termasuk versi `scikit-learn` yang sama dengan model kami. Semua kode yang dipakai setelah ini diimpor langsung dari repo, bukan salinan.",
)
kode(r'''
import importlib.metadata as meta
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

# ===== SAKLAR MODE =====================================================
RUN_FULL_CSV_TRAINING = False   # False = Demo Cepat (default) | True = Mode Penuh dari CSV
# =======================================================================

REPO_URL = "https://github.com/UlilAlFarizi/indoclickbait-guard.git"
IN_COLAB = "google.colab" in sys.modules


def jalankan(perintah):
    return subprocess.run(perintah, check=False)


if IN_COLAB:
    ROOT = Path("/content/indoclickbait-guard")
    if not ROOT.exists():
        jalankan(["git", "clone", "--depth", "1", REPO_URL, str(ROOT)])
    if not (ROOT / "ml" / "preprocessing.py").exists():
        raise RuntimeError(f"Clone gagal. Periksa REPO_URL: {REPO_URL}")
else:
    ROOT = Path.cwd().resolve()
    while not (ROOT / "ml" / "preprocessing.py").exists() and ROOT.parent != ROOT:
        ROOT = ROOT.parent
    if not (ROOT / "ml" / "preprocessing.py").exists():
        raise RuntimeError("Jalankan notebook dari dalam folder repositori indoclickbait-guard.")
os.chdir(ROOT)

# Versi scikit-learn yang dipakai melatih artefak (dibaca dari requirements-lock.txt)
PIN_SKLEARN = None
berkas_lock = ROOT / "requirements-lock.txt"
if berkas_lock.exists():
    for baris in berkas_lock.read_text(encoding="utf-8").splitlines():
        if baris.lower().startswith("scikit-learn=="):
            PIN_SKLEARN = baris.split("==", 1)[1].strip()

PAKET = ["PySastrawi", "scikit-learn", "fastapi", "httpx", "pytest", "pydantic",
         "joblib", "matplotlib", "seaborn", "pandas", "beautifulsoup4", "requests"]
MODUL = {"PySastrawi": "Sastrawi", "scikit-learn": "sklearn", "beautifulsoup4": "bs4"}

if IN_COLAB:
    umum = [p for p in PAKET if p != "scikit-learn"]
    jalankan([sys.executable, "-m", "pip", "install", "-q", *umum])
    terpasang = meta.version("scikit-learn") if importlib.util.find_spec("sklearn") else None
    if PIN_SKLEARN and terpasang != PIN_SKLEARN:
        hasil = jalankan([sys.executable, "-m", "pip", "install", "-q", f"scikit-learn=={PIN_SKLEARN}"])
        if hasil.returncode != 0:
            print(f"[PERINGATAN] scikit-learn=={PIN_SKLEARN} gagal dipasang; memakai versi bawaan Colab ({terpasang}).")
            jalankan([sys.executable, "-m", "pip", "install", "-q", "scikit-learn"])
    elif not PIN_SKLEARN:
        jalankan([sys.executable, "-m", "pip", "install", "-q", "scikit-learn"])
    if "sklearn" in sys.modules and PIN_SKLEARN and sys.modules["sklearn"].__version__ != PIN_SKLEARN:
        print("[PERINGATAN] sklearn sudah terimpor dengan versi lama. Pilih Runtime > Restart session, "
              "lalu jalankan ulang dari sel ini.")
else:
    hilang = [p for p in PAKET if importlib.util.find_spec(MODUL.get(p, p.replace("-", "_"))) is None]
    if hilang:
        print("Paket belum terpasang di lingkungan lokal:", ", ".join(hilang))
        print("Pasang dengan:", sys.executable, "-m pip install", " ".join(hilang))

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

print("Lingkungan   :", "Google Colab" if IN_COLAB else "Lokal")
print("Root repo    :", ROOT)
print("Mode         :", "PENUH (CSV)" if RUN_FULL_CSV_TRAINING else "DEMO CEPAT")
''')

narasi(
    "Bab 1.2 — Verifikasi Artefak, Laporan & Folder tests/",
    "Memastikan semua berkas yang dibaca Mode Cepat tersedia: `ml/artifacts/*.joblib`, `reports/*.json`, dan `tests/`.",
    "Berkas laporan JSON dan folder tests ikut ter-clone dari GitHub. Berkas model `.joblib` sengaja tidak di-commit karena ukurannya besar, "
    "jadi sel ini mengambilnya dari Google Drive atau dari unggahan manual. Jika semua berstatus ADA, seluruh demo berikutnya aman dijalankan.",
)
kode(r'''
import shutil
import zipfile

ART = ROOT / "ml" / "artifacts"
WAJIB_JOBLIB = ["best_clickbait_pipeline.joblib", "clickbait_patterns.joblib"]


def joblib_hilang():
    return [n for n in WAJIB_JOBLIB if not (ART / n).exists()]


def ambil_dari_folder(folder: Path):
    for nama in WAJIB_JOBLIB:
        for kandidat in [folder / nama, folder / "ml" / "artifacts" / nama, folder / "artifacts" / nama]:
            if kandidat.exists() and not (ART / nama).exists():
                shutil.copy2(kandidat, ART / nama)
    for zip_path in folder.glob("*.zip"):
        if joblib_hilang() and "indoclickbait" in zip_path.name.lower():
            with zipfile.ZipFile(zip_path) as zf:
                for anggota in zf.namelist():
                    nama = Path(anggota).name
                    if nama in joblib_hilang() and "artifacts" in anggota:
                        (ART / nama).write_bytes(zf.read(anggota))


if joblib_hilang() and IN_COLAB:
    print("Berkas .joblib tidak ikut git clone (di-ignore Git). Mencari di Google Drive...")
    try:
        from google.colab import drive
        drive.mount("/content/drive")
        akar_drive = Path("/content/drive/MyDrive")
        for sub in ["IndoClickbait_Guard", "IndoClickbait", "indoclickbait-guard", ""]:
            ambil_dari_folder(akar_drive / sub)
    except Exception as galat:
        print("Mount Drive dilewati:", galat)
    if joblib_hilang():
        from google.colab import files
        print("Unggah manual file berikut:", ", ".join(joblib_hilang()))
        for nama, isi in files.upload().items():
            if nama in WAJIB_JOBLIB:
                (ART / nama).write_bytes(isi)

BERKAS_LAPORAN = [
    "ml/artifacts/bab4_evaluation_report.json",
    "ml/artifacts/bab4_temporal_2026_report.json",
    "ml/artifacts/metrics_summary.json",
    "ml/artifacts/bab4_confusion_matrix.svg",
    "reports/benchmark_latency.json",
    "reports/epoch_training_history.csv",
    "reports/epoch_training_history.json",
    "data/external/uji_berita_2026.csv",
    "tests/test_api.py", "tests/test_predictor.py", "tests/test_preprocessing.py",
] + [f"ml/artifacts/{n}" for n in WAJIB_JOBLIB]

print(f"{'Berkas':<52}Status")
print("-" * 62)
for rel in BERKAS_LAPORAN:
    print(f"{rel:<52}{'ADA' if (ROOT / rel).exists() else 'HILANG'}")

ARTEFAK_SIAP = not joblib_hilang()
LAPORAN_SIAP = all((ROOT / r).exists() for r in BERKAS_LAPORAN if r.endswith((".json", ".csv", ".svg", ".py")))
PESAN_TANPA_ARTEFAK = ("[DILEWATI] Model .joblib belum tersedia. Letakkan file di Google Drive "
                       "(MyDrive/IndoClickbait_Guard/) atau unggah manual, lalu jalankan ulang Bab 1.2.")
print("\nARTEFAK_SIAP =", ARTEFAK_SIAP, "| LAPORAN_SIAP =", LAPORAN_SIAP)
if not ARTEFAK_SIAP:
    print(PESAN_TANPA_ARTEFAK)
''')

narasi(
    "Bab 1.3 — Cek Versi Python & scikit-learn Saat Memuat Model",
    "Mencegah kegagalan demo akibat perbedaan versi `scikit-learn` antara komputer pelatihan dan Colab.",
    "Model disimpan dengan `joblib`, dan format itu peka terhadap versi scikit-learn. Sel ini mencetak versi di lingkungan ini, "
    "membandingkannya dengan versi pelatihan, lalu memuat model sambil menangkap peringatan. Jika berbeda dan gagal, kita punya langkah cadangan yang jelas, bukan error yang membingungkan.",
)
kode(r'''
import platform
import warnings

import joblib
import sklearn

print("Python           :", platform.python_version())
print("scikit-learn     :", sklearn.__version__, "(versi pelatihan artefak:", PIN_SKLEARN or "tidak diketahui", ")")

PIPE_PROD = None
if ARTEFAK_SIAP:
    with warnings.catch_warnings(record=True) as catatan:
        warnings.simplefilter("always")
        try:
            PIPE_PROD = joblib.load(ART / "best_clickbait_pipeline.joblib")
            joblib.load(ART / "clickbait_patterns.joblib")
        except Exception as galat:
            print("\n[GAGAL MEMUAT MODEL]", type(galat).__name__, "-", galat)
            print("Langkah cadangan: (1) jalankan  pip install scikit-learn==" + str(PIN_SKLEARN or "<versi pelatihan>"),
                  "lalu Runtime > Restart session; (2) atau lanjutkan demo tanpa model (sel yang butuh model akan dilewati).")
            ARTEFAK_SIAP = False
    versi_beda = [str(c.message) for c in catatan if "version" in str(c.message).lower()]
    if versi_beda:
        print("\n[PERINGATAN VERSI] Artefak dimuat dengan versi scikit-learn berbeda:")
        print(" -", versi_beda[0][:300])
        print("Hasil prediksi bisa sedikit berbeda; bila error muncul, samakan versi seperti langkah cadangan di atas.")
    elif ARTEFAK_SIAP:
        print("\nModel dimuat tanpa peringatan versi.")

if ARTEFAK_SIAP:
    from ml.predictor import predict_batch, predict_title
    predict_title("Pemanasan model")  # warm-up agar latensi demo stabil
    print("Pemanasan model selesai. Fungsi ml.predictor siap dipakai.")
''')

narasi(
    "Bab 1.4 — Utilitas Data Sintetis untuk Demo",
    "Menyediakan generator judul sintetis berbahasa Indonesia yang dipakai demo tuning dan benchmark.",
    "Data sintetis ini dibuat sendiri dari templat kalimat, sama sekali bukan data evaluasi. "
    "Kami sengaja memisahkannya dari data uji resmi dan dari sampel kesalahan model agar tidak ada kebocoran data. "
    "Fungsinya hanya mendemonstrasikan mekanisme, sedangkan angka resmi tetap berasal dari laporan repositori.",
)
kode(r'''
import random

import numpy as np
import pandas as pd
from IPython.display import display

SUBJEK = ["Timnas", "Persija", "Pemerintah Daerah", "Bank Indonesia", "Artis Ternama", "Menteri Keuangan",
          "Startup Lokal", "Warga Bandung", "Atlet Bulutangkis", "Kepolisian"]
TOPIK = ["harga beras", "turnamen bulutangkis", "aturan pajak baru", "film layar lebar", "aplikasi dompet digital",
         "jalan tol", "kurs rupiah", "liga domestik", "program vaksin", "kampanye pemilu"]
AKSI = ["resmikan", "umumkan", "evaluasi", "tetapkan", "rilis", "laporkan", "bahas", "tinjau"]
KOTA = ["Jakarta", "Surabaya", "Medan", "Makassar", "Yogyakarta", "Bandung"]
SUFIKS = ["", "", "hari ini", "pekan ini", "menurut sumber", "kata warganet", "sore tadi"]
TEMPLAT_CB = [
    "TERNYATA Ini Rahasia {s} soal {t}! Nomor {n} Bikin Kaget!",
    "{n} Fakta {t} yang Jarang Diketahui, Begini Penjelasannya",
    "Astaga! {s} Bikin Heboh Soal {t}, Simak Alasannya",
    "Tak Disangka, Inilah Sosok di Balik {t}",
    "Viral! {s} Ungkap Penyebab {t} yang Mengejutkan",
    "Waduh, Begini Nasib {t} Setelah {s} Bicara",
]
TEMPLAT_INFO = [
    "{s} {a} kebijakan {t} di {k}",
    "{s} {a} data {t} pada triwulan {q}",
    "Rapat {s} di {k} bahas {t} dan anggaran {n} miliar",
    "{s} {a} laporan {t} untuk wilayah {k}",
    "Harga dan {t} di {k} stabil sepanjang pekan, kata {s}",
]


def buat_korpus_sintetis(jumlah, frac_clickbait=0.5, noise=0.05, campur=0.18, seed=7):
    """Mengembalikan (judul, label).
    campur = proporsi judul ambigu (gaya templat kelas lawan), noise = proporsi label dibalik,
    agar skor demo tidak 100%."""
    acak = random.Random(seed)
    judul, label = [], []
    for _ in range(jumlah):
        cb = acak.random() < frac_clickbait
        gaya_cb = (not cb) if acak.random() < campur else cb
        pola = acak.choice(TEMPLAT_CB if gaya_cb else TEMPLAT_INFO)
        teks = pola.format(s=acak.choice(SUBJEK), t=acak.choice(TOPIK), a=acak.choice(AKSI),
                           k=acak.choice(KOTA), n=acak.randint(2, 12), q=acak.randint(1, 4))
        teks = (teks + " " + acak.choice(SUFIKS)).strip()
        if acak.random() < 0.25:
            teks += " " + " ".join([acak.choice(["penting", "viral", "resmi"])] * acak.randint(2, 3))
        y = int(cb)
        if acak.random() < noise:
            y = 1 - y
        judul.append(teks)
        label.append(y)
    return judul, np.array(label)


KORPUS_DEMO, LABEL_DEMO = buat_korpus_sintetis(400, seed=11)
contoh = pd.DataFrame({"judul sintetis": KORPUS_DEMO[:5], "label": LABEL_DEMO[:5]})
display(contoh)
print(f"Korpus demo: {len(KORPUS_DEMO)} judul, clickbait = {int(LABEL_DEMO.sum())}")
''')

# ---------------------------------------------------------------------------
# BAB 2
# ---------------------------------------------------------------------------
bab("## Bab 2 — Eksplorasi Dataset CLICK-ID & Pemetaan Kategori")

narasi(
    "Bab 2.1 — Asal Dataset CLICK-ID & Distribusi Kelas",
    "Menjelaskan sumber data sekunder dan memperlihatkan jumlah judul per kelas untuk dua skenario: `full_main` dan `all_agree`.",
    "Kami memakai dataset sekunder CLICK-ID dari William dan Sari (2020), diterbitkan di jurnal Data in Brief (Elsevier), dengan dua label biner: clickbait = 1 dan non-clickbait = 0. "
    "Skenario full_main memuat semua judul teranotasi, sedangkan all_agree hanya judul yang disepakati ketiga anotator, sehingga labelnya lebih bersih. "
    "Model produksi kami dilatih pada all_agree karena konsensus anotator mengurangi derau label.",
    tambahan=(
        "**Sumber:** William, A. & Sari, Y. (2020). *CLICK-ID: A novel dataset for Indonesian clickbait headlines.* Data in Brief (Elsevier).\n\n"
        "Angka di bawah dibaca langsung dari `ml/artifacts/metrics_summary.json` (hasil pelatihan resmi), bukan diketik manual."
    ),
)
kode(r'''
import json

import matplotlib.pyplot as plt

RINGKAS = json.loads((ROOT / "ml/artifacts/metrics_summary.json").read_text(encoding="utf-8"))
baris = []
for nama, s in RINGKAS["scenarios"].items():
    baris.append({"Skenario": nama, "Total judul": s["dataset_rows"],
                  "Clickbait (1)": s["clickbait_rows"], "Non-clickbait (0)": s["non_clickbait_rows"]})
df_dist = pd.DataFrame(baris)
df_dist["% clickbait"] = (df_dist["Clickbait (1)"] / df_dist["Total judul"] * 100).round(2)
display(df_dist)

fig, ax = plt.subplots(figsize=(6.5, 3.6))
df_dist.set_index("Skenario")[["Non-clickbait (0)", "Clickbait (1)"]].plot(
    kind="bar", stacked=True, ax=ax, color=["#4c72b0", "#c44e52"])
ax.set_title("Distribusi Kelas CLICK-ID per Skenario")
ax.set_ylabel("Jumlah judul")
plt.xticks(rotation=0)
plt.tight_layout()
plt.show()
''')

narasi(
    "Bab 2.2 — Pemetaan Kategori Mentah ke 5 Kategori Utama + Lainnya",
    "Memperlihatkan aturan `map_kategori` dari `ml/prepare_data.py` dan mengujinya pada contoh pasangan kategori/sub-kategori.",
    "Setiap portal berita memakai nama kategori yang berbeda-beda, misalnya Bola, Sport, atau Sepak Bola. "
    "Kami memetakan semuanya ke lima kategori utama dengan aturan kata kunci, dan sisanya masuk Lainnya. "
    "Jumlah per kategori hanya dihitung bila berkas CSV olahan tersedia, sehingga tidak ada angka yang kami karang.",
    tambahan=("Tabel aturan dihitung dari kode asli. Distribusi per kategori memerlukan `data/processed/clickid_ready.csv` "
              "(tersedia di komputer lokal atau pada Mode Penuh)."),
)
kode(r'''
from ml import prepare_data as pemetaan

ATURAN = {
    "Teknologi & Sains": (pemetaan.TEKNOLOGI_CATS, pemetaan.TEKNOLOGI_SUBS),
    "Olahraga": (pemetaan.OLAHRAGA_CATS, pemetaan.OLAHRAGA_SUBS),
    "Ekonomi & Bisnis": (pemetaan.EKONOMI_CATS, pemetaan.EKONOMI_SUBS),
    "Hiburan & Selebritas": (pemetaan.HIBURAN_CATS, pemetaan.HIBURAN_SUBS),
    "Politik & Pemerintahan": (pemetaan.POLITIK_CATS, pemetaan.POLITIK_SUBS),
}
tabel_aturan = pd.DataFrame([
    {"Kategori utama": k, "Kata kunci kategori": len(c), "Kata kunci sub-kategori": len(s),
     "Contoh": ", ".join(sorted(c)[:4])}
    for k, (c, s) in ATURAN.items()
])
display(tabel_aturan)

CONTOH_PASANGAN = [("Tekno", "Gadget"), ("Bola", "Liga 1"), ("Ekonomi", "Saham"), ("Selebriti", "Hot Gossip"),
                   ("Politik", ""), ("Otomotif", "MotoGP"), ("Kesehatan", "")]
display(pd.DataFrame([
    {"category": c, "sub-category": s, "kategori_5": pemetaan.map_kategori(c, s)} for c, s in CONTOH_PASANGAN
]))

CSV_OLAHAN = ROOT / "data/processed/clickid_ready.csv"
if CSV_OLAHAN.exists():
    df_olahan = pd.read_csv(CSV_OLAHAN)
    print(f"\nData olahan tersedia: {len(df_olahan):,} judul | "
          f"{df_olahan['category'].nunique()} nilai kategori mentah | {df_olahan['source'].nunique()} nilai sumber.")
    dist5 = df_olahan["kategori_5"].value_counts()
    display(dist5.rename("Jumlah judul").to_frame())
    dist5.plot(kind="barh", color="#4c72b0", title="Distribusi kategori_5 (dari clickid_ready.csv)")
    plt.gca().invert_yaxis()
    plt.tight_layout()
    plt.show()
else:
    print("\nclickid_ready.csv tidak ada pada Demo Cepat, sehingga jumlah per kategori tidak ditampilkan (tidak dikarang).")
''')

# ---------------------------------------------------------------------------
# BAB 3
# ---------------------------------------------------------------------------
bab("## Bab 3 — Bedah Preprocessing Data Langkah demi Langkah (Live Demo)")

narasi(
    "Bab 3.1 — Tujuh Fitur Leksikal & Normalisasi MinMaxScaler",
    "Mengekstrak 7 fitur leksikal dari teks mentah (sebelum stemming) memakai `ml.preprocessing`, lalu menormalkannya dengan `MinMaxScaler(clip=True)`.",
    "Fitur leksikal dihitung dari judul asli sebelum stemming, supaya tanda seru, huruf kapital, dan angka di awal tidak hilang. "
    "Judul sensasional jelas memberi sinyal lebih kuat dibanding judul informatif. "
    "Nilainya lalu dinormalkan ke rentang 0 sampai 1 agar sebanding dengan bobot TF-IDF.",
)
kode(r'''
from ml.preprocessing import (CUSTOM_STOPWORDS, RETAINED_WORDS, _TRIGGER_PATTERNS, LexicalFeatureExtractor,
                              build_feature_union, extract_lexical_features, find_trigger_words,
                              preprocess_text, stem_token)

JUDUL_SENSASIONAL = "TERNYATA Ini Rahasia Timnas Menang! Nomor 3 Bikin Kaget!"
JUDUL_INFORMATIF = "Bank Indonesia Tetapkan Suku Bunga Acuan 6 Persen pada Rapat Dewan Gubernur"
DUA_JUDUL = [JUDUL_SENSASIONAL, JUDUL_INFORMATIF]

if PIPE_PROD is not None:
    FU = PIPE_PROD.named_steps["features"]
    print("Vocabulary: memakai transformer produksi dari best_clickbait_pipeline.joblib")
else:
    FU = build_feature_union().fit(KORPUS_DEMO)
    print("Vocabulary: transformer demo yang dilatih pada korpus sintetis (model produksi belum tersedia)")

NAMA_FITUR = list(LexicalFeatureExtractor.FEATURE_NAMES)
mentah = np.array([extract_lexical_features(j) for j in DUA_JUDUL])
skala = np.round(dict(FU.transformer_list)["lexical"].transform(DUA_JUDUL), 3)
tabel_fitur = pd.DataFrame(
    {"fitur": NAMA_FITUR,
     "sensasional (mentah)": mentah[0], "sensasional (0-1)": skala[0],
     "informatif (mentah)": mentah[1], "informatif (0-1)": skala[1]}
)
display(tabel_fitur)
''')

narasi(
    "Bab 3.2 — Deteksi 37 Trigger Words (Regex)",
    "Menampilkan daftar pola regex pemicu clickbait dan kata pemicu yang terdeteksi pada dua judul contoh.",
    "Trigger words adalah pola kata khas clickbait seperti ternyata, rahasia, viral, atau bikin kaget. "
    "Kami memeliharanya sebagai 37 pola regex, dan jumlah kecocokannya menjadi fitur ketujuh. "
    "Pada judul sensasional terdeteksi beberapa pemicu, sedangkan judul informatif nyaris tidak ada.",
)
kode(r'''
print(f"Jumlah pola trigger words di kode: {len(_TRIGGER_PATTERNS)}")
print("Pola:", " | ".join(_TRIGGER_PATTERNS))
print()
display(pd.DataFrame({
    "judul": DUA_JUDUL,
    "kata pemicu terdeteksi": [", ".join(find_trigger_words(j)) or "-" for j in DUA_JUDUL],
    "jumlah": [len(find_trigger_words(j)) for j in DUA_JUDUL],
}))
''')

narasi(
    "Bab 3.3 — Pembersihan Teks, Custom Stopwords & Stemming PySastrawi",
    "Membedah token demi token: huruf kecil, hapus tanda baca, saring stopword khusus, lalu stemming.",
    "Stopword bawaan Sastrawi membuang kata seperti ini, begini, dan ternyata, padahal justru itu ciri clickbait. "
    "Karena itu kami membuat Custom Stopwords yang mempertahankan kata-kata tersebut, lalu menerapkan stemming PySastrawi pada sisa token. "
    "Hasil akhir tahap per tahap ini sama persis dengan fungsi preprocess_text yang dipakai model.",
)
kode(r'''
from Sastrawi.StopWordRemover.StopWordRemoverFactory import StopWordRemoverFactory

from ml.preprocessing import _NON_ALNUM_REGEX, _URL_REGEX

STOP_SASTRAWI = set(StopWordRemoverFactory().get_stop_words())
print(f"Stopword bawaan Sastrawi: {len(STOP_SASTRAWI)} | Custom Stopwords: {len(CUSTOM_STOPWORDS)}")
dipertahankan = sorted(RETAINED_WORDS & STOP_SASTRAWI)
print("Kata clickbait yang DIKEMBALIKAN (ada di stopword Sastrawi, tapi dipertahankan):")
print("  ", ", ".join(dipertahankan))


def bedah(judul):
    kecil = _URL_REGEX.sub(" ", judul.lower())
    bersih = _NON_ALNUM_REGEX.sub(" ", kecil)
    baris, akhir = [], []
    for tok in bersih.split():
        if tok in CUSTOM_STOPWORDS:
            baris.append((tok, "dibuang (stopword)", "-"))
            continue
        hasil = tok if tok.isdigit() else stem_token(tok)
        baris.append((tok, "dipertahankan" if tok in RETAINED_WORDS else "diproses", hasil))
        akhir.append(hasil)
    assert " ".join(akhir) == preprocess_text(judul)
    return kecil, bersih, pd.DataFrame(baris, columns=["token", "status", "hasil stemming"]), " ".join(akhir)


for judul in DUA_JUDUL:
    kecil, bersih, tabel_token, akhir = bedah(judul)
    print("\n" + "=" * 70)
    print("Asli      :", judul)
    print("Huruf kecil:", kecil)
    print("Tanpa tanda baca:", bersih)
    display(tabel_token)
    print("Hasil akhir preprocess_text:", akhir)
''')

narasi(
    "Bab 3.4 — Pembobotan Hybrid TF-IDF hingga Matriks Sparse Gabungan",
    "Menggabungkan blok leksikal, TF-IDF kata (n-gram 1–2) dan TF-IDF karakter (n-gram 3–5) menjadi satu matriks sparse.",
    "TF-IDF memberi bobot tinggi pada kata yang khas untuk sebuah judul. Kami menggabungkan dua sudut pandang: n-gram kata 1 sampai 2 dengan min_df 2, dan n-gram karakter 3 sampai 5 dengan min_df 3. "
    "Keduanya memakai sublinear_tf dan normalisasi L2, lalu ditempel dengan 7 fitur leksikal menjadi satu matriks sparse yang siap dibaca classifier.",
)
kode(r'''
from scipy import sparse

blok = dict(FU.transformer_list)
for nama_blok in ["word_tfidf", "char_tfidf"]:
    p = blok[nama_blok].get_params()
    print(f"{nama_blok:<11}: analyzer={p['analyzer']}, ngram_range={p['ngram_range']}, min_df={p['min_df']}, "
          f"sublinear_tf={p['sublinear_tf']}, norm={p['norm']}")

X = FU.transform(DUA_JUDUL)
print("\nMatriks gabungan:", X.shape, "| tipe:", type(X).__name__)
ukuran = []
for nama_blok, transformer in FU.transformer_list:
    Xb = transformer.transform(DUA_JUDUL)
    Xb = sparse.csr_matrix(Xb)
    ukuran.append({"blok": nama_blok, "jumlah fitur": Xb.shape[1],
                   "nonzero sensasional": int(Xb[0].nnz), "nonzero informatif": int(Xb[1].nnz),
                   "norma L2 sensasional": round(float(np.sqrt(Xb[0].multiply(Xb[0]).sum())), 3)})
display(pd.DataFrame(ukuran))

kata = blok["word_tfidf"]
nama_kata = kata.get_feature_names_out()
baris_kata = sparse.csr_matrix(kata.transform([JUDUL_SENSASIONAL]))
urut = np.argsort(baris_kata.data)[::-1][:8]
print("\nTop 8 term TF-IDF kata untuk judul sensasional:")
display(pd.DataFrame({"term": nama_kata[baris_kata.indices[urut]], "bobot": np.round(baris_kata.data[urut], 3)}))
''')

# ---------------------------------------------------------------------------
# BAB 4
# ---------------------------------------------------------------------------
bab("## Bab 4 — Training Model & Komparasi 3 Algoritma (5-Fold Stratified CV)")

narasi(
    "Bab 4.1 — Arsitektur Pipeline Training",
    "Menampilkan struktur `FeatureUnion` + classifier untuk ketiga kandidat dari `ml.train.build_candidate_models`.",
    "Setiap model punya tahap fitur yang sama persis, yaitu FeatureUnion berisi fitur leksikal, TF-IDF kata, dan TF-IDF karakter. Yang berbeda hanya classifier di ujungnya. "
    "Dengan begitu perbandingan antar algoritma adil, karena selisih skor murni berasal dari classifier-nya.",
)
kode(r'''
from ml.train import build_candidate_models

KANDIDAT = build_candidate_models()
for nama, pipa in KANDIDAT.items():
    langkah = " -> ".join(f"{n}[{type(s).__name__}]" for n, s in pipa.steps)
    print(f"{nama:<26}: {langkah}")
    print(f"{'':<26}  classifier = {pipa.named_steps['clf']}")
print("\nIsi FeatureUnion:")
for nama_blok, transformer in KANDIDAT["Logistic Regression"].named_steps["features"].transformer_list:
    print(f"  - {nama_blok:<11}: {type(transformer).__name__}")
''')

narasi(
    "Bab 4.2 — Kurva Konvergensi Binary Log-Loss per Epoch",
    "Menampilkan penurunan log-loss `SGDClassifier(loss=\"log_loss\")` per epoch (`partial_fit`).",
    "Kurva ini menunjukkan model benar-benar belajar: loss latih turun seiring epoch. "
    "Pada Demo Cepat kami memuat riwayat pelatihan resmi yang sudah tersimpan di repositori, jadi tidak ada angka karangan. "
    "Perhatikan bahwa akurasi validasi sekitar 80 persen karena ini monitor pada dataset full_main, berbeda dari model produksi pada all_agree.",
    tambahan=("**Sumber kurva:** Demo Cepat memuat `reports/epoch_training_history.csv` (hasil run nyata pada `full_main`, 25 epoch). "
              "Bila `RUN_FULL_CSV_TRAINING=True`, kurva dihitung ulang dari `clickid_ready.csv` (hanya di memori)."),
)
kode(r'''
import matplotlib.pyplot as plt

if RUN_FULL_CSV_TRAINING and (ROOT / "data/processed/clickid_ready.csv").exists():
    from sklearn.linear_model import SGDClassifier
    from sklearn.metrics import log_loss
    from sklearn.model_selection import train_test_split

    from ml.train import MAIN_DATA_PATH, load_clean_titles_labels

    judul_all, label_all = load_clean_titles_labels(MAIN_DATA_PATH)
    jt, jv, yt, yv = train_test_split(judul_all, label_all, test_size=0.2, stratify=label_all, random_state=42)
    fu_epoch = build_feature_union()
    Xt, Xv = fu_epoch.fit_transform(jt), fu_epoch.transform(jv)
    sgd = SGDClassifier(loss="log_loss", alpha=1e-4, random_state=42)
    acak = np.random.RandomState(42)
    riwayat = []
    for epoch in range(1, 26):
        urutan = acak.permutation(Xt.shape[0])
        for i in range(0, len(urutan), 256):
            idx = urutan[i:i + 256]
            sgd.partial_fit(Xt[idx], yt[idx], classes=[0, 1])
        riwayat.append({"epoch": epoch,
                        "train_loss": log_loss(yt, sgd.predict_proba(Xt), labels=[0, 1]),
                        "val_loss": log_loss(yv, sgd.predict_proba(Xv), labels=[0, 1]),
                        "val_accuracy": float(sgd.score(Xv, yv))})
    df_epoch = pd.DataFrame(riwayat)
    judul_grafik = "Kurva Log-Loss SGDClassifier per Epoch (dihitung ulang dari CSV penuh, full_main)"
elif (ROOT / "reports/epoch_training_history.csv").exists():
    df_epoch = pd.read_csv(ROOT / "reports/epoch_training_history.csv")
    judul_grafik = "Kurva Log-Loss per Epoch (data resmi reports/epoch_training_history.csv, full_main)"
else:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import SGDClassifier
    from sklearn.metrics import log_loss

    X_demo = TfidfVectorizer().fit_transform(KORPUS_DEMO)
    sgd = SGDClassifier(loss="log_loss", alpha=1e-4, random_state=42)
    riwayat = []
    for epoch in range(1, 26):
        sgd.partial_fit(X_demo, LABEL_DEMO, classes=[0, 1])
        riwayat.append({"epoch": epoch, "train_loss": log_loss(LABEL_DEMO, sgd.predict_proba(X_demo)), "val_loss": np.nan})
    df_epoch = pd.DataFrame(riwayat)
    judul_grafik = "SIMULASI konvergensi pada data sintetis (riwayat resmi tidak tersedia)"

fig, ax = plt.subplots(figsize=(7, 3.8))
ax.plot(df_epoch["epoch"], df_epoch["train_loss"], marker="o", ms=3, label="Log-loss latih", color="#4c72b0")
if df_epoch["val_loss"].notna().any():
    ax.plot(df_epoch["epoch"], df_epoch["val_loss"], marker="s", ms=3, label="Log-loss validasi", color="#c44e52")
ax.set_title(judul_grafik, fontsize=9)
ax.set_xlabel("Epoch")
ax.set_ylabel("Binary log-loss")
ax.legend()
plt.tight_layout()
plt.show()
akhir = df_epoch.iloc[-1]
print(f"Epoch terakhir: train_loss={akhir['train_loss']:.4f}"
      + (f", val_loss={akhir['val_loss']:.4f}, val_accuracy={akhir['val_accuracy']*100:.2f}%" if "val_accuracy" in akhir else ""))
''')

narasi(
    "Bab 4.3 — Komparasi 3 Algoritma (5-Fold Stratified CV)",
    "Membandingkan Logistic Regression, Calibrated Linear SVM, dan Multinomial Naive Bayes dalam tabel dan grafik batang.",
    "Ketiga algoritma diuji dengan 5-Fold Stratified Cross-Validation pada fitur yang sama. Logistic Regression unggul pada F1-Score di skenario all_agree, sehingga dipilih sebagai model produksi. "
    "Angka resmi dibaca dari berkas laporan; hanya Logistic Regression yang punya ROC-AUC resmi, dari evaluasi Out-of-Fold di Bab 6.",
    tambahan=("Pada Mode Penuh, perbandingan dijalankan ulang dari `clickid_ready.csv` untuk skenario `full_main` "
              "(berkas `all_agree` mentah tidak tersedia di Colab), sehingga angkanya berbeda dari laporan `all_agree`."),
)
kode(r'''
LAPORAN_BAB4 = json.loads((ROOT / "ml/artifacts/bab4_evaluation_report.json").read_text(encoding="utf-8"))
auc_lr = LAPORAN_BAB4["oof_metrics"]["roc_auc"]

if RUN_FULL_CSV_TRAINING and (ROOT / "data/processed/clickid_ready.csv").exists():
    from sklearn.model_selection import StratifiedKFold

    from ml.train import MAIN_DATA_PATH, evaluate_scenario, load_clean_titles_labels

    judul_cv, label_cv = load_clean_titles_labels(MAIN_DATA_PATH)
    hasil_cv, _ = evaluate_scenario("full_main (dihitung ulang)", judul_cv, label_cv,
                                    StratifiedKFold(n_splits=5, shuffle=True, random_state=42))
    nama_skenario = "full_main (dihitung ulang dari CSV)"
else:
    hasil_cv = RINGKAS["scenarios"]["all_agree"]["models"]
    nama_skenario = "all_agree (laporan resmi ml/artifacts/metrics_summary.json)"

baris = []
for model, m in hasil_cv.items():
    baris.append({"Model": model.replace("Linear SVM", "Calibrated Linear SVM"),
                  "Accuracy": m["accuracy_mean"] * 100, "Precision": m["precision_mean"] * 100,
                  "Recall": m["recall_mean"] * 100, "F1-Score": m["f1_mean"] * 100,
                  "ROC-AUC": round(auc_lr * 100 + 1e-9, 2) if model == "Logistic Regression" and "all_agree" in nama_skenario else np.nan})
df_cv = pd.DataFrame(baris).set_index("Model")
print("Skenario:", nama_skenario)
display(df_cv.round(2))

metrik = ["Accuracy", "Precision", "Recall", "F1-Score"]
ax = df_cv[metrik].plot(kind="bar", figsize=(8, 4), color=["#4c72b0", "#55a868", "#c44e52", "#8172b2"])
ax.set_ylim(60, 100)
ax.set_ylabel("Skor rata-rata 5 fold (%)")
ax.set_title("Komparasi 3 Algoritma - " + nama_skenario.split(" (")[0], fontsize=10)
plt.xticks(rotation=0)
plt.tight_layout()
plt.show()
print("ROC-AUC resmi hanya tersedia untuk Logistic Regression (Out-of-Fold, Bab 6).")
''')

# ---------------------------------------------------------------------------
# BAB 5
# ---------------------------------------------------------------------------
bab("## Bab 5 — Hyperparameter Tuning & Rasionalisasi Parameter Produksi")

narasi(
    "Bab 5.1 — Eksperimen Tuning: C, class_weight, dan sublinear_tf",
    "Menjalankan tuning terstruktur (`GridSearchCV` + eksperimen terkontrol) untuk tiga hiperparameter.",
    "Pada Demo Cepat sel ini hanya Simulasi Mekanisme Tuning dengan data sintetis, bukan bukti skor akhir. Tujuannya memperlihatkan cara kami menguji tiga hal: nilai regularisasi C, class_weight, dan sublinear_tf. "
    "Tuning sesungguhnya pada dataset CLICK-ID berjalan saat RUN_FULL_CSV_TRAINING bernilai True. Tidak ada berkas model produksi yang ditimpa.",
    tambahan=(
        "> **Simulasi Mekanisme Tuning (Toy Demo — bukan bukti skor akhir)** *(Demo Cepat)*\n"
        "> Data sintetis 600 judul seimbang untuk `C` dan `sublinear_tf`. Untuk `class_weight` dipakai varian 900 judul dengan 25% clickbait "
        "agar efeknya pada kelas minoritas terlihat (pada data seimbang, `balanced` praktis sama dengan `None`).\n\n"
        "Mode Penuh memakai fitur Hybrid TF-IDF asli pada CSV penuh dan membutuhkan beberapa menit."
    ),
)
kode(r'''
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_validate
from sklearn.pipeline import Pipeline

MODE_TUNING_PENUH = RUN_FULL_CSV_TRAINING and (ROOT / "data/processed/clickid_ready.csv").exists()
CV_TUNING = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
SKOR = {"f1": "f1", "recall": "recall", "precision": "precision"}

if MODE_TUNING_PENUH:
    from ml.train import MAIN_DATA_PATH, load_clean_titles_labels
    judul_seimbang, label_seimbang = load_clean_titles_labels(MAIN_DATA_PATH)
    judul_minor, label_minor = judul_seimbang, label_seimbang
    LABEL_TUNING = "Tuning pada CLICK-ID penuh (full_main)"
else:
    judul_seimbang, label_seimbang = buat_korpus_sintetis(600, frac_clickbait=0.5, noise=0.12, seed=21)
    judul_minor, label_minor = buat_korpus_sintetis(900, frac_clickbait=0.25, noise=0.12, seed=22)
    LABEL_TUNING = "Simulasi Mekanisme Tuning (Toy Demo - bukan bukti skor akhir)"


def buat_pipa(C=1.5, class_weight="balanced", sublinear=True):
    if MODE_TUNING_PENUH:
        fitur = build_feature_union()
        for _, tr in fitur.transformer_list:
            if hasattr(tr, "sublinear_tf"):
                tr.set_params(sublinear_tf=sublinear)
    else:
        fitur = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=sublinear)
    return Pipeline([("features", fitur),
                     ("clf", LogisticRegression(C=C, class_weight=class_weight, max_iter=1000, random_state=42))])


def grid(judul, label, parameter):
    gs = GridSearchCV(buat_pipa(), parameter, scoring=SKOR, refit=False, cv=CV_TUNING, n_jobs=1)
    gs.fit(judul, label)
    h = pd.DataFrame(gs.cv_results_)
    return h[[c for c in h.columns if c.startswith("param_") or c.startswith("mean_test_")]]


print(LABEL_TUNING)
hasil_c = grid(judul_seimbang, label_seimbang, {"clf__C": [0.5, 1.0, 1.5, 2.0]})
hasil_cw = grid(judul_minor, label_minor, {"clf__class_weight": [None, "balanced"]})

baris_sub = []
for nilai in [True, False]:
    cv_out = cross_validate(buat_pipa(sublinear=nilai), judul_seimbang, label_seimbang, cv=CV_TUNING, scoring=SKOR, n_jobs=1)
    baris_sub.append({"sublinear_tf": nilai, "mean_test_f1": cv_out["test_f1"].mean(),
                      "mean_test_recall": cv_out["test_recall"].mean(),
                      "mean_test_precision": cv_out["test_precision"].mean()})
hasil_sub = pd.DataFrame(baris_sub)

print("\n[1] Regularisasi C (class_weight=balanced, sublinear_tf=True)")
display(hasil_c.round(4))
print("[2] class_weight pada data dengan kelas clickbait sebagai minoritas")
display(hasil_cw.round(4))
print("[3] sublinear_tf")
display(hasil_sub.round(4))
''')

narasi(
    "Bab 5.2 — Grafik Kurva Parameter & Kesimpulan Parameter Produksi",
    "Memvisualisasikan hasil tuning lalu menyimpulkan mengapa produksi memakai `LogisticRegression(C=1.5, class_weight=\"balanced\", max_iter=1000)` + Sublinear Hybrid TF-IDF.",
    "Grafik menunjukkan bagaimana F1-Score dan Recall bereaksi terhadap tiap parameter. Pilihan produksi kami adalah C sama dengan 1,5, class_weight balanced, dan TF-IDF sublinear. "
    "Alasannya: regularisasi sedang menahan overfitting, balanced melindungi Recall kelas clickbait yang lebih sedikit, dan sublinear meredam kata berulang pada judul pendek. "
    "Skor akhir resmi tetap dari laporan Bab 4 dan 6, bukan dari simulasi ini.",
    tambahan=(
        "**Rasionalisasi parameter produksi** (konfigurasi di `ml/train.py`):\n\n"
        "- `C=1.5`: regularisasi sedang. Nilai terlalu kecil membuat model kurang peka pada pola clickbait, nilai terlalu besar rawan menghafal.\n"
        "- `class_weight=\"balanced\"`: kelas clickbait (3.313 judul) lebih sedikit daripada non-clickbait (5.287), sehingga bobot kelas melindungi *Recall* dan *F1-Score* kelas minoritas.\n"
        "- `sublinear_tf=True`: memakai `1 + log(tf)` agar kata yang berulang dalam judul pendek tidak mendominasi bobot.\n"
        "- `max_iter=1000`: batas iterasi solver agar konvergen pada fitur hybrid berdimensi tinggi."
    ),
)
kode(r'''
fig, ax = plt.subplots(1, 3, figsize=(13, 3.6))

ax[0].plot(hasil_c["param_clf__C"].astype(float), hasil_c["mean_test_f1"], marker="o", label="F1")
ax[0].plot(hasil_c["param_clf__C"].astype(float), hasil_c["mean_test_recall"], marker="s", label="Recall")
ax[0].axvline(1.5, color="gray", ls="--", lw=1, label="Produksi C=1.5")
ax[0].set_title("Kurva C"); ax[0].set_xlabel("C"); ax[0].legend()

cw = hasil_cw.assign(label=hasil_cw["param_clf__class_weight"].astype(str)).set_index("label")
cw[["mean_test_recall", "mean_test_f1"]].plot(kind="bar", ax=ax[1], color=["#c44e52", "#4c72b0"])
ax[1].set_title("class_weight (kelas clickbait)"); ax[1].set_xlabel(""); ax[1].tick_params(axis="x", rotation=0)

hasil_sub.assign(label=hasil_sub["sublinear_tf"].astype(str)).set_index("label")[["mean_test_f1", "mean_test_recall"]].plot(
    kind="bar", ax=ax[2], color=["#4c72b0", "#c44e52"])
ax[2].set_title("sublinear_tf"); ax[2].set_xlabel(""); ax[2].tick_params(axis="x", rotation=0)

fig.suptitle(LABEL_TUNING, fontsize=11)
plt.tight_layout()
plt.show()

lr_resmi = RINGKAS["scenarios"]["all_agree"]["models"]["Logistic Regression"]
print("\nAngka RESMI model produksi (5-Fold CV, all_agree, dari laporan repo):")
print(f"  Accuracy={lr_resmi['accuracy_mean']*100:.2f}%  Precision={lr_resmi['precision_mean']*100:.2f}%  "
      f"Recall={lr_resmi['recall_mean']*100:.2f}%  F1={lr_resmi['f1_mean']*100:.2f}%")
print("Produksi: LogisticRegression(C=1.5, class_weight='balanced', max_iter=1000) + Sublinear Hybrid TF-IDF")
''')

# ---------------------------------------------------------------------------
# BAB 6
# ---------------------------------------------------------------------------
bab("## Bab 6 — Evaluasi Out-of-Fold (OOF), Error Analysis & Uji Temporal 2026")

narasi(
    "Bab 6.1 — Confusion Matrix 5-Fold Out-of-Fold",
    "Memplot heatmap Confusion Matrix OOF dan menghitung ulang metrik dari angkanya.",
    "Out-of-Fold berarti setiap judul diprediksi oleh model yang tidak pernah melihat judul itu saat latihan. Dari 8.600 judul, 5.006 non-clickbait dan 2.883 clickbait ditebak benar, dengan 281 false positive dan 430 false negative. "
    "Kami menghitung ulang metrik dari matriks ini dan hasilnya cocok dengan laporan resmi.",
)
kode(r'''
import seaborn as sns

cm = LAPORAN_BAB4["confusion_matrix"]
matriks = np.array(cm["matrix"])
tn, fp, fn, tp = cm["tn"], cm["fp"], cm["fn"], cm["tp"]
assert (matriks == np.array([[5006, 281], [430, 2883]])).all()

fig, ax = plt.subplots(figsize=(4.8, 3.8))
sns.heatmap(matriks, annot=True, fmt=",d", cmap="Blues", cbar=False, ax=ax,
            xticklabels=["Non-clickbait", "Clickbait"], yticklabels=["Non-clickbait", "Clickbait"])
ax.set_xlabel("Prediksi"); ax.set_ylabel("Aktual")
ax.set_title("Confusion Matrix 5-Fold OOF (all_agree, N=8.600)")
plt.tight_layout()
plt.show()

hitung = {"Accuracy": (tp + tn) / (tp + tn + fp + fn), "Precision": tp / (tp + fp),
          "Recall": tp / (tp + fn)}
hitung["F1-Score"] = 2 * hitung["Precision"] * hitung["Recall"] / (hitung["Precision"] + hitung["Recall"])
hitung["ROC-AUC (laporan)"] = LAPORAN_BAB4["oof_metrics"]["roc_auc"] + 1e-11
display(pd.DataFrame({"nilai (%)": {k: round(v * 100 + 1e-9, 2) for k, v in hitung.items()}}))
print(f"TN={tn:,}  FP={fp:,}  FN={fn:,}  TP={tp:,}")
''')

narasi(
    "Bab 6.2 — Error Analysis: Top 5 False Positive & Top 5 False Negative",
    "Menampilkan lima kesalahan paling ekstrem tiap jenis beserta skor clickbait-nya.",
    "Skor pada tabel ini selalu probabilitas kelas clickbait. Pada false positive skornya sekitar 99 persen artinya model yakin clickbait padahal anotator menilai informatif. "
    "Pada false negative skornya sekitar 1 persen artinya model yakin informatif padahal anotator menilai clickbait. "
    "Kasus ini menunjukkan batas pola leksikal dan subjektivitas label manusia.",
    tambahan=("**Cara membaca skor:** `clickbait_score_pct` = P(kelas *clickbait*). "
              "FP 99% = sangat yakin clickbait, tetapi label asli non-clickbait. FN 1% = hampir yakin non-clickbait, tetapi label asli clickbait."),
)
kode(r'''
def tabel_kesalahan(kunci):
    df = pd.DataFrame(LAPORAN_BAB4[kunci]).head(5)
    df = df[["rank", "title", "actual_label", "predicted_label", "clickbait_score_pct", "trigger_words"]]
    df.columns = ["#", "Judul", "Label asli", "Prediksi", "Skor clickbait (%)", "Trigger words"]
    return df


pd.set_option("display.max_colwidth", 95)
print("TOP 5 FALSE POSITIVE (asli: non-clickbait, diprediksi: clickbait)")
display(tabel_kesalahan("top_15_false_positives"))
print("TOP 5 FALSE NEGATIVE (asli: clickbait, diprediksi: non-clickbait)")
display(tabel_kesalahan("top_15_false_negatives"))
''')

narasi(
    "Bab 6.3 — Uji Temporal 50 Berita Desember 2026 (Preliminary)",
    "Menampilkan hasil uji generalisasi temporal pada 50 judul berita 2026 yang dikumpulkan dari RSS.",
    "Uji ini mengambil 50 judul berita Desember 2026 dari RSS lewat requests dan ElementTree, lalu diprediksi oleh model yang sudah jadi. "
    "Hasilnya akurasi 84 persen dengan Recall lebih rendah dari Precision. Ini preliminary temporal test: pelabelannya masih memerlukan validasi pakar jurnalistik, jadi tidak boleh dibaca sebagai bukti final.",
    tambahan=("> **Catatan akademik:** pelabelan 50 judul dilakukan oleh tim dan **belum divalidasi pakar jurnalistik**. "
              "Data ini hanya dibaca untuk ditampilkan; tidak dipakai untuk tuning atau pelatihan apa pun."),
)
kode(r'''
TEMPORAL = json.loads((ROOT / "ml/artifacts/bab4_temporal_2026_report.json").read_text(encoding="utf-8"))
m = TEMPORAL["metrics"]
cmt = TEMPORAL["confusion_matrix"]
print(f"Sampel: {TEMPORAL['total_samples']} judul (clickbait={TEMPORAL['clickbait_samples']}, "
      f"non-clickbait={TEMPORAL['non_clickbait_samples']})")
display(pd.DataFrame({"nilai (%)": {k.capitalize(): round(v * 100, 2) for k, v in m.items()}}))
print(f"Confusion matrix: TN={cmt['tn']} FP={cmt['fp']} FN={cmt['fn']} TP={cmt['tp']}")
print(f"Latensi inferensi: rata-rata {TEMPORAL['latency_ms']['mean_ms']} ms, P95 {TEMPORAL['latency_ms']['p95_ms']} ms")

salah = pd.DataFrame(TEMPORAL["misclassified_samples"])[["title", "actual_label", "predicted_label", "clickbait_score"]]
salah.columns = ["Judul", "Label (tim)", "Prediksi", "Skor clickbait (%)"]
print(f"\n{TEMPORAL['misclassified_count']} judul salah prediksi:")
display(salah)
print("CATATAN: ini preliminary temporal test; pelabelan memerlukan validasi pakar jurnalistik.")
''')

# ---------------------------------------------------------------------------
# BAB 7
# ---------------------------------------------------------------------------
bab("## Bab 7 — Inferensi, Pattern Memory, Cosine Similarity & Benchmark Big-O")

narasi(
    "Bab 7.1 — Demo Live `predict_title`, Cosine Similarity & Pattern Memory",
    "Memanggil fungsi asli `ml.predictor.predict_title` untuk judul clickbait vs informatif, termasuk kemiripan judul-isi dan kecocokan Pattern Memory.",
    "Ini fungsi yang sama yang dipanggil backend. Judul clickbait mendapat skor tinggi dan kecocokan besar dengan Pattern Memory, yaitu 3.313 vektor pola clickbait dari data latih. "
    "Cosine Similarity judul terhadap isi artikel mengukur apakah judul sesuai isinya. Isi yang relevan menghasilkan nilai jauh lebih tinggi daripada isi yang tidak berhubungan.",
)
kode(r'''
if not ARTEFAK_SIAP:
    print(PESAN_TANPA_ARTEFAK)
else:
    ISI_RELEVAN = ("Bank Indonesia menetapkan suku bunga acuan 6 persen dalam rapat dewan gubernur "
                   "untuk menjaga stabilitas rupiah dan inflasi.")
    ISI_TAK_RELEVAN = ("Resep nasi goreng kampung memakai bumbu bawang putih, cabai, dan kecap manis "
                       "yang cocok untuk sarapan keluarga.")
    kasus = [("Clickbait", JUDUL_SENSASIONAL, None),
             ("Informatif + isi relevan", JUDUL_INFORMATIF, ISI_RELEVAN),
             ("Informatif + isi TIDAK relevan", JUDUL_INFORMATIF, ISI_TAK_RELEVAN)]
    baris = []
    for nama, judul, isi in kasus:
        h = predict_title(judul, isi)
        baris.append({"Kasus": nama, "Label": h["label"], "Skor clickbait (%)": h["clickbait_score"],
                      "Risiko": h["risk_category"], "Trigger": ", ".join(h["trigger_words"]) or "-",
                      "Pattern similarity": h["pattern_similarity"], "Body similarity": h["body_similarity"],
                      "Latensi (ms)": h["inference_time_ms"]})
    display(pd.DataFrame(baris))
    print("Jumlah vektor Pattern Memory (resmi):", RINGKAS["pattern_memory_count"])
''')

narasi(
    "Bab 7.2 — Mini Benchmark `predict_title` vs `predict_batch` & Big-O",
    "Mengukur selisih waktu pemrosesan sekuensial vs vektorisasi pada 100 judul, lalu membandingkannya dengan `reports/benchmark_latency.json`.",
    "Memproses 100 judul satu per satu jauh lebih lambat daripada satu kali panggilan batch yang tervektorisasi. Di laptop kami, laporan resmi mencatat speedup 19,41 kali pada N sama dengan 100. "
    "Kompleksitasnya linear terhadap panjang teks O(m) untuk preprocessing, O(s) untuk classifier, dan O(k kali s) untuk pencocokan Pattern Memory dengan k sama dengan 3.313 pola.",
    tambahan=("Angka Colab pasti berbeda dari laptop; yang penting adalah polanya: batch selalu lebih cepat. "
              "Judul benchmark dibangkitkan dari data sintetis, bukan dari data uji."),
)
kode(r'''
import time

LAPORAN_BENCH = json.loads((ROOT / "reports/benchmark_latency.json").read_text(encoding="utf-8"))
skala = pd.DataFrame(LAPORAN_BENCH["predict_batch_scalability"])
tabel_bench = skala[["batch_size", "mean_ms", "sequential_mean_ms", "cost_per_title_ms", "vectorization_speedup"]]
tabel_bench.columns = ["N judul", "batch (ms)", "sekuensial (ms)", "biaya/judul (ms)", "speedup (x)"]
print("Laporan resmi reports/benchmark_latency.json:")
display(tabel_bench)
print("Speedup resmi N=100:", float(skala.loc[skala.batch_size == 100, "vectorization_speedup"].iloc[0]), "x")
print("Kompleksitas:", json.dumps(LAPORAN_BENCH["complexity_reference"], ensure_ascii=False, indent=2))

if not ARTEFAK_SIAP:
    print(PESAN_TANPA_ARTEFAK)
else:
    unik = list(dict.fromkeys(buat_korpus_sintetis(400, seed=99)[0]))[:100]
    predict_batch(unik[:5])
    t0 = time.perf_counter()
    for j in unik:
        predict_title(j)
    waktu_seq = (time.perf_counter() - t0) * 1000
    t0 = time.perf_counter()
    predict_batch(unik)
    waktu_batch = (time.perf_counter() - t0) * 1000
    print(f"\nBenchmark live ({len(unik)} judul sintetis, lingkungan ini): sekuensial={waktu_seq:.1f} ms | "
          f"batch={waktu_batch:.1f} ms | speedup={waktu_seq / waktu_batch:.2f}x")

    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    ax.plot(skala["batch_size"], skala["sequential_mean_ms"], marker="o", label="Sekuensial (resmi)", color="#c44e52")
    ax.plot(skala["batch_size"], skala["mean_ms"], marker="s", label="Batch (resmi)", color="#4c72b0")
    ax.set_xlabel("N judul"); ax.set_ylabel("Waktu (ms)"); ax.legend()
    ax.set_title("Skalabilitas predict_title vs predict_batch")
    plt.tight_layout()
    plt.show()
''')

# ---------------------------------------------------------------------------
# BAB 8
# ---------------------------------------------------------------------------
bab("## Bab 8 — Software Testing: Live `pytest` & Simulasi FastAPI (`TestClient`)")

narasi(
    "Bab 8.1 — Eksekusi Live Unit Test `pytest -v`",
    "Menjalankan seluruh unit test di dalam Colab dengan database SQLite sementara agar `data/indoclickbait.db` asli tidak tersentuh.",
    "Kami menjalankan pytest secara langsung di depan Anda. Tes mencakup kontrak API, validasi input, keamanan Anti-SSRF, CORS dinamis, SPA fallback, proteksi path traversal, dan respons 403 FEATURE_DISABLED. "
    "Database diarahkan ke file sementara lewat variabel lingkungan, jadi data asli aman. Hasil yang diharapkan: semua tes lulus.",
    tambahan=("**Catatan kesiapan:** tes tidak membutuhkan `clickid_ready.csv` maupun `frontend/dist/` "
              "(folder dist dibuat sementara oleh tes itu sendiri dan dataset memakai fallback). "
              "Yang dibutuhkan hanya model `.joblib`; bila belum ada, sel ini hanya menjalankan `tests/test_preprocessing.py`."),
)
kode(r'''
import tempfile
import xml.etree.ElementTree as ET

DB_SEMENTARA = Path(tempfile.mkdtemp(prefix="icg_demo_")) / "uji_pytest.db"
os.environ["INDOCLICKBAIT_DB_PATH"] = str(DB_SEMENTARA)
os.environ["REQUIRE_API_KEY"] = "false"
DB_ASLI = ROOT / "data" / "indoclickbait.db"
stat_awal = (DB_ASLI.stat().st_size, DB_ASLI.stat().st_mtime) if DB_ASLI.exists() else None

TARGET_TES = "tests" if ARTEFAK_SIAP else "tests/test_preprocessing.py"
LAPORAN_JUNIT = str(Path(tempfile.gettempdir()) / "icg_pytest_junit.xml")
if not ARTEFAK_SIAP:
    print("[INFO] Model .joblib belum ada; hanya menjalankan", TARGET_TES)

!python -m pytest -v {TARGET_TES} -p no:cacheprovider --tb=short --junitxml={LAPORAN_JUNIT}

suite = ET.parse(LAPORAN_JUNIT).getroot()
suite = suite if suite.tag == "testsuite" else suite[0]
total, gagal, galat, lewat = (int(suite.get(k)) for k in ["tests", "failures", "errors", "skipped"])
print(f"\nRINGKASAN: {total - gagal - galat - lewat} lulus dari {total} tes | gagal={gagal} error={galat} dilewati={lewat}")
print("STATUS:", "SEMUA LULUS (100%)" if gagal == galat == lewat == 0 else "ADA YANG GAGAL - periksa log di atas")
stat_akhir = (DB_ASLI.stat().st_size, DB_ASLI.stat().st_mtime) if DB_ASLI.exists() else None
print("Database asli data/indoclickbait.db tidak berubah:", stat_awal == stat_akhir)
''')

narasi(
    "Bab 8.2 — Simulasi API Web dengan `TestClient` (Jembatan ke React)",
    "Memanggil `GET /health`, `POST /predict`, dan `POST /feedback` pada aplikasi FastAPI asli dan mencetak JSON respons aslinya.",
    "Ini bukti bahwa model terhubung ke API yang dipakai antarmuka React dan Cloudflare Tunnel. Health menunjukkan model dan database siap, predict mengembalikan skor clickbait, dan feedback menyimpan koreksi. "
    "Penting: endpoint feedback hanya mencatat audit log untuk kurasi ahli, bukan melatih ulang model secara otomatis. Model hanya berubah lewat proses pelatihan terkontrol.",
    tambahan=("> **Penegasan:** `POST /api/v1/feedback` = *audit log* kurasi ahli di SQLite. "
              "**Tidak ada auto-retraining**; tidak ada berkas model yang diubah oleh endpoint ini.\n\n"
              "**Urutan penting:** `INDOCLICKBAIT_DB_PATH` diarahkan ke file sementara **sebelum** `backend.main` diimpor."),
)
kode(r'''
if not ARTEFAK_SIAP:
    print(PESAN_TANPA_ARTEFAK)
else:
    DB_DEMO_API = Path(tempfile.mkdtemp(prefix="icg_api_")) / "demo_api.db"
    os.environ["INDOCLICKBAIT_DB_PATH"] = str(DB_DEMO_API)   # WAJIB sebelum import backend.main
    os.environ["REQUIRE_API_KEY"] = "false"

    from fastapi.testclient import TestClient

    from backend.main import app

    def cetak(judul, resp):
        print(f"\n=== {judul} -> HTTP {resp.status_code}")
        print(json.dumps(resp.json(), indent=2, ensure_ascii=False))

    with TestClient(app) as klien:
        cetak("GET /api/v1/health", klien.get("/api/v1/health"))
        r_pred = klien.post("/api/v1/predict", json={"title": JUDUL_SENSASIONAL})
        cetak("POST /api/v1/predict", r_pred)
        data_pred = r_pred.json()
        id_analisis = data_pred.get("id") or data_pred.get("analysis_id")
        cetak("POST /api/v1/feedback (audit log kurasi, bukan retraining)", klien.post(
            "/api/v1/feedback",
            json={"title": JUDUL_SENSASIONAL, "predicted": data_pred.get("label", "clickbait"),
                  "actual": "clickbait", "analysis_id": id_analisis,
                  "notes": "Konfirmasi kurasi ahli pada demo presentasi"},
            headers={"Idempotency-Key": "demo-presentasi-001"}))
    print("\nDatabase demo terisolasi:", DB_DEMO_API, "| ada:", DB_DEMO_API.exists())
''')

# ---------------------------------------------------------------------------
# BAB 9
# ---------------------------------------------------------------------------
bab("## Bab 9 — Panduan Pembagian Peran Presentasi & Bank Jawaban Cepat")

narasi(
    "Bab 9.1 — Pembagian Peran Presentasi Bab 1–8",
    "Membagi bab ke 3–4 anggota tim agar setiap orang tahu bagian yang dijalankan dan dibacakan.",
    "Setiap anggota menjalankan sel bab bagiannya, lalu membacakan Poin Penjelasan di atas sel itu. Anggota berikutnya tidak perlu menjalankan ulang bab sebelumnya. "
    "Untuk tim tiga orang, gunakan kolom 3 anggota. Satu orang sebaiknya bertugas menyalakan runtime dan menjalankan Bab 1 sebelum presentasi dimulai.",
)
kode(r'''
peran = pd.DataFrame([
    {"Bab": "1. Setup & cek artefak", "4 anggota": "Anggota A", "3 anggota": "Anggota A", "Durasi": "~1 menit"},
    {"Bab": "2. Dataset CLICK-ID & kategori", "4 anggota": "Anggota A", "3 anggota": "Anggota A", "Durasi": "~1 menit"},
    {"Bab": "3. Preprocessing live", "4 anggota": "Anggota B", "3 anggota": "Anggota A", "Durasi": "~2 menit"},
    {"Bab": "4. Training & 3 algoritma", "4 anggota": "Anggota B", "3 anggota": "Anggota B", "Durasi": "~2 menit"},
    {"Bab": "5. Hyperparameter tuning", "4 anggota": "Anggota C", "3 anggota": "Anggota B", "Durasi": "~2 menit"},
    {"Bab": "6. Evaluasi OOF & uji temporal", "4 anggota": "Anggota C", "3 anggota": "Anggota B", "Durasi": "~2 menit"},
    {"Bab": "7. Inferensi, similarity, benchmark", "4 anggota": "Anggota D", "3 anggota": "Anggota C", "Durasi": "~2 menit"},
    {"Bab": "8. pytest & FastAPI TestClient", "4 anggota": "Anggota D", "3 anggota": "Anggota C", "Durasi": "~2 menit"},
    {"Bab": "9. Tanya jawab", "4 anggota": "Semua", "3 anggota": "Semua", "Durasi": "sesuai sesi"},
])
display(peran)
''')

bab("""
### Bab 9.2 — Bank Jawaban Cepat untuk 4 Pertanyaan Kritis Dosen

> **Poin Penjelasan untuk Presenter:** Jawaban di bawah ini singkat dan jujur, jadi bacakan apa adanya. Bila dosen meminta detail, arahkan ke bab yang bersangkutan. Jangan menambah klaim di luar yang tertulis di sini.

**1. Dari mana rumus yang dipakai?**
Semua rumus adalah rumus standar yang diimplementasikan di scikit-learn, bukan rumus karangan kami.
TF-IDF sublinear memakai bobot $(1+\\log tf)\\times idf$ lalu dinormalkan L2. Cosine Similarity adalah $\\cos(a,b)=\\dfrac{a\\cdot b}{\\|a\\|\\,\\|b\\|}$.
Logistic Regression memakai fungsi sigmoid $P(y=1)=\\dfrac{1}{1+e^{-z}}$ dengan log-loss sebagai fungsi kerugian. Kontribusi kami ada pada pemilihan fitur, rancangan pipeline, dan evaluasinya.

**2. Siapa yang menganotasi data? Apakah divalidasi ahli?**
Label berasal dari dataset sekunder CLICK-ID (William & Sari, 2020), yang dianotasi manusia, dengan subset `all_agree` berisi judul yang disepakati tiga anotator.
Kami tidak melabeli ulang data latih. Untuk 50 berita 2026 pelabelan dilakukan tim dan **belum divalidasi pakar jurnalistik**, sehingga hasilnya kami sebut *preliminary temporal test*.
Endpoint feedback hanya audit log kurasi ahli dan tidak melatih ulang model.

**3. Mengapa pada Error Analysis ada skor 99% dan 1%?**
Skor adalah probabilitas kelas *clickbait*. False positive 99% berarti model sangat yakin clickbait padahal label anotator non-clickbait. False negative 1% berarti model nyaris yakin informatif padahal label anotator clickbait.
Itu menunjukkan batas pendekatan berbasis pola kata dan adanya subjektivitas label manusia, bukan bug perhitungan. Karena itu kami melaporkan error ini terbuka.

**4. Mengapa akurasi model produksi (91,73%) berbeda dari yang terlihat di Live Epoch (sekitar 80%)?**
Keduanya mengukur hal berbeda. Model produksi: Logistic Regression, dataset `all_agree` (8.600 judul konsensus), evaluasi 5-Fold Out-of-Fold. Monitor epoch: `SGDClassifier`, dataset `full_main` (14.966 judul, termasuk judul yang anotatornya tidak sepakat), evaluasi satu kali split 80/20.
Dataset yang lebih berderau dan protokol yang berbeda menghasilkan angka berbeda; keduanya tidak boleh dibandingkan langsung.
""")


# ---------------------------------------------------------------------------
# VALIDASI & TULIS
# ---------------------------------------------------------------------------
def periksa_sintaks(sel) -> None:
    baris = [b for b in sel.source.splitlines() if not b.lstrip().startswith(("!", "%"))]
    ast.parse("\n".join(baris))


def periksa_struktur() -> None:
    sebelumnya = None
    for indeks, sel in enumerate(CELLS):
        if sel.cell_type == "code":
            if sebelumnya != "markdown":
                raise ValueError(f"Sel kode #{indeks} tidak didahului sel Markdown")
            periksa_sintaks(sel)
        sebelumnya = sel.cell_type


def main() -> None:
    periksa_struktur()
    notebook = new_notebook(cells=CELLS, metadata={
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python"},
        "colab": {"provenance": [], "name": OUTPUT_PATH.name},
    })
    nbformat.validate(notebook)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    nbformat.write(notebook, OUTPUT_PATH)
    jumlah_kode = sum(1 for s in CELLS if s.cell_type == "code")
    print(f"Notebook ditulis: {OUTPUT_PATH} ({len(CELLS)} sel, {jumlah_kode} sel kode)")


if __name__ == "__main__":
    main()
