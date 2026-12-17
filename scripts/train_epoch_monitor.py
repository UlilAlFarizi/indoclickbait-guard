"""Pemantauan proses pelatihan dan pengujian per Epoch (Epoch 1 sampai 25).

Melatih SGDClassifier(loss="log_loss") secara mini-batch (`partial_fit`) pada fitur hibrida
(TF-IDF Word 1-2, TF-IDF Char 3-5, dan 7 fitur leksikal) dari `data/processed/clickid_ready.csv`.
Setiap epoch mencatat loss/akurasi latih dan metrik validasi, lalu mengekspor:
- reports/epoch_training_history.json
- reports/epoch_training_history.csv
- reports/epoch_learning_curve.png (hanya bila matplotlib tersedia)

Modul `ml/` hanya diimpor (read-only), tidak diubah.
"""

from __future__ import annotations

import csv
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from sklearn.linear_model import SGDClassifier  # noqa: E402
from sklearn.metrics import accuracy_score, log_loss, precision_recall_fscore_support  # noqa: E402
from sklearn.model_selection import train_test_split  # noqa: E402

from ml.preprocessing import build_feature_union  # noqa: E402
from ml.train import MAIN_DATA_PATH, load_clean_titles_labels  # noqa: E402

REPORTS_DIR = ROOT_DIR / "reports"
JSON_PATH = REPORTS_DIR / "epoch_training_history.json"
CSV_PATH = REPORTS_DIR / "epoch_training_history.csv"
PNG_PATH = REPORTS_DIR / "epoch_learning_curve.png"

NUM_EPOCHS = 25
BATCH_SIZE = 256
VAL_RATIO = 0.2
RANDOM_STATE = 42
ALPHA = 1e-4
CSV_FIELDS = [
    "epoch", "train_loss", "val_loss", "train_accuracy", "val_accuracy",
    "val_precision", "val_recall", "val_f1", "epoch_time_ms",
]


def prepare_split():
    """Muat dataset, bagi stratified 80/20, lalu ekstrak fitur hibrida (fit hanya pada data latih)."""
    titles, labels = load_clean_titles_labels(MAIN_DATA_PATH)
    t_train, t_val, y_train, y_val = train_test_split(
        titles, labels, test_size=VAL_RATIO, stratify=labels, random_state=RANDOM_STATE
    )
    features = build_feature_union()
    x_train = features.fit_transform(t_train).tocsr()
    x_val = features.transform(t_val).tocsr()
    return x_train, x_val, y_train, y_val


def iter_epochs(x_train, y_train, x_val, y_val, num_epochs: int = NUM_EPOCHS, batch_size: int = BATCH_SIZE):
    """Generator: latih SGDClassifier per epoch dan `yield` metrik tiap epoch selesai."""
    clf = SGDClassifier(loss="log_loss", alpha=ALPHA, random_state=RANDOM_STATE)
    classes = np.array([0, 1])
    rng = np.random.RandomState(RANDOM_STATE)
    n_train = x_train.shape[0]

    for epoch in range(1, num_epochs + 1):
        start = time.perf_counter()
        order = rng.permutation(n_train)
        for begin in range(0, n_train, batch_size):
            idx = order[begin:begin + batch_size]
            clf.partial_fit(x_train[idx], y_train[idx], classes=classes)
        elapsed_ms = (time.perf_counter() - start) * 1000

        train_proba = clf.predict_proba(x_train)
        val_proba = clf.predict_proba(x_val)
        val_pred = (val_proba[:, 1] >= 0.5).astype(int)
        precision, recall, f1, _ = precision_recall_fscore_support(
            y_val, val_pred, average="binary", zero_division=0
        )
        yield {
            "epoch": epoch,
            "train_loss": float(log_loss(y_train, train_proba, labels=classes)),
            "val_loss": float(log_loss(y_val, val_proba, labels=classes)),
            "train_accuracy": float(accuracy_score(y_train, (train_proba[:, 1] >= 0.5).astype(int))),
            "val_accuracy": float(accuracy_score(y_val, val_pred)),
            "val_precision": float(precision),
            "val_recall": float(recall),
            "val_f1": float(f1),
            "epoch_time_ms": round(elapsed_ms, 2),
        }


def run_epochs(x_train, y_train, x_val, y_val) -> list[dict]:
    return list(iter_epochs(x_train, y_train, x_val, y_val))


def print_table(history: list[dict]) -> None:
    header = (
        f"{'Epoch':>5} | {'Train Loss':>10} | {'Val Loss':>9} | {'Train Acc':>9} | {'Val Acc':>8} | "
        f"{'Val Prec':>8} | {'Val Rec':>8} | {'Val F1':>7} | {'Waktu (ms)':>10}"
    )
    print(header)
    print("-" * len(header))
    for row in history:
        print(
            f"{row['epoch']:>5} | {row['train_loss']:>10.4f} | {row['val_loss']:>9.4f} | "
            f"{row['train_accuracy'] * 100:>8.2f}% | {row['val_accuracy'] * 100:>7.2f}% | "
            f"{row['val_precision'] * 100:>7.2f}% | {row['val_recall'] * 100:>7.2f}% | "
            f"{row['val_f1'] * 100:>6.2f}% | {row['epoch_time_ms']:>10.2f}"
        )
    print("-" * len(header))


def save_reports(history: list[dict], best: dict, config: dict) -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "config": config,
        "best_epoch": best["epoch"],
        "best_epoch_metric": "val_f1",
        "history": history,
    }
    JSON_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    with CSV_PATH.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(history)


def save_learning_curve(history: list[dict], best_epoch: int) -> bool:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return False

    epochs = [row["epoch"] for row in history]
    fig, (ax_loss, ax_score) = plt.subplots(1, 2, figsize=(12, 4.5))
    ax_loss.plot(epochs, [r["train_loss"] for r in history], label="Train Loss", color="#1E3A8A")
    ax_loss.plot(epochs, [r["val_loss"] for r in history], label="Val Loss", color="#B45309")
    ax_loss.set(title="Kurva Loss per Epoch", xlabel="Epoch", ylabel="Log Loss")
    ax_score.plot(epochs, [r["train_accuracy"] for r in history], label="Train Akurasi", color="#1E3A8A")
    ax_score.plot(epochs, [r["val_accuracy"] for r in history], label="Val Akurasi", color="#047857")
    ax_score.plot(epochs, [r["val_f1"] for r in history], label="Val F1", color="#B45309")
    ax_score.set(title="Kurva Akurasi & F1 per Epoch", xlabel="Epoch", ylabel="Skor")
    for ax in (ax_loss, ax_score):
        ax.axvline(best_epoch, color="#64748B", linestyle="--", linewidth=1, label=f"Epoch terbaik ({best_epoch})")
        ax.grid(alpha=0.3)
        ax.legend()
    fig.tight_layout()
    fig.savefig(PNG_PATH, dpi=150)
    plt.close(fig)
    return True


def main() -> None:
    titles, labels = load_clean_titles_labels(MAIN_DATA_PATH)
    t_train, t_val, y_train, y_val = train_test_split(
        titles, labels, test_size=VAL_RATIO, stratify=labels, random_state=RANDOM_STATE
    )
    print(f"Dataset: {len(titles):,} judul -> latih {len(t_train):,} | validasi {len(t_val):,}")

    prep_start = time.perf_counter()
    features = build_feature_union()
    x_train = features.fit_transform(t_train).tocsr()
    x_val = features.transform(t_val).tocsr()
    print(
        f"Ekstraksi fitur hibrida: {x_train.shape[1]:,} fitur "
        f"({time.perf_counter() - prep_start:.2f} detik)\n"
    )

    history = run_epochs(x_train, y_train, x_val, y_val)
    best = max(history, key=lambda r: (r["val_f1"], -r["val_loss"]))
    print_table(history)
    print(
        f"Epoch terbaik: {best['epoch']} (Val F1 = {best['val_f1'] * 100:.2f}%, "
        f"Val Akurasi = {best['val_accuracy'] * 100:.2f}%, Val Loss = {best['val_loss']:.4f})"
    )

    config = {
        "model": "SGDClassifier(loss=log_loss)",
        "features": "TF-IDF Word 1-2 + TF-IDF Char 3-5 + 7 fitur leksikal",
        "num_epochs": NUM_EPOCHS,
        "batch_size": BATCH_SIZE,
        "alpha": ALPHA,
        "random_state": RANDOM_STATE,
        "train_rows": len(t_train),
        "val_rows": len(t_val),
        "num_features": int(x_train.shape[1]),
    }
    save_reports(history, best, config)
    print(f"Riwayat JSON disimpan ke : {JSON_PATH}")
    print(f"Riwayat CSV disimpan ke  : {CSV_PATH}")
    if save_learning_curve(history, best["epoch"]):
        print(f"Kurva pembelajaran ke    : {PNG_PATH}")
    else:
        print("matplotlib tidak tersedia -> grafik PNG dilewati (JSON & CSV tetap tersimpan).")


if __name__ == "__main__":
    main()
