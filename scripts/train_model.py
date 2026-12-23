"""
ScamShield AI - Model Training & Export Script
Trains an experimental multilingual baseline classifier:
  Word TF-IDF (1-2 grams) + Char-wb TF-IDF (3-5 grams) -> Logistic Regression

Uses GroupShuffleSplit on template_group so identical/templated messages never
leak between training and test sets. Clearly labels output metadata as an
experimental hackathon prototype trained on a small sample dataset.
"""

from datetime import datetime, timezone
import json
from pathlib import Path
import sys

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import FeatureUnion, Pipeline

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from preprocess_data import load_and_clean_dataset  # noqa: E402


MODEL_DIR = ROOT / "backend" / "app" / "models"
MODEL_PATH = MODEL_DIR / "scam_classifier.joblib"
METADATA_PATH = MODEL_DIR / "model_metadata.json"


def build_pipeline() -> Pipeline:
    features = FeatureUnion(
        [
            (
                "word_tfidf",
                TfidfVectorizer(
                    analyzer="word",
                    ngram_range=(1, 2),
                    min_df=1,
                    max_features=8000,
                    sublinear_tf=True,
                    token_pattern=r"(?u)\b[\w\u0C00-\u0C7F]+\b",
                ),
            ),
            (
                "char_tfidf",
                TfidfVectorizer(
                    analyzer="char_wb",
                    ngram_range=(3, 5),
                    min_df=2,
                    max_features=12000,
                    sublinear_tf=True,
                ),
            ),
        ]
    )
    return Pipeline(
        [
            ("features", features),
            (
                "clf",
                LogisticRegression(
                    max_iter=1000,
                    class_weight="balanced",
                    C=2.0,
                    random_state=42,
                ),
            ),
        ]
    )


def train_and_export() -> dict:
    df = load_and_clean_dataset()
    X = df["clean_text"].values
    y = df["label"].values
    groups = df["template_group"].astype(str).values

    # Group-aware split avoids duplicate message templates across train/test
    gss = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
    train_idx, test_idx = next(gss.split(X, y, groups))

    X_train, X_test = X[train_idx], X[test_idx]
    y_train, y_test = y[train_idx], y[test_idx]

    pipeline = build_pipeline()
    pipeline.fit(X_train, y_train)

    y_pred = pipeline.predict(X_test)
    labels = ["legitimate", "scam"]
    cm = confusion_matrix(y_test, y_pred, labels=labels)
    tn, fp, fn, tp = cm.ravel()
    fpr = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0

    metrics = {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, pos_label="scam", zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, pos_label="scam", zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred, pos_label="scam", zero_division=0)), 4),
        "false_positive_rate": round(fpr, 4),
        "confusion_matrix": {
            "labels": labels,
            "tn": int(tn),
            "fp": int(fp),
            "fn": int(fn),
            "tp": int(tp),
        },
        "train_samples": int(len(train_idx)),
        "test_samples": int(len(test_idx)),
    }

    # Verify zero group overlap
    overlap = set(groups[train_idx]).intersection(set(groups[test_idx]))
    assert not overlap, f"Template group leakage detected: {overlap}"

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, MODEL_PATH)

    metadata = {
        "model_version": "tfidf-logreg-experimental-v1",
        "algorithm": "FeatureUnion(Word TF-IDF + Char-wb TF-IDF) + LogisticRegression",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "total_samples": int(len(df)),
        "languages_covered": sorted(df["language"].unique().tolist()),
        "metrics_holdout": metrics,
        "dataset_note": (
            "Experimental hackathon prototype trained on a small curated demo dataset "
            "(144 synthetic/representative English, Telugu, Roman Telugu & code-mixed examples). "
            "Metrics reflect holdout demo data only and do NOT establish real-world accuracy."
        ),
    }
    METADATA_PATH.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    print("\n=== Holdout Evaluation (Group-Split, Zero Template Overlap) ===")
    print(json.dumps(metrics, indent=2))
    print(f"\nSaved model to: {MODEL_PATH}")
    print(f"Saved metadata to: {METADATA_PATH}")
    return metadata


if __name__ == "__main__":
    train_and_export()
