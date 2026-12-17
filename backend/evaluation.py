"""Pembaca baca-saja artefak evaluasi pemodelan (tanpa menulis ke ml/ maupun reports/)."""

import csv
import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from backend.schemas import (
    EvaluationSummaryResponse,
    HybridFeatureSummary,
    InspectPreprocessingResponse,
    MisclassifiedSample,
)
from ml.preprocessing import (
    LexicalFeatureExtractor,
    build_feature_union,
    extract_lexical_features,
    find_trigger_words,
    preprocess_text,
)

ROOT_DIR = Path(__file__).resolve().parents[1]
ARTIFACTS_DIR = ROOT_DIR / "ml" / "artifacts"
REPORTS_DIR = ROOT_DIR / "reports"
CONFUSION_MATRIX_FILENAME = "bab4_confusion_matrix.svg"
CONFUSION_MATRIX_URL = "/api/v1/evaluation-confusion-matrix"
SAMPLES_PER_ERROR_TYPE = 5
_MISSING_MESSAGE = "Berkas {name} belum tersedia."
_CORRUPT_MESSAGE = "Berkas {name} tidak dapat dibaca atau formatnya tidak valid."


def confusion_matrix_svg_path() -> Path:
    return ARTIFACTS_DIR / CONFUSION_MATRIX_FILENAME


@lru_cache(maxsize=1)
def _unfitted_analyzers() -> tuple[Any, Any]:
    """Analyzer TF-IDF Word 1-2 dan Char 3-5 dari build_feature_union (tanpa fit, ringan)."""
    parts = dict(build_feature_union().transformer_list)
    return parts["word_tfidf"].build_analyzer(), parts["char_tfidf"].build_analyzer()


def inspect_preprocessing(title: str) -> InspectPreprocessingResponse:
    word_analyzer, char_analyzer = _unfitted_analyzers()
    cleaned = preprocess_text(title)
    word_ngrams = word_analyzer(title)
    char_ngrams = char_analyzer(title)
    lexical_dim = len(LexicalFeatureExtractor.FEATURE_NAMES)
    word_unique, char_unique = len(set(word_ngrams)), len(set(char_ngrams))
    return InspectPreprocessingResponse(
        raw_title=title,
        lexical_features=dict(
            zip(LexicalFeatureExtractor.FEATURE_NAMES, extract_lexical_features(title), strict=True)
        ),
        cleaned_stemmed_text=cleaned,
        trigger_words=find_trigger_words(title),
        hybrid_summary=HybridFeatureSummary(
            lexical_dim=lexical_dim,
            token_count=len(cleaned.split()),
            word_ngram_total=len(word_ngrams),
            word_ngram_unique=word_unique,
            char_ngram_total=len(char_ngrams),
            char_ngram_unique=char_unique,
            estimated_nonzero_features=lexical_dim + word_unique + char_unique,
        ),
    )


def _read_json(path: Path, key: str, unavailable: dict[str, str]) -> dict[str, Any] | None:
    if not path.is_file():
        unavailable[key] = _MISSING_MESSAGE.format(name=path.name)
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        unavailable[key] = _CORRUPT_MESSAGE.format(name=path.name)
        return None
    if not isinstance(data, dict):
        unavailable[key] = _CORRUPT_MESSAGE.format(name=path.name)
        return None
    return data


def _read_misclassified(path: Path, unavailable: dict[str, str]) -> list[MisclassifiedSample] | None:
    if not path.is_file():
        unavailable["misclassified_samples"] = _MISSING_MESSAGE.format(name=path.name)
        return None
    kept: dict[str, list[MisclassifiedSample]] = {"False Positive": [], "False Negative": []}
    try:
        with path.open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                bucket = kept.get(row["error_type"])
                if bucket is None or len(bucket) >= SAMPLES_PER_ERROR_TYPE:
                    continue
                bucket.append(
                    MisclassifiedSample(
                        error_type=row["error_type"],
                        rank=int(row["rank"]),
                        fold=int(row["fold"]),
                        title=row["title"],
                        actual_label=row["actual_label"],
                        predicted_label=row["predicted_label"],
                        clickbait_score_pct=float(row["clickbait_score_pct"]),
                        trigger_words=[w.strip() for w in re.split(r"[,|;]", row["trigger_words"]) if w.strip()],
                    )
                )
    except (OSError, ValueError, KeyError):
        unavailable["misclassified_samples"] = _CORRUPT_MESSAGE.format(name=path.name)
        return None
    return kept["False Positive"] + kept["False Negative"]


def build_evaluation_summary() -> EvaluationSummaryResponse:
    unavailable: dict[str, str] = {}
    benchmark = _read_json(REPORTS_DIR / "benchmark_latency.json", "benchmark_latency", unavailable)
    if benchmark is not None:
        benchmark.pop("environment", None)

    svg_path = confusion_matrix_svg_path()
    has_svg = svg_path.is_file()
    if not has_svg:
        unavailable["confusion_matrix"] = _MISSING_MESSAGE.format(name=svg_path.name)

    return EvaluationSummaryResponse(
        metrics_summary=_read_json(ARTIFACTS_DIR / "metrics_summary.json", "metrics_summary", unavailable),
        evaluation_report=_read_json(
            ARTIFACTS_DIR / "bab4_evaluation_report.json", "evaluation_report", unavailable
        ),
        temporal_2026=_read_json(
            ARTIFACTS_DIR / "bab4_temporal_2026_report.json", "temporal_2026", unavailable
        ),
        misclassified_samples=_read_misclassified(
            ARTIFACTS_DIR / "bab4_misclassified_samples.csv", unavailable
        ),
        confusion_matrix_url=CONFUSION_MATRIX_URL if has_svg else None,
        benchmark_latency=benchmark,
        unavailable=unavailable,
    )
