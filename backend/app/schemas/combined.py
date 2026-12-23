from typing import List, Literal, Optional
from pydantic import BaseModel, Field

from app.schemas.message import MessageAnalyzeResponse
from app.schemas.url import URLAnalyzeResponse


RiskLevel = Literal["LOW RISK", "SUSPICIOUS", "HIGH RISK"]


class CombinedAnalyzeRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    url: Optional[str] = Field(default=None, max_length=2048)
    language: Literal["auto", "en", "te", "roman-te", "code-mixed"] = "auto"
    store_history: bool = True


class CombinedAnalyzeResponse(BaseModel):
    scan_id: Optional[str] = None
    overall_risk: RiskLevel
    overall_score: float = Field(..., ge=0, le=100)
    message_analysis: MessageAnalyzeResponse
    url_analysis: Optional[URLAnalyzeResponse] = None
    combined_tactics: List[str] = Field(default_factory=list)
    evidence_summary: List[str] = Field(default_factory=list)
    explanation: str
    explanation_te: str
    recommended_action: str
    recommended_action_te: str
    high_risk_warning: bool = False
    saved_to_history: bool = False
    disclaimer: str = (
        "ScamShield AI is an assistance tool and cannot guarantee that any message or URL is completely safe."
    )
