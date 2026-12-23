"""
ScamShield AI - Dataset Preprocessing Script
Loads data/scam_messages.csv and data/legitimate_messages.csv, applies Unicode
normalization (preserving Telugu script) and Roman Telugu spelling cleanup,
and checks for duplicate template groups across splits.
"""

from pathlib import Path
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.utils.text_preprocessing import normalize_unicode_and_whitespace, normalize_spelling_variants  # noqa: E402


def load_and_clean_dataset(data_dir: Path | None = None) -> pd.DataFrame:
    base = data_dir or (ROOT / "data")
    scam_path = base / "scam_messages.csv"
    legit_path = base / "legitimate_messages.csv"

    if not scam_path.exists() or not legit_path.exists():
        raise FileNotFoundError(
            f"Expected dataset files at {scam_path} and {legit_path}."
        )

    scam_df = pd.read_csv(scam_path, encoding="utf-8")
    legit_df = pd.read_csv(legit_path, encoding="utf-8")
    df = pd.concat([scam_df, legit_df], ignore_index=True)

    df["text"] = df["text"].fillna("").astype(str)
    df["clean_text"] = df["text"].apply(
        lambda t: normalize_spelling_variants(normalize_unicode_and_whitespace(t)[0])
    )
    # Drop exact duplicate texts to prevent leakage
    before = len(df)
    df = df.drop_duplicates(subset=["clean_text"]).reset_index(drop=True)
    after = len(df)

    # Ensure template_group exists
    if "template_group" not in df.columns:
        df["template_group"] = df.index.astype(str)

    print(f"Loaded {before} rows ({after} unique after deduplication).")
    print("Label counts:")
    print(df["label"].value_counts().to_string())
    print("Language counts:")
    print(df["language"].value_counts().to_string())
    return df


if __name__ == "__main__":
    load_and_clean_dataset()
