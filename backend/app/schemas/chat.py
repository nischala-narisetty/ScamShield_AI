from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=3000)
    language: Literal["auto", "en", "te", "roman-te", "code-mixed"] = "auto"
    mode: Literal["safety", "link"] = "safety"
    scan_context: Optional[Dict[str, Any]] = None
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    assistant_response: str
    language: str
    response_type: str  # "llm" or "local-safety-fallback"
    model_used: str
    session_id: Optional[str] = None
    structured_link_report: Optional[Dict[str, Any]] = None
    safety_tips: List[str] = Field(default_factory=list)
    disclaimer: str = (
        "This assistant provides cyber safety guidance and cannot guarantee any message or link is safe. "
        "For active financial fraud in India, call 1930 or visit cybercrime.gov.in."
    )
