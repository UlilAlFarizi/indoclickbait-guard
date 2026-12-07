import time
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

from ml.preprocessing import find_trigger_words

ROOT_DIR = Path(__file__).resolve().parents[1]
ARTIFACTS_DIR = ROOT_DIR / "ml/artifacts"
MODEL_PATH = ARTIFACTS_DIR / "best_clickbait_pipeline.joblib"
PATTERNS_PATH = ARTIFACTS_DIR / "clickbait_patterns.joblib"

_pipeline = None
_word_tfidf = None
_pattern_matrix = None


def _get_resources():
    global _pipeline, _word_tfidf, _pattern_matrix
    if _pipeline is None:
        _pipeline = joblib.load(MODEL_PATH)
        _word_tfidf = dict(_pipeline.named_steps["features"].transformer_list)["word_tfidf"]
        patterns_bundle = joblib.load(PATTERNS_PATH)
        _pattern_matrix = patterns_bundle["matrix"]
    return _pipeline, _word_tfidf, _pattern_matrix


def _format_prediction(
    title: str,
    prob: float,
    pattern_sim: float,
    body_sim: float | None,
    inference_ms: float,
) -> dict:
    is_clickbait = prob >= 0.5
    score_pct = round(prob * 100.0, 2)
    if not is_clickbait:
        risk = "Informatif"
    elif prob < 0.75:
        risk = "Clickbait Ringan"
    else:
        risk = "Clickbait Tinggi"

    return {
        "title": title,
        "label": "clickbait" if is_clickbait else "non-clickbait",
        "clickbait_score": score_pct,
        "risk_category": risk,
        "trigger_words": find_trigger_words(title),
        "body_similarity": body_sim,
        "pattern_similarity": round(float(np.clip(pattern_sim, 0.0, 1.0)), 4),
        "inference_time_ms": round(inference_ms, 2),
    }


def predict_title(title: str, body: str | None = None) -> dict:
    pipeline, word_tfidf, pattern_matrix = _get_resources()
    raw_title = "" if title is None else str(title)

    t0 = time.perf_counter()
    prob = float(pipeline.predict_proba([raw_title])[0, 1])
    title_vec = word_tfidf.transform([raw_title])
    pattern_sim = float(cosine_similarity(title_vec, pattern_matrix).max())

    body_sim: float | None = None
    if isinstance(body, str) and body.strip():
        body_vec = word_tfidf.transform([body])
        raw_body_sim = float(cosine_similarity(title_vec, body_vec)[0, 0])
        body_sim = round(float(np.clip(raw_body_sim, 0.0, 1.0)), 4)

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return _format_prediction(raw_title, prob, pattern_sim, body_sim, elapsed_ms)


def predict_batch(titles: list[str]) -> list[dict]:
    if not titles:
        return []

    pipeline, word_tfidf, pattern_matrix = _get_resources()
    clean_titles = ["" if t is None else str(t) for t in titles]

    t0 = time.perf_counter()
    probs = pipeline.predict_proba(clean_titles)[:, 1]
    title_vecs = word_tfidf.transform(clean_titles)
    pattern_sims = cosine_similarity(title_vecs, pattern_matrix).max(axis=1)
    total_ms = (time.perf_counter() - t0) * 1000.0
    per_item_ms = total_ms / len(clean_titles)

    return [
        _format_prediction(
            title=t,
            prob=float(p),
            pattern_sim=float(ps),
            body_sim=None,
            inference_ms=per_item_ms,
        )
        for t, p, ps in zip(clean_titles, probs, pattern_sims)
    ]
