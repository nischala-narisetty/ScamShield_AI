from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


RiskLevel = Literal["LOW RISK", "SUSPICIOUS", "HIGH RISK"]


class URLAnalyzeRequest(BaseModel):
    url: str = Field(..., min_length=1, max_length=2048)
    store_history: bool = True


class URLIndicator(BaseModel):
    code: str
    label: str
    severity: Literal["low", "medium", "high"]
    detail: str


class URLAnalyzeResponse(BaseModel):
    scan_id: Optional[str] = None
    original_url: str
    normalized_url: str
    scheme: str
    hostname: str
    subdomain: str
    actual_domain: str
    tld: str
    port: Optional[int] = None
    is_https: bool
    https_note: str
    is_shortener: bool
    is_ip_address: bool
    risk_level: RiskLevel
    risk_score: float = Field(..., ge=0, le=100)
    reputation_status: str
    reputation_provider: str
    reputation_details: Optional[str] = None
    impersonated_brands: List[str] = Field(default_factory=list)
    suspicious_indicators: List[str] = Field(default_factory=list)
    indicator_details: List[URLIndicator] = Field(default_factory=list)
    explanation: str
    explanation_te: str
    recommended_action: str
    recommended_action_te: str
    saved_to_history: bool = False
    disclaimer: str = (
        "Not being listed by a threat reputation service does not guarantee a website is safe."
    )
    metadata: Dict[str, Any] = Field(default_factory=dict)
