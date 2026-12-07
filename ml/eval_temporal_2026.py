import argparse
import html
import json
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from bs4 import BeautifulSoup
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

from ml.predictor import predict_title

ROOT_DIR = Path(__file__).resolve().parents[1]
DEFAULT_CSV_PATH = ROOT_DIR / "data/external/uji_berita_2026.csv"
DEFAULT_REPORT_PATH = ROOT_DIR / "ml/artifacts/bab4_temporal_2026_report.json"

# Disusun selang-seling lintas 5 kategori SPEC.md agar pengambilan round-robin seimbang
RSS_FEEDS: list[tuple[str, str, str]] = [
    ("CNN Indonesia", "Politik & Pemerintahan", "https://www.cnnindonesia.com/nasional/rss"),
    ("CNBC Indonesia", "Ekonomi & Bisnis", "https://www.cnbcindonesia.com/market/rss"),
    ("CNN Indonesia", "Olahraga", "https://www.cnnindonesia.com/olahraga/rss"),
    ("CNN Indonesia", "Teknologi & Sains", "https://www.cnnindonesia.com/teknologi/rss"),
    ("Detik Hot", "Hiburan & Selebritas", "https://hot.detik.com/rss"),
    ("Antara News", "Politik & Pemerintahan", "https://www.antaranews.com/rss/politik.xml"),
    ("CNN Indonesia", "Ekonomi & Bisnis", "https://www.cnnindonesia.com/ekonomi/rss"),
    ("Detik Sport", "Olahraga", "https://sport.detik.com/rss"),
    ("CNBC Indonesia", "Teknologi & Sains", "https://www.cnbcindonesia.com/tech/rss"),
    ("CNN Indonesia", "Hiburan & Selebritas", "https://www.cnnindonesia.com/hiburan/rss"),
    ("Tempo", "Politik & Pemerintahan", "https://rss.tempo.co/nasional"),
    ("Antara News", "Ekonomi & Bisnis", "https://www.antaranews.com/rss/ekonomi.xml"),
    ("Antara News", "Olahraga", "https://www.antaranews.com/rss/olahraga.xml"),
    ("Detik Inet", "Teknologi & Sains", "https://inet.detik.com/rss"),
    ("CNBC Indonesia", "Hiburan & Selebritas", "https://www.cnbcindonesia.com/lifestyle/rss"),
    ("Sindonews", "Politik & Pemerintahan", "https://nasional.sindonews.com/rss"),
    ("Tempo", "Ekonomi & Bisnis", "https://rss.tempo.co/bisnis"),
    ("Tempo", "Olahraga", "https://rss.tempo.co/bola"),
    ("Antara News", "Teknologi & Sains", "https://www.antaranews.com/rss/tekno.xml"),
    ("Suara Entertainment", "Hiburan & Selebritas", "https://www.suara.com/rss/entertainment"),
    ("Republika", "Politik & Pemerintahan", "https://www.republika.co.id/rss"),
    ("Sindonews", "Ekonomi & Bisnis", "https://ekbis.sindonews.com/rss"),
    ("Okezone Bola", "Olahraga", "https://sindikasi.okezone.com/index.php/rss/2/RSS2.0"),
    ("Okezone Techno", "Teknologi & Sains", "https://sindikasi.okezone.com/index.php/rss/16/RSS2.0"),
    ("Okezone Celebrity", "Hiburan & Selebritas", "https://sindikasi.okezone.com/index.php/rss/13/RSS2.0"),
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/rss+xml, application/xml, text/xml;q=0.9, */*;q=0.8",
}

POSITIVE_LABELS = {"clickbait", "1", "1.0", "cb", "ya", "true"}
NEGATIVE_LABELS = {"non-clickbait", "non_clickbait", "non clickbait", "informatif", "0", "0.0", "ncb", "tidak", "false"}


def _clean_headline(raw: str) -> str:
    unescaped = html.unescape(html.unescape(raw or ""))
    unescaped = re.sub(r"(?:&?amp;)?nbsp;", " ", unescaped, flags=re.IGNORECASE)
    no_tags = re.sub(r"<[^>]+>", " ", unescaped)
    return re.sub(r"\s+", " ", no_tags).strip()


def _parse_rss_bytes(content: bytes) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    try:
        root = ET.fromstring(content)
        for elem in root.iter():
            tag = elem.tag.split("}")[-1].lower()
            if tag not in {"item", "entry"}:
                continue
            title, link, pub_date = "", "", ""
            for child in elem:
                ctag = child.tag.split("}")[-1].lower()
                text_val = (child.text or "").strip()
                if ctag == "title" and not title:
                    title = _clean_headline(text_val)
                elif ctag == "link" and not link:
                    link = text_val or child.attrib.get("href", "").strip()
                elif ctag in {"pubdate", "published", "updated"} and not pub_date:
                    pub_date = text_val
            if title:
                items.append({"title": title, "url": link, "published_at": pub_date})
        if items:
            return items
    except ET.ParseError:
        pass

    soup = BeautifulSoup(content.decode("utf-8", errors="replace"), "html.parser")
    for node in soup.find_all(["item", "entry"]):
        title_el = node.find("title")
        link_el = node.find("link")
        pub_el = node.find(["pubdate", "published", "updated"])
        title = _clean_headline(title_el.get_text(" ", strip=True)) if title_el else ""
        link = ""
        if link_el:
            link = (link_el.get_text(strip=True) or link_el.next_sibling or "")
            if not isinstance(link, str) or not link.strip().startswith("http"):
                link = str(link_el.get("href") or "").strip()
            else:
                link = link.strip()
        pub_date = pub_el.get_text(" ", strip=True) if pub_el else ""
        if title:
            items.append({"title": title, "url": link, "published_at": pub_date})
    return items


def collect_rss_headlines(output_path: Path = DEFAULT_CSV_PATH, limit: int = 50) -> pd.DataFrame:
    feed_buckets: list[tuple[str, str, list[dict[str, str]]]] = []
    session = requests.Session()
    session.headers.update(HEADERS)

    print(f"Menarik berita terbaru dari {len(RSS_FEEDS)} kanal RSS portal Indonesia...")
    for source, category, url in RSS_FEEDS:
        try:
            resp = session.get(url, timeout=10)
            resp.raise_for_status()
            parsed = _parse_rss_bytes(resp.content)
            if parsed:
                feed_buckets.append((source, category, parsed))
                print(f"  [OK]   {source:<20} | {category:<23} -> {len(parsed):2d} judul")
            else:
                print(f"  [SKIP] {source:<20} | {category:<23} -> RSS kosong")
        except requests.RequestException as exc:
            print(f"  [WARN] {source:<20} | {category:<23} -> gagal ({type(exc).__name__})")

    if not feed_buckets:
        raise RuntimeError("Gagal mengambil berita dari seluruh kanal RSS. Periksa koneksi internet.")

    collected: list[dict] = []
    seen_titles: set[str] = set()
    round_idx = 0

    while len(collected) < limit:
        added_in_round = False
        for source, category, entries in feed_buckets:
            if round_idx >= len(entries):
                continue
            item = entries[round_idx]
            norm_key = item["title"].lower()
            if len(item["title"]) < 10 or norm_key in seen_titles:
                continue
            seen_titles.add(norm_key)
            collected.append({
                "id": len(collected) + 1,
                "source": source,
                "category": category,
                "published_at": item["published_at"],
                "title": item["title"],
                "url": item["url"],
                "actual_label": "",
            })
            added_in_round = True
            if len(collected) >= limit:
                break
        if not added_in_round:
            break
        round_idx += 1

    df = pd.DataFrame(collected)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False, encoding="utf-8")

    print(f"\nBerhasil menyimpan {len(df)} judul berita terbaru ke: {output_path}")
    print("\nDistribusi per Kategori:")
    print(df["category"].value_counts().to_string())
    print("\nDistribusi per Portal:")
    print(df["source"].value_counts().to_string())
    print("\nLangkah selanjutnya: isi kolom 'actual_label' (clickbait / non-clickbait) lalu jalankan --evaluate.")
    return df


def _parse_label(val: object) -> int | None:
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return None
    cleaned = str(val).strip().lower()
    if cleaned in POSITIVE_LABELS:
        return 1
    if cleaned in NEGATIVE_LABELS:
        return 0
    return None


def evaluate_temporal_dataset(
    csv_path: Path = DEFAULT_CSV_PATH,
    report_path: Path = DEFAULT_REPORT_PATH,
) -> dict:
    if not csv_path.exists():
        raise FileNotFoundError(f"File dataset belum ditemukan: {csv_path}. Jalankan --collect terlebih dahulu.")

    df = pd.read_csv(csv_path)
    if "title" not in df.columns or "actual_label" not in df.columns:
        raise ValueError("CSV wajib memiliki kolom 'title' dan 'actual_label'.")

    parsed_labels = [_parse_label(v) for v in df["actual_label"]]
    missing_rows = [int(i) + 1 for i, lbl in enumerate(parsed_labels) if lbl is None]
    if missing_rows:
        preview = ", ".join(map(str, missing_rows[:10]))
        suffix = "..." if len(missing_rows) > 10 else ""
        raise ValueError(
            f"Terdapat {len(missing_rows)} baris dengan 'actual_label' kosong/tidak valid "
            f"(baris ke: {preview}{suffix}). Isi dengan 'clickbait' atau 'non-clickbait' (atau 1 / 0) sebelum --evaluate."
        )

    y_true = np.asarray(parsed_labels, dtype=int)
    titles = df["title"].astype(str).tolist()

    # Warm-up satu kali agar pemuatan artefak disk tidak mendistorsi latency judul pertama
    predict_title("Pemanasan awal pipeline deteksi clickbait bahasa Indonesia")

    predictions: list[dict] = []
    y_pred_list: list[int] = []
    latencies_ms: list[float] = []

    for idx, row in df.iterrows():
        title = str(row["title"])
        pred_out = predict_title(title)
        pred_int = 1 if pred_out["label"] == "clickbait" else 0
        actual_int = int(y_true[int(idx)])

        y_pred_list.append(pred_int)
        latencies_ms.append(float(pred_out["inference_time_ms"]))
        predictions.append({
            "id": int(row["id"]) if "id" in df.columns and pd.notna(row["id"]) else int(idx) + 1,
            "source": str(row["source"]) if "source" in df.columns and pd.notna(row["source"]) else "",
            "category": str(row["category"]) if "category" in df.columns and pd.notna(row["category"]) else "",
            "title": title,
            "actual_label": "clickbait" if actual_int == 1 else "non-clickbait",
            "predicted_label": pred_out["label"],
            "clickbait_score": pred_out["clickbait_score"],
            "risk_category": pred_out["risk_category"],
            "trigger_words": pred_out["trigger_words"],
            "pattern_similarity": pred_out["pattern_similarity"],
            "inference_time_ms": pred_out["inference_time_ms"],
            "is_correct": actual_int == pred_int,
        })

    y_pred = np.asarray(y_pred_list, dtype=int)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = (int(v) for v in cm.ravel())
    lat_arr = np.asarray(latencies_ms, dtype=np.float64)

    metrics = {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 6),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 6),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 6),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 6),
    }
    latency_stats = {
        "mean_ms": round(float(np.mean(lat_arr)), 2),
        "median_ms": round(float(np.median(lat_arr)), 2),
        "p95_ms": round(float(np.percentile(lat_arr, 95)), 2),
        "max_ms": round(float(np.max(lat_arr)), 2),
        "target_under_500ms_met": bool(np.all(lat_arr < 500.0)),
    }

    misclassified = [item for item in predictions if not item["is_correct"]]

    report = {
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_path": str(csv_path.relative_to(ROOT_DIR).as_posix()) if csv_path.is_relative_to(ROOT_DIR) else str(csv_path),
        "total_samples": len(titles),
        "clickbait_samples": int(y_true.sum()),
        "non_clickbait_samples": int((y_true == 0).sum()),
        "metrics": metrics,
        "confusion_matrix": {
            "labels": ["non-clickbait", "clickbait"],
            "matrix": [[tn, fp], [fn, tp]],
            "tn": tn,
            "fp": fp,
            "fn": fn,
            "tp": tp,
        },
        "latency_ms": latency_stats,
        "misclassified_count": len(misclassified),
        "misclassified_samples": misclassified,
        "predictions": predictions,
    }

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Evaluasi Lintas Waktu 2026 ({len(titles)} judul):")
    print(
        f"  Accuracy : {metrics['accuracy']*100:.2f}% | "
        f"Precision: {metrics['precision']*100:.2f}% | "
        f"Recall   : {metrics['recall']*100:.2f}% | "
        f"F1-Score : {metrics['f1']*100:.2f}%"
    )
    print(f"  Confusion Matrix -> TN={tn} | FP={fp} | FN={fn} | TP={tp}")
    print(
        f"  Latency Inferensi -> Rata-rata={latency_stats['mean_ms']:.2f} ms | "
        f"Median={latency_stats['median_ms']:.2f} ms | Maks={latency_stats['max_ms']:.2f} ms "
        f"(< 500 ms: {latency_stats['target_under_500ms_met']})"
    )
    print(f"Laporan disimpan ke: {report_path}")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Koleksi & Evaluasi Berita Lintas Waktu 2026 (IndoClickbait Guard)")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--collect", action="store_true", help="Tarik judul berita terbaru dari RSS portal Indonesia")
    group.add_argument("--evaluate", action="store_true", help="Evaluasi hasil anotasi uji_berita_2026.csv")
    parser.add_argument("--limit", type=int, default=50, help="Jumlah judul yang ditarik pada mode --collect (default: 50)")
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV_PATH, help="Lokasi file CSV uji berita 2026")
    parser.add_argument("--out", type=Path, default=DEFAULT_REPORT_PATH, help="Lokasi file JSON laporan evaluasi")

    args = parser.parse_args()
    try:
        if args.collect:
            collect_rss_headlines(output_path=args.csv, limit=args.limit)
        elif args.evaluate:
            evaluate_temporal_dataset(csv_path=args.csv, report_path=args.out)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
