from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


LanguageOption = Literal["auto", "en", "te", "roman-te", "code-mixed"]
RiskLevel = Literal["LOW RISK", "SUSPICIOUS", "HIGH RISK"]


class IndicatorEvidence(BaseModel):
    phrase: str
    category: str
    tactic: str
    severity: Literal["low", "medium", "high"]
    reason: str
    reason_te: Optional[str] = None


class URLSummary(BaseModel):
    original_url: str
    actual_domain: str
    risk_level: RiskLevel
    risk_score: float
    reputation_status: str
    suspicious_indicators: List[str] = Field(default_factory=list)


class MessageAnalyzeRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    language: LanguageOption = "auto"
    store_history: bool = True


class MessageAnalyzeResponse(BaseModel):
    scan_id: Optional[str] = None
    classification: str
    risk_level: RiskLevel
    risk_score: float = Field(..., ge=0, le=100)
    confidence: Optional[float] = Field(default=None, ge=0, le=1)
    detected_language: str
    language_code: str
    language_confidence: float
    scam_category: str
    detected_categories: List[str] = Field(default_factory=list)
    tactics: List[str] = Field(default_factory=list)
    indicators: List[IndicatorEvidence] = Field(default_factory=list)
    extracted_urls: List[URLSummary] = Field(default_factory=list)
    impersonated_brands: List[str] = Field(default_factory=list)
    explanation: str
    explanation_te: str
    recommended_action: str
    recommended_action_te: str
    model_version: str
    analysis_mode: str
    saved_to_history: bool = False
    disclaimer: str = (
        "ScamShield AI is an assistance tool and cannot guarantee that any message or URL is completely safe."
    )
    metadata: Dict[str, Any] = Field(default_factory=dict)
