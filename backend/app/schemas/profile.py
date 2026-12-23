from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    avatar_url: Optional[str] = Field(default=None, max_length=500)
    preferred_language: Optional[Literal["auto", "en", "te", "roman-te", "code-mixed"]] = None
    age_range: Optional[Literal["13-17", "18-24", "25-34", "35-44", "45-54", "55-64", "65+"]] = None
    occupation_category: Optional[
        Literal[
            "student", "salaried_employee", "business_owner", "homemaker",
            "retired", "freelancer", "public_sector", "other",
        ]
    ] = None
    theme: Optional[Literal["dark", "light", "system"]] = None
    store_raw_messages: Optional[bool] = None
    email_notifications: Optional[bool] = None
    safety_alerts: Optional[bool] = None


class ProfileResponse(BaseModel):
    id: str
    email: Optional[str] = None
    full_name: str
    avatar_url: Optional[str] = None
    preferred_language: str
    age_range: Optional[str] = None
    occupation_category: Optional[str] = None
    theme: str
    store_raw_messages: bool
    email_notifications: bool
    safety_alerts: bool
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class ScanRecord(BaseModel):
    id: str
    user_id: str
    scan_type: str
    message_text: Optional[str] = None
    url: Optional[str] = None
    raw_content_stored: bool = True
    detected_language: str
    classification: str
    risk_level: str
    risk_score: float
    model_confidence: Optional[float] = None
    scam_category: str
    detected_tactics: List[str] = Field(default_factory=list)
    indicators: List[Dict[str, Any]] = Field(default_factory=list)
    explanation: str
    explanation_te: Optional[str] = None
    recommended_action: str
    recommended_action_te: Optional[str] = None
    model_version: str
    created_at: str


class SavedReportCreateRequest(BaseModel):
    scan_id: str
    report_title: str = Field(..., min_length=1, max_length=200)
    notes: Optional[str] = Field(default=None, max_length=1000)


class FeedbackCreateRequest(BaseModel):
    scan_id: Optional[str] = None
    feedback_type: Literal["false_positive", "false_negative", "helpful", "issue", "other"]
    corrected_label: Optional[Literal["scam", "suspicious", "legitimate"]] = None
    comment: Optional[str] = Field(default=None, max_length=1000)
