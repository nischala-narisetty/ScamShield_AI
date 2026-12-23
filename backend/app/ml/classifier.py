import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional

import httpx
import joblib

from app.core.config import get_settings
from app.core.logging import logger


@dataclass
class ClassificationResult:
    scam_probability: Optional[float]  # None when running pure rule-engine fallback
    predicted_label: Optional[str]     # "scam" | "legitimate" | None
    model_version: str
    analysis_mode: str                 # "transformer+rules" | "ml-hybrid" | "rule-engine-fallback"
    model_metadata: Dict[str, Any]


class ScamClassifier:
    """
    Modular multilingual scam classifier interface.
    Priority:
      1. Optional Hugging Face multilingual zero-shot/classification API (if enabled + token set)
      2. Trained TF-IDF (word + char n-grams) + Logistic Regression pipeline
      3. Transparent rule-engine fallback (clearly labelled — never pretends to be trained!)
    """

    def __init__(self, model_dir: Optional[Path] = None) -> None:
        settings = get_settings()
        self.model_dir = model_dir or settings.model_dir
        self.model_path = self.model_dir / "scam_classifier.joblib"
        self.metadata_path = self.model_dir / "model_metadata.json"
        self._pipeline = None
        self._metadata: Dict[str, Any] = {}
        self._loaded = False

    def load(self) -> None:
        self._loaded = True
        if self.model_path.exists():
            try:
                self._pipeline = joblib.load(self.model_path)
                if self.metadata_path.exists():
                    self._metadata = json.loads(self.metadata_path.read_text(encoding="utf-8"))
                logger.info(
                    "Loaded trained ML classifier from %s (version=%s)",
                    self.model_path,
                    self._metadata.get("model_version", "tfidf-logreg-v1"),
                )
            except Exception as exc:
                logger.warning("Failed to load ML model artifact: %s. Falling back to rules.", exc)
                self._pipeline = None
                self._metadata = {}
        else:
            logger.info(
                "No trained ML artifact found at %s. Operating in transparent rule-engine fallback mode.",
                self.model_path,
            )

    @property
    def is_ml_available(self) -> bool:
        if not self._loaded:
            self.load()
        return self._pipeline is not None

    @property
    def model_version(self) -> str:
        if not self._loaded:
            self.load()
        if self._pipeline is not None:
            return str(self._metadata.get("model_version", "tfidf-logreg-experimental-v1"))
        return "rule-engine-fallback-v1"

    @property
    def metadata(self) -> Dict[str, Any]:
        if not self._loaded:
            self.load()
        return self._metadata

    async def predict_async(self, normalized_text: str) -> ClassificationResult:
        settings = get_settings()
        if settings.use_transformer_model and settings.hf_api_token.strip():
            hf_res = await self._predict_huggingface(normalized_text)
            if hf_res is not None:
                return hf_res
        return self.predict(normalized_text)

    async def _predict_huggingface(self, text: str) -> Optional[ClassificationResult]:
        settings = get_settings()
        endpoint = f"https://api-inference.huggingface.co/models/{settings.hf_model_name.strip()}"
        headers = {"Authorization": f"Bearer {settings.hf_api_token.strip()}"}
        payload = {
            "inputs": text[:1000],
            "parameters": {"candidate_labels": ["scam or phishing fraud", "legitimate safe message"]},
        }
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(endpoint, headers=headers, json=payload)
                if resp.status_code != 200:
                    logger.warning("Hugging Face API returned HTTP %s; falling back.", resp.status_code)
                    return None
                data = resp.json()
                labels = data.get("labels") or []
                scores = data.get("scores") or []
                if labels and scores and len(labels) == len(scores):
                    scam_prob = 0.0
                    for lbl, sc in zip(labels, scores):
                        if "scam" in str(lbl).lower() or "phish" in str(lbl).lower():
                            scam_prob = float(sc)
                            break
                    pred_label = "scam" if scam_prob >= 0.5 else "legitimate"
                    return ClassificationResult(
                        scam_probability=round(scam_prob, 4),
                        predicted_label=pred_label,
                        model_version=f"hf:{settings.hf_model_name.strip()}",
                        analysis_mode="transformer-hybrid (Hugging Face + Rule Engine)",
                        model_metadata={"provider": "huggingface-inference-api"},
                    )
        except Exception as exc:
            logger.warning("Hugging Face inference failed (%s); falling back.", type(exc).__name__)
        return None

    def predict(self, normalized_text: str) -> ClassificationResult:
        if not self._loaded:
            self.load()

        if self._pipeline is not None:
            try:
                proba = self._pipeline.predict_proba([normalized_text])[0]
                classes = list(self._pipeline.classes_)
                scam_idx = classes.index("scam") if "scam" in classes else 1
                scam_prob = float(proba[scam_idx])
                pred_label = "scam" if scam_prob >= 0.5 else "legitimate"
                return ClassificationResult(
                    scam_probability=round(scam_prob, 4),
                    predicted_label=pred_label,
                    model_version=self.model_version,
                    analysis_mode="ml-hybrid (TF-IDF + LogisticRegression + Rule Engine)",
                    model_metadata=self._metadata,
                )
            except Exception as exc:
                logger.warning("ML inference failed (%s); falling back to rules.", exc)

        return ClassificationResult(
            scam_probability=None,
            predicted_label=None,
            model_version="rule-engine-fallback-v1",
            analysis_mode="rule-engine-fallback (no trained model artifact loaded)",
            model_metadata={},
        )


classifier_instance = ScamClassifier()
