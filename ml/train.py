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

from ml.preprocessing import build_feature_union, preprocess_text

ROOT_DIR = Path(__file__).resolve().parents[1]
MAIN_DATA_PATH = ROOT_DIR / "data/processed/clickid_ready.csv"
ALL_AGREE_PATH = (
    ROOT_DIR
    / "data/raw/CLICK-ID A Novel Dataset for Indonesian Clickbait Headlines/annotated/combined/csv/all_agree.csv"
)
ARTIFACTS_DIR = ROOT_DIR / "ml/artifacts"
MODEL_PATH = ARTIFACTS_DIR / "best_clickbait_pipeline.joblib"
PATTERNS_PATH = ARTIFACTS_DIR / "clickbait_patterns.joblib"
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


def load_clean_titles_labels(csv_path: Path) -> tuple[list[str], np.ndarray]:
    df = pd.read_csv(csv_path).dropna(subset=["title", "label_score"]).copy()
    df["title"] = df["title"].astype(str).str.strip()
    df = df[df["title"] != ""].drop_duplicates(subset=["title"])
    return df["title"].tolist(), df["label_score"].astype(int).to_numpy()


def evaluate_scenario(
    scenario_label: str,
    titles: list[str],
    labels: np.ndarray,
    cv: StratifiedKFold,
) -> tuple[dict[str, dict], dict[str, Pipeline]]:
    candidates = build_candidate_models()
    results: dict[str, dict] = {}

    header = f"{'Model':<25} | {'Accuracy':<15} | {'Precision':<15} | {'Recall':<15} | {'F1-Score':<15} | {'Waktu':<8}"
    print(f"\n[{scenario_label}] ({len(titles):,} judul: clickbait={int(labels.sum()):,}, non-clickbait={int((labels == 0).sum()):,})")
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
    return results, candidates


def train_and_evaluate() -> dict:
    main_titles, main_labels = load_clean_titles_labels(MAIN_DATA_PATH)
    agree_titles, agree_labels = load_clean_titles_labels(ALL_AGREE_PATH)

    t0 = time.perf_counter()
    for title in set(main_titles) | set(agree_titles):
        preprocess_text(title)
    prep_sec = time.perf_counter() - t0
    print(f"Pra-pemrosesan & stemming Sastrawi selesai dalam {prep_sec:.2f} detik.")

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    main_results, _ = evaluate_scenario("full_main (12 Portal Penuh)", main_titles, main_labels, cv)
    agree_results, agree_candidates = evaluate_scenario("all_agree (Konsensus 3 Annotator)", agree_titles, agree_labels, cv)

    best_name = max(
        agree_results,
        key=lambda k: (agree_results[k]["f1_mean"], agree_results[k]["accuracy_mean"]),
    )
    best_metrics = agree_results[best_name]
    best_pipeline = agree_candidates[best_name]

    print(
        f"\nMelatih model produksi akhir ({best_name} pada all_agree -> "
        f"Accuracy={best_metrics['accuracy_mean']*100:.2f}%, F1={best_metrics['f1_mean']*100:.2f}%)..."
    )
    fit_start = time.perf_counter()
    best_pipeline.fit(agree_titles, agree_labels)
    fit_sec = time.perf_counter() - fit_start

    word_tfidf = dict(best_pipeline.named_steps["features"].transformer_list)["word_tfidf"]
    clickbait_titles = [t for t, lbl in zip(agree_titles, agree_labels) if lbl == 1]
    pattern_matrix = word_tfidf.transform(clickbait_titles)

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_pipeline, MODEL_PATH)
    joblib.dump({"matrix": pattern_matrix, "titles": clickbait_titles}, PATTERNS_PATH)

    summary = {
        "production_scenario": "all_agree",
        "best_model": best_name,
        "best_model_fit_seconds": round(fit_sec, 2),
        "preprocessing_seconds": round(prep_sec, 2),
        "pattern_memory_count": len(clickbait_titles),
        "target_85_met": bool(
            best_metrics["accuracy_mean"] >= 0.85 and best_metrics["f1_mean"] >= 0.85
        ),
        "scenarios": {
            "full_main": {
                "dataset_rows": len(main_titles),
                "clickbait_rows": int(main_labels.sum()),
                "non_clickbait_rows": int((main_labels == 0).sum()),
                "models": main_results,
            },
            "all_agree": {
                "dataset_rows": len(agree_titles),
                "clickbait_rows": int(agree_labels.sum()),
                "non_clickbait_rows": int((agree_labels == 0).sum()),
                "models": agree_results,
            },
        },
    }
    METRICS_PATH.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Artefak pipeline disimpan ke : {MODEL_PATH}")
    print(f"Artefak Pattern Memory ke    : {PATTERNS_PATH} ({pattern_matrix.shape[0]:,} pola x {pattern_matrix.shape[1]:,} fitur)")
    print(f"Ringkasan metrik disimpan ke : {METRICS_PATH}")
    return summary


if __name__ == "__main__":
    train_and_evaluate()
