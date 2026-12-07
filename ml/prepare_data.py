import re
from pathlib import Path
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[1]
BASE_RAW = ROOT_DIR / "data/raw/CLICK-ID A Novel Dataset for Indonesian Clickbait Headlines"
ANNOTATED_DIR = BASE_RAW / "annotated/csv"
RAW_DIR = BASE_RAW / "raw/csv"
OUTPUT_PATH = ROOT_DIR / "data/processed/clickid_ready.csv"

TEKNOLOGI_CATS = {"tekno", "techno", "teknologi", "sains"}
TEKNOLOGI_SUBS = {
    "sains", "science", "gadget", "telco", "telko", "elektronik",
    "trendtek", "tech news", "internet", "apps", "apps & os",
    "startup", "games", "game", "ulik review",
}

OLAHRAGA_CATS = {"bola", "sepak bola", "sport", "sports", "olahraga", "super skor"}
OLAHRAGA_SUBS = {
    "bola", "olahraga", "sports", "motogp", "motosport",
    "all sports", "tinju", "netting", "f1 & a1", "sport lain",
}

EKONOMI_CATS = {
    "ekonomi", "economy", "bisnis", "ekbis", "money",
    "properti", "beacukai", "bea cukai", "pertamina",
}
EKONOMI_SUBS = {
    "ekonomi", "bisnis", "sektor riil", "makro", "bursa finansial",
    "saham", "saham dan valas", "fiskal & moneter", "bank",
    "property", "energi & tambang",
}

HIBURAN_CATS = {
    "selebriti", "seleb", "celebrity", "showbiz", "entertainment",
    "news & entertainment", "hiburan", "musik", "film",
    "film indonesia", "film internasional", "sinetron",
    "korea", "hollywood", "tv", "televisi",
    "lifestyle", "beauty", "cantik", "gaya", "leisure",
}
HIBURAN_SUBS = {
    "seleb", "selebritis", "hot gossip", "musik", "music", "film",
    "berita film", "cinefilm", "tv scoop", "k-pop", "hollywood",
    "blink-blink", "red carpet", "lifestyle", "beauty", "fashion", "gaya hidup",
}

POLITIK_CATS = {"politik", "mpr ri", "dpr ri", "dpd ri", "kilas kementerian"}
POLITIK_SUBS = {"politik", "hukum", "hankam", "zona mpr ri", "cpns", "info kementan"}


def map_kategori(category: object, sub_category: object) -> str:
    cat = category.strip().lower() if isinstance(category, str) else ""
    sub = sub_category.strip().lower() if isinstance(sub_category, str) else ""

    if cat in TEKNOLOGI_CATS or sub in TEKNOLOGI_SUBS:
        return "Teknologi & Sains"
    if cat in OLAHRAGA_CATS or (cat != "otomotif" and sub in OLAHRAGA_SUBS):
        return "Olahraga"
    if cat in EKONOMI_CATS or sub in EKONOMI_SUBS:
        return "Ekonomi & Bisnis"
    if cat in HIBURAN_CATS or sub in HIBURAN_SUBS:
        return "Hiburan & Selebritas"
    if (
        cat in POLITIK_CATS
        or sub in POLITIK_SUBS
        or (cat == "nasional" and sub in {"", "-", "nasional"})
        or (cat == "news" and sub == "nasional")
    ):
        return "Politik & Pemerintahan"
    return "Lainnya"


def load_csv_folder(folder: Path) -> pd.DataFrame:
    frames = []
    for path in sorted(folder.glob("*.csv")):
        df = pd.read_csv(path)
        portal = re.sub(r"^anno+t?ated_", "", path.stem)
        if "source" not in df.columns:
            df["source"] = portal
        else:
            df["source"] = df["source"].fillna(portal)
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def prepare_data() -> pd.DataFrame:
    ann = load_csv_folder(ANNOTATED_DIR)
    ann = ann.dropna(subset=["title", "label"]).copy()
    ann["title"] = ann["title"].astype(str).str.strip()
    ann = ann[ann["title"] != ""].drop_duplicates(subset=["title"])

    raw = load_csv_folder(RAW_DIR)
    raw = raw.dropna(subset=["title"]).copy()
    raw["title"] = raw["title"].astype(str).str.strip()
    raw = raw[(raw["title"] != "") & ~((raw["title"] == "title") & (raw["source"] == "source"))]
    raw = raw.drop_duplicates(subset=["title"])

    raw_cols = ["title", "source", "category", "sub-category", "content", "url"]
    merged = ann.merge(raw[raw_cols], on="title", how="left", suffixes=("_portal", ""))
    merged["source"] = merged["source"].fillna(merged["source_portal"])
    merged["kategori_5"] = [
        map_kategori(c, s) for c, s in zip(merged["category"], merged["sub-category"])
    ]

    final_cols = [
        "title", "label", "label_score", "source",
        "category", "sub-category", "kategori_5", "content", "url",
    ]
    result = merged[final_cols].reset_index(drop=True)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(OUTPUT_PATH, index=False, encoding="utf-8")
    return result


if __name__ == "__main__":
    df_ready = prepare_data()
    print(f"File tersimpan: {OUTPUT_PATH} ({len(df_ready):,} baris)")
    print(f"Judul cocok dengan metadata raw: {df_ready['content'].notna().sum():,} baris\n")
    dist = pd.crosstab(df_ready["kategori_5"], df_ready["label"], margins=True, margins_name="Total")
    print("Distribusi kategori_5 vs label:")
    print(dist.to_string())
