"""
ScamShield AI - Model Evaluation Script
Loads the exported model and evaluates it on a held-out group split with
per-language breakdown, precision, recall, F1, confusion matrix, and FPR.
"""

import json
from pathlib import Path
import sys

import joblib
from sklearn.metrics import classification_report, confusion_matrix, precision_score, recall_score, f1_score
from sklearn.model_selection import GroupShuffleSplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from preprocess_data import load_and_clean_dataset  # noqa: E402


MODEL_DIR = ROOT / "backend" / "app" / "models"
MODEL_PATH = MODEL_DIR / "scam_classifier.joblib"
REPORT_PATH = MODEL_DIR / "evaluation_report.json"


def evaluate() -> None:
    if not MODEL_PATH.exists():
        print("Model artifact not found. Run `python scripts/train_model.py` first.")
        sys.exit(1)

    pipeline = joblib.load(MODEL_PATH)
    df = load_and_clean_dataset()
    X = df["clean_text"].values
    y = df["label"].values
    groups = df["template_group"].astype(str).values

    gss = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
    _, test_idx = next(gss.split(X, y, groups))
    test_df = df.iloc[test_idx].copy()
    preds = pipeline.predict(test_df["clean_text"].values)
    test_df["pred"] = preds

    labels = ["legitimate", "scam"]
    cm = confusion_matrix(test_df["label"], test_df["pred"], labels=labels)
    tn, fp, fn, tp = cm.ravel()
    fpr = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0

    print("\n=== Overall Classification Report (Holdout Group Split) ===")
    print(classification_report(test_df["label"], test_df["pred"], labels=labels, zero_division=0))
    print(f"Confusion Matrix (tn={tn}, fp={fp}, fn={fn}, tp={tp}) | FPR={fpr:.4f}")

    per_lang = {}
    for lang, sub in test_df.groupby("language"):
        per_lang[lang] = {
            "count": int(len(sub)),
            "precision": round(float(precision_score(sub["label"], sub["pred"], pos_label="scam", zero_division=0)), 4),
            "recall": round(float(recall_score(sub["label"], sub["pred"], pos_label="scam", zero_division=0)), 4),
            "f1": round(float(f1_score(sub["label"], sub["pred"], pos_label="scam", zero_division=0)), 4),
        }

    report = {
        "overall": {
            "tn": int(tn),
            "fp": int(fp),
            "fn": int(fn),
            "tp": int(tp),
            "false_positive_rate": round(fpr, 4),
        },
        "per_language": per_lang,
        "note": "Evaluated on curated demo holdout split only — not real-world benchmark accuracy.",
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("\n=== Per-Language Breakdown ===")
    print(json.dumps(per_lang, indent=2))
    print(f"\nSaved evaluation report to: {REPORT_PATH}")


if __name__ == "__main__":
    evaluate()
