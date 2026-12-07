import html
import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold

from ml.preprocessing import find_trigger_words, preprocess_text
from ml.train import ALL_AGREE_PATH, ARTIFACTS_DIR, MODEL_PATH, load_clean_titles_labels

SVG_OUTPUT_PATH = ARTIFACTS_DIR / "bab4_confusion_matrix.svg"
CSV_OUTPUT_PATH = ARTIFACTS_DIR / "bab4_misclassified_samples.csv"
JSON_OUTPUT_PATH = ARTIFACTS_DIR / "bab4_evaluation_report.json"


def _fmt_id_int(value: int) -> str:
    return f"{value:,}".replace(",", ".")


def _fmt_id_pct(ratio: float) -> str:
    return f"{ratio * 100:.2f}%".replace(".", ",")


def _interpolate_blue(ratio: float) -> str:
    # Interpolasi linear dari #EFF6FF (239, 246, 255) ke #1D4ED8 (29, 78, 216)
    clamped = max(0.0, min(1.0, ratio))
    r = round(239 + (29 - 239) * clamped)
    g = round(246 + (78 - 246) * clamped)
    b = round(255 + (216 - 255) * clamped)
    return f"#{r:02X}{g:02X}{b:02X}"


def render_confusion_matrix_svg(
    tn: int,
    fp: int,
    fn: int,
    tp: int,
    metrics: dict[str, float],
    model_label: str,
) -> str:
    total = tn + fp + fn + tp
    row0_total = max(tn + fp, 1)
    row1_total = max(fn + tp, 1)

    cells = [
        # (col, row, code, count, row_ratio)
        (0, 0, "True Negative (TN)", tn, tn / row0_total),
        (1, 0, "False Positive (FP)", fp, fp / row0_total),
        (0, 1, "False Negative (FN)", fn, fn / row1_total),
        (1, 1, "True Positive (TP)", tp, tp / row1_total),
    ]

    x_start, y_start = 210, 145
    cell_w, cell_h, gap = 200, 130, 12

    rects_svg: list[str] = []
    for col, row, code, count, ratio in cells:
        x = x_start + col * (cell_w + gap)
        y = y_start + row * (cell_h + gap)
        bg = _interpolate_blue(ratio)
        fg_main = "#FFFFFF" if ratio >= 0.55 else "#0F172A"
        fg_sub = "#DBEAFE" if ratio >= 0.55 else "#475569"

        rects_svg.append(
            f'  <rect x="{x}" y="{y}" width="{cell_w}" height="{cell_h}" rx="10" '
            f'fill="{bg}" stroke="#CBD5E1" stroke-width="1.5"/>\n'
            f'  <text x="{x + cell_w / 2}" y="{y + 32}" text-anchor="middle" '
            f'font-size="13" font-weight="600" fill="{fg_sub}">{html.escape(code)}</text>\n'
            f'  <text x="{x + cell_w / 2}" y="{y + 76}" text-anchor="middle" '
            f'font-size="32" font-weight="700" fill="{fg_main}">{_fmt_id_int(count)}</text>\n'
            f'  <text x="{x + cell_w / 2}" y="{y + 105}" text-anchor="middle" '
            f'font-size="13" fill="{fg_sub}">({_fmt_id_pct(ratio)} dari aktual)</text>'
        )

    summary_line = (
        f"Accuracy: {_fmt_id_pct(metrics['accuracy'])}   |   "
        f"Precision: {_fmt_id_pct(metrics['precision'])}   |   "
        f"Recall: {_fmt_id_pct(metrics['recall'])}   |   "
        f"F1-Score: {_fmt_id_pct(metrics['f1'])}   |   "
        f"ROC-AUC: {_fmt_id_pct(metrics['roc_auc'])}"
    )

    col0_center = x_start + cell_w / 2
    col1_center = x_start + cell_w + gap + cell_w / 2
    row0_center = y_start + cell_h / 2
    row1_center = y_start + cell_h + gap + cell_h / 2

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="680" height="520" viewBox="0 0 680 520" font-family="Segoe UI, Inter, Arial, sans-serif">
  <rect width="680" height="520" fill="#FFFFFF"/>
  <rect x="12" y="12" width="656" height="496" rx="14" fill="#F8FAFC" stroke="#E2E8F0" stroke-width="1.5"/>

  <text x="340" y="48" text-anchor="middle" font-size="19" font-weight="700" fill="#0F172A">Confusion Matrix 5-Fold Out-of-Fold (Konsensus CLICK-ID)</text>
  <text x="340" y="72" text-anchor="middle" font-size="13" fill="#475569">Model: {html.escape(model_label)} &#8226; Total Sampel: {_fmt_id_int(total)} Judul</text>

  <text x="{(col0_center + col1_center) / 2}" y="106" text-anchor="middle" font-size="13" font-weight="700" fill="#1E293B" letter-spacing="0.5">LABEL PREDIKSI</text>
  <text x="{col0_center}" y="132" text-anchor="middle" font-size="13" font-weight="600" fill="#334155">Non-Clickbait (0)</text>
  <text x="{col1_center}" y="132" text-anchor="middle" font-size="13" font-weight="600" fill="#334155">Clickbait (1)</text>

  <text x="42" y="{(row0_center + row1_center) / 2}" text-anchor="middle" font-size="13" font-weight="700" fill="#1E293B" letter-spacing="0.5" transform="rotate(-90 42 {(row0_center + row1_center) / 2})">LABEL AKTUAL</text>
  <text x="194" y="{row0_center - 6}" text-anchor="end" font-size="13" font-weight="600" fill="#334155">Non-Clickbait (0)</text>
  <text x="194" y="{row0_center + 14}" text-anchor="end" font-size="12" fill="#64748B">(n = {_fmt_id_int(tn + fp)})</text>
  <text x="194" y="{row1_center - 6}" text-anchor="end" font-size="13" font-weight="600" fill="#334155">Clickbait (1)</text>
  <text x="194" y="{row1_center + 14}" text-anchor="end" font-size="12" fill="#64748B">(n = {_fmt_id_int(fn + tp)})</text>

{chr(10).join(rects_svg)}

  <rect x="36" y="446" width="608" height="42" rx="8" fill="#EFF6FF" stroke="#BFDBFE" stroke-width="1"/>
  <text x="340" y="472" text-anchor="middle" font-size="12.5" font-weight="600" fill="#1E3A8A">{html.escape(summary_line)}</text>
</svg>
"""


def build_misclassified_records(
    titles: list[str],
    labels: np.ndarray,
    preds: np.ndarray,
    probs: np.ndarray,
    folds: np.ndarray,
    top_k: int = 15,
) -> tuple[list[dict], list[dict]]:
    fp_indices = np.where((labels == 0) & (preds == 1))[0]
    fn_indices = np.where((labels == 1) & (preds == 0))[0]

    # Urutkan FP dari skor clickbait tertinggi (paling yakin salah menebak clickbait)
    fp_sorted = fp_indices[np.argsort(-probs[fp_indices])][:top_k]
    # Urutkan FN dari skor clickbait terendah (paling yakin salah menebak non-clickbait)
    fn_sorted = fn_indices[np.argsort(probs[fn_indices])][:top_k]

    def _pack(indices: np.ndarray, error_type: str) -> list[dict]:
        rows: list[dict] = []
        for rank, idx in enumerate(indices, start=1):
            t = titles[int(idx)]
            triggers = find_trigger_words(t)
            rows.append({
                "error_type": error_type,
                "rank": rank,
                "fold": int(folds[int(idx)]),
                "title": t,
                "actual_label": "clickbait" if int(labels[int(idx)]) == 1 else "non-clickbait",
                "predicted_label": "clickbait" if int(preds[int(idx)]) == 1 else "non-clickbait",
                "clickbait_score_pct": round(float(probs[int(idx)]) * 100.0, 2),
                "trigger_words": ", ".join(triggers),
            })
        return rows

    return _pack(fp_sorted, "False Positive"), _pack(fn_sorted, "False Negative")


def export_bab4() -> dict:
    titles, labels = load_clean_titles_labels(ALL_AGREE_PATH)
    base_pipeline = joblib.load(MODEL_PATH)
    clf_name = type(base_pipeline.named_steps["clf"]).__name__

    t0 = time.perf_counter()
    for title in titles:
        preprocess_text(title)
    prep_sec = time.perf_counter() - t0
    print(f"Pra-pemrosesan {len(titles):,} judul all_agree selesai dalam {prep_sec:.2f} detik.")

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    oof_probs = np.zeros(len(titles), dtype=np.float64)
    fold_ids = np.zeros(len(titles), dtype=int)

    cv_start = time.perf_counter()
    for fold_idx, (train_idx, val_idx) in enumerate(cv.split(titles, labels), start=1):
        fold_model = clone(base_pipeline)
        train_titles = [titles[i] for i in train_idx]
        val_titles = [titles[i] for i in val_idx]
        fold_model.fit(train_titles, labels[train_idx])
        oof_probs[val_idx] = fold_model.predict_proba(val_titles)[:, 1]
        fold_ids[val_idx] = fold_idx
    cv_sec = time.perf_counter() - cv_start

    oof_preds = (oof_probs >= 0.5).astype(int)
    cm = confusion_matrix(labels, oof_preds, labels=[0, 1])
    tn, fp, fn, tp = (int(v) for v in cm.ravel())

    oof_metrics = {
        "accuracy": round(float(accuracy_score(labels, oof_preds)), 6),
        "precision": round(float(precision_score(labels, oof_preds)), 6),
        "recall": round(float(recall_score(labels, oof_preds)), 6),
        "f1": round(float(f1_score(labels, oof_preds)), 6),
        "roc_auc": round(float(roc_auc_score(labels, oof_probs)), 6),
    }

    cls_report = classification_report(
        labels,
        oof_preds,
        target_names=["non-clickbait", "clickbait"],
        output_dict=True,
    )

    top_fp, top_fn = build_misclassified_records(titles, labels, oof_preds, oof_probs, fold_ids, top_k=15)

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    svg_text = render_confusion_matrix_svg(
        tn=tn,
        fp=fp,
        fn=fn,
        tp=tp,
        metrics=oof_metrics,
        model_label=f"{clf_name} (Hybrid Lexical + Word/Char TF-IDF)",
    )
    SVG_OUTPUT_PATH.write_text(svg_text, encoding="utf-8")

    misclassified_df = pd.DataFrame(top_fp + top_fn)
    misclassified_df.to_csv(CSV_OUTPUT_PATH, index=False, encoding="utf-8")

    report_payload = {
        "dataset": "CLICK-ID all_agree",
        "model_artifact": "ml/artifacts/best_clickbait_pipeline.joblib",
        "classifier": clf_name,
        "evaluation_method": "5-Fold Stratified Out-of-Fold",
        "preprocessing_seconds": round(prep_sec, 2),
        "oof_evaluation_seconds": round(cv_sec, 2),
        "total_samples": len(titles),
        "non_clickbait_samples": int((labels == 0).sum()),
        "clickbait_samples": int((labels == 1).sum()),
        "confusion_matrix": {
            "labels": ["non-clickbait", "clickbait"],
            "matrix": [[tn, fp], [fn, tp]],
            "tn": tn,
            "fp": fp,
            "fn": fn,
            "tp": tp,
        },
        "oof_metrics": oof_metrics,
        "classification_report": cls_report,
        "error_counts": {
            "false_positives": fp,
            "false_negatives": fn,
            "total_errors": fp + fn,
        },
        "top_15_false_positives": top_fp,
        "top_15_false_negatives": top_fn,
    }
    JSON_OUTPUT_PATH.write_text(json.dumps(report_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\nEvaluasi 5-Fold OOF selesai dalam {cv_sec:.2f} detik ({clf_name}):")
    print(f"  Confusion Matrix -> TN={tn:,} | FP={fp:,} | FN={fn:,} | TP={tp:,}")
    print(
        f"  Metrik OOF       -> Accuracy={oof_metrics['accuracy']*100:.2f}% | "
        f"Precision={oof_metrics['precision']*100:.2f}% | "
        f"Recall={oof_metrics['recall']*100:.2f}% | "
        f"F1={oof_metrics['f1']*100:.2f}% | "
        f"ROC-AUC={oof_metrics['roc_auc']*100:.2f}%"
    )
    print(f"\nContoh Top 3 False Positive (Aktual Non-Clickbait, Prediksi Clickbait):")
    for row in top_fp[:3]:
        print(f"  [{row['clickbait_score_pct']:6.2f}% | Fold {row['fold']}] {row['title']}")
    print(f"\nContoh Top 3 False Negative (Aktual Clickbait, Prediksi Non-Clickbait):")
    for row in top_fn[:3]:
        print(f"  [{row['clickbait_score_pct']:6.2f}% | Fold {row['fold']}] {row['title']}")

    print(f"\nFile diekspor:")
    print(f"  - SVG  : {SVG_OUTPUT_PATH}")
    print(f"  - CSV  : {CSV_OUTPUT_PATH} ({len(misclassified_df)} baris)")
    print(f"  - JSON : {JSON_OUTPUT_PATH}")
    return report_payload


if __name__ == "__main__":
    export_bab4()
