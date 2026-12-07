import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from ml.preprocessing import build_feature_union, find_trigger_words, preprocess_text

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT_DIR / "data/processed/clickid_ready.csv"
ARTIFACTS_DIR = ROOT_DIR / "ml/artifacts"
MODEL_PATH = ARTIFACTS_DIR / "best_clickbait_pipeline.joblib"
METRICS_PATH = ARTIFACTS_DIR / "metrics_summary.json"


def build_candidate_models() -> dict[str, Pipeline]:
    return {
        "Logistic Regression": Pipeline([
            ("features", build_feature_union()),
            ("clf", LogisticRegression(C=1.5, class_weight="balanced", max_iter=1000, random_state=42)),
        ]),
        "Linear SVM": Pipeline([
            ("features", build_feature_union()),
            ("clf", CalibratedClassifierCV(LinearSVC(C=0.3, class_weight="balanced", random_state=42), cv=3)),
        ]),
        "Multinomial Naive Bayes": Pipeline([
            ("features", build_feature_union()),
            ("clf", MultinomialNB(alpha=0.5)),
        ]),
    }


def train_and_evaluate() -> dict:
    df = pd.read_csv(DATA_PATH)
    titles = df["title"].astype(str).tolist()
    labels = df["label_score"].astype(int).to_numpy()

    print(f"Memuat dataset: {len(titles):,} judul (clickbait={int(labels.sum()):,}, non-clickbait={int((labels == 0).sum()):,})")

    t0 = time.perf_counter()
    for title in titles:
        preprocess_text(title)
    prep_sec = time.perf_counter() - t0
    print(f"Pra-pemrosesan & stemming Sastrawi selesai dalam {prep_sec:.2f} detik.\n")

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    candidates = build_candidate_models()
    results: dict[str, dict] = {}

    header = f"{'Model':<25} | {'Accuracy':<15} | {'Precision':<15} | {'Recall':<15} | {'F1-Score':<15} | {'Waktu':<8}"
    print("Hasil Evaluasi 5-Fold Stratified Cross-Validation:")
    print("-" * len(header))
    print(header)
    print("-" * len(header))

    for name, pipeline in candidates.items():
        start = time.perf_counter()
        cv_out = cross_validate(
            pipeline,
            titles,
            labels,
            cv=cv,
            scoring=["accuracy", "precision", "recall", "f1"],
            n_jobs=1,
        )
        elapsed = time.perf_counter() - start

        metrics = {
            "accuracy_mean": float(np.mean(cv_out["test_accuracy"])),
            "accuracy_std": float(np.std(cv_out["test_accuracy"])),
            "precision_mean": float(np.mean(cv_out["test_precision"])),
            "precision_std": float(np.std(cv_out["test_precision"])),
            "recall_mean": float(np.mean(cv_out["test_recall"])),
            "recall_std": float(np.std(cv_out["test_recall"])),
            "f1_mean": float(np.mean(cv_out["test_f1"])),
            "f1_std": float(np.std(cv_out["test_f1"])),
            "cv_seconds": round(elapsed, 2),
        }
        results[name] = metrics

        print(
            f"{name:<25} | "
            f"{metrics['accuracy_mean']*100:6.2f}% ± {metrics['accuracy_std']*100:4.2f}% | "
            f"{metrics['precision_mean']*100:6.2f}% ± {metrics['precision_std']*100:4.2f}% | "
            f"{metrics['recall_mean']*100:6.2f}% ± {metrics['recall_std']*100:4.2f}% | "
            f"{metrics['f1_mean']*100:6.2f}% ± {metrics['f1_std']*100:4.2f}% | "
            f"{elapsed:6.2f}s"
        )

    print("-" * len(header))

    best_name = max(
        results,
        key=lambda k: (results[k]["f1_mean"], results[k]["accuracy_mean"]),
    )
    best_metrics = results[best_name]
    best_pipeline = candidates[best_name]

    print(f"\nModel Terbaik: {best_name} (Accuracy={best_metrics['accuracy_mean']*100:.2f}%, F1={best_metrics['f1_mean']*100:.2f}%)")

    fit_start = time.perf_counter()
    best_pipeline.fit(titles, labels)
    fit_sec = time.perf_counter() - fit_start

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_pipeline, MODEL_PATH)

    summary = {
        "dataset_rows": len(titles),
        "clickbait_rows": int(labels.sum()),
        "non_clickbait_rows": int((labels == 0).sum()),
        "preprocessing_seconds": round(prep_sec, 2),
        "best_model": best_name,
        "best_model_fit_seconds": round(fit_sec, 2),
        "target_85_met": bool(
            best_metrics["accuracy_mean"] >= 0.85 and best_metrics["f1_mean"] >= 0.85
        ),
        "models": results,
    }
    METRICS_PATH.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Artefak model disimpan ke: {MODEL_PATH}")
    print(f"Ringkasan metrik disimpan ke: {METRICS_PATH}\n")

    loaded = joblib.load(MODEL_PATH)
    contoh_judul = [
        "7 Potret Rumah Baru Artis Ini Ternyata Bikin Kaget, Nomor 3 Mewah Banget!",
        "Bank Indonesia Mempertahankan Suku Bunga Acuan pada Rapat Dewan Gubernur",
    ]
    for judul in contoh_judul:
        t_inf = time.perf_counter()
        prob = float(loaded.predict_proba([judul])[0][1])
        lat_ms = (time.perf_counter() - t_inf) * 1000
        pred_label = "clickbait" if prob >= 0.5 else "non-clickbait"
        pemicu = find_trigger_words(judul)
        print(f"Uji Inferensi -> [{pred_label.upper()} | {prob*100:.1f}% | {lat_ms:.1f} ms] {judul} (pemicu: {pemicu})")

    return summary


if __name__ == "__main__":
    train_and_evaluate()
