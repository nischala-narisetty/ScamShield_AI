from typing import Any, Dict, List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.core.logging import logger
from app.core.security import enforce_rate_limit, extract_bearer_token, redact_sensitive_for_log
from app.ml.classifier import classifier_instance
from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.combined import CombinedAnalyzeRequest, CombinedAnalyzeResponse
from app.schemas.message import MessageAnalyzeRequest, MessageAnalyzeResponse
from app.schemas.profile import (
    FeedbackCreateRequest,
    ProfileResponse,
    ProfileUpdateRequest,
    SavedReportCreateRequest,
)
from app.schemas.url import URLAnalyzeRequest, URLAnalyzeResponse
from app.services.chat_service import handle_chat
from app.services.combined_analyzer import analyze_combined
from app.services.local_db import local_db
from app.services.message_analyzer import analyze_message
from app.services.supabase_service import supabase_service
from app.services.url_analyzer import analyze_url


router = APIRouter(prefix="/api", tags=["ScamShield AI"])


# ------------------------------------------------------------------------------
# Local-mode Auth Request Schemas
# ------------------------------------------------------------------------------
class LocalRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=254)
    password: str = Field(..., min_length=8, max_length=128)
    preferred_language: Literal["auto", "en", "te", "roman-te", "code-mixed"] = "auto"
    age_range: Optional[str] = None
    occupation_category: Optional[str] = None


class LocalLoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=254)
    password: str = Field(..., min_length=1, max_length=128)


def _use_local() -> bool:
    return not supabase_service.is_configured


def _profile_to_response(profile: Dict[str, Any], email: Optional[str] = None) -> ProfileResponse:
    return ProfileResponse(
        id=profile["id"],
        email=email or profile.get("email"),
        full_name=profile.get("full_name", "User"),
        avatar_url=profile.get("avatar_url"),
        preferred_language=profile.get("preferred_language", "auto"),
        age_range=profile.get("age_range"),
        occupation_category=profile.get("occupation_category"),
        theme=profile.get("theme", "dark"),
        store_raw_messages=bool(profile.get("store_raw_messages", True)),
        email_notifications=bool(profile.get("email_notifications", True)),
        safety_alerts=bool(profile.get("safety_alerts", True)),
        created_at=profile.get("created_at"),
        updated_at=profile.get("updated_at"),
    )


async def _verify_optional_user(token: Optional[str]) -> Optional[Dict[str, Any]]:
    if not token:
        return None
    if _use_local():
        return local_db.verify_token(token)
    return await supabase_service.verify_user(token)


async def _require_auth(
    token: Optional[str] = Depends(extract_bearer_token),
) -> tuple[str, Dict[str, Any]]:
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Provide a valid Bearer token.",
        )
    user = await _verify_optional_user(token)
    if not user or not user.get("id"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session token.",
        )
    return token, user


async def _should_store_raw(token: str, user_id: str) -> bool:
    if _use_local():
        profile = local_db.get_profile(user_id)
    else:
        profile = await supabase_service.get_profile(token, user_id)
    if profile is None:
        return True
    return bool(profile.get("store_raw_messages", True))


async def _persist_scan(token: str, record: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    if _use_local():
        return local_db.insert_scan(record)
    return await supabase_service.insert_scan(token, record)


# ------------------------------------------------------------------------------
# Health
# ------------------------------------------------------------------------------
@router.get("/health")
async def health_check() -> Dict[str, Any]:
    settings = get_settings()
    ml_ready = classifier_instance.is_ml_available
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "auth_mode": "supabase" if settings.supabase_configured else "local-sqlite",
        "database_mode": "supabase-postgresql" if settings.supabase_configured else "local-sqlite",
        "ml_model_available": ml_ready,
        "model_version": classifier_instance.model_version,
        "analysis_mode": (
            "ml-hybrid (TF-IDF + LogisticRegression + Rule Engine)"
            if ml_ready
            else "rule-engine-fallback"
        ),
        "model_metadata": classifier_instance.metadata if ml_ready else None,
        "integrations": {
            "supabase_configured": settings.supabase_configured,
            "local_sqlite_active": not settings.supabase_configured,
            "google_safe_browsing_configured": settings.safe_browsing_configured,
            "llm_configured": settings.llm_configured,
            "transformer_enabled": settings.use_transformer_model,
        },
    }


# ------------------------------------------------------------------------------
# Local SQLite Authentication Endpoints
# ------------------------------------------------------------------------------
@router.post("/auth/register")
async def api_local_register(payload: LocalRegisterRequest, request: Request) -> Dict[str, Any]:
    enforce_rate_limit(request)
    if "@" not in payload.email or "." not in payload.email.split("@")[-1]:
        raise HTTPException(status_code=400, detail="Enter a valid email address.")
    try:
        return local_db.register_user(
            email=payload.email,
            password=payload.password,
            full_name=payload.full_name,
            preferred_language=payload.preferred_language,
            age_range=payload.age_range or None,
            occupation_category=payload.occupation_category or None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.post("/auth/login")
async def api_local_login(payload: LocalLoginRequest, request: Request) -> Dict[str, Any]:
    enforce_rate_limit(request)
    res = local_db.login_user(email=payload.email, password=payload.password)
    if not res:
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    return res


@router.post("/auth/logout")
async def api_local_logout(token: Optional[str] = Depends(extract_bearer_token)) -> Dict[str, Any]:
    if token and token.startswith("local_"):
        local_db.logout_token(token)
    return {"logged_out": True}


@router.get("/auth/me")
async def api_auth_me(
    auth: tuple[str, Dict[str, Any]] = Depends(_require_auth),
) -> Dict[str, Any]:
    token, user = auth
    profile = local_db.get_profile(user["id"]) if _use_local() else await supabase_service.ensure_profile(token, user)
    return {"user": user, "profile": _profile_to_response(profile, user.get("email")).model_dump() if profile else None}


# ------------------------------------------------------------------------------
# Analysis Endpoints
# ------------------------------------------------------------------------------
@router.post("/analyze-message", response_model=MessageAnalyzeResponse)
async def api_analyze_message(
    payload: MessageAnalyzeRequest,
    request: Request,
    token: Optional[str] = Depends(extract_bearer_token),
) -> MessageAnalyzeResponse:
    enforce_rate_limit(request)
    text = payload.message.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    logger.info("Analyzing message (len=%d, preview=%s)", len(text), redact_sensitive_for_log(text))
    result = await analyze_message(text, language_hint=payload.language)

    if payload.store_history and token:
        user = await _verify_optional_user(token)
        if user and user.get("id"):
            uid = user["id"]
            store_raw = await _should_store_raw(token, uid)
            inserted = await _persist_scan(
                token,
                {
                    "user_id": uid,
                    "scan_type": "message",
                    "message_text": text if store_raw else None,
                    "url": result.extracted_urls[0].original_url if (store_raw and result.extracted_urls) else None,
                    "raw_content_stored": store_raw,
                    "detected_language": result.detected_language,
                    "classification": result.classification,
                    "risk_level": result.risk_level,
                    "risk_score": result.risk_score,
                    "model_confidence": result.confidence,
                    "scam_category": result.scam_category,
                    "detected_tactics": result.tactics,
                    "indicators": [i.model_dump() for i in result.indicators],
                    "explanation": result.explanation,
                    "explanation_te": result.explanation_te,
                    "recommended_action": result.recommended_action,
                    "recommended_action_te": result.recommended_action_te,
                    "model_version": result.model_version,
                    "metadata": {
                        "analysis_mode": result.analysis_mode,
                        "extracted_urls": [u.model_dump() for u in result.extracted_urls],
                        "impersonated_brands": result.impersonated_brands,
                        "detected_categories": result.detected_categories,
                    },
                },
            )
            if inserted and inserted.get("id"):
                result.scan_id = str(inserted["id"])
                result.saved_to_history = True

    return result


@router.post("/analyze-url", response_model=URLAnalyzeResponse)
async def api_analyze_url(
    payload: URLAnalyzeRequest,
    request: Request,
    token: Optional[str] = Depends(extract_bearer_token),
) -> URLAnalyzeResponse:
    enforce_rate_limit(request)
    raw_url = payload.url.strip()
    if not raw_url:
        raise HTTPException(status_code=400, detail="URL cannot be empty.")

    result = await analyze_url(raw_url)

    if payload.store_history and token:
        user = await _verify_optional_user(token)
        if user and user.get("id"):
            uid = user["id"]
            store_raw = await _should_store_raw(token, uid)
            inserted = await _persist_scan(
                token,
                {
                    "user_id": uid,
                    "scan_type": "url",
                    "message_text": None,
                    "url": result.normalized_url if store_raw else result.actual_domain,
                    "raw_content_stored": store_raw,
                    "detected_language": "URL",
                    "classification": "Potential Phishing Link" if result.risk_level == "HIGH RISK" else (
                        "Suspicious Link" if result.risk_level == "SUSPICIOUS" else "No major scam indicators detected"
                    ),
                    "risk_level": result.risk_level,
                    "risk_score": result.risk_score,
                    "model_confidence": None,
                    "scam_category": "Phishing" if result.risk_level != "LOW RISK" else "None detected",
                    "detected_tactics": ["Suspicious link usage"] if result.risk_level != "LOW RISK" else [],
                    "indicators": [
                        {
                            "phrase": ind.label,
                            "category": "Phishing",
                            "tactic": "Suspicious link usage",
                            "severity": ind.severity,
                            "reason": ind.detail,
                        }
                        for ind in result.indicator_details
                    ],
                    "explanation": result.explanation,
                    "explanation_te": result.explanation_te,
                    "recommended_action": result.recommended_action,
                    "recommended_action_te": result.recommended_action_te,
                    "model_version": "url-analyzer-v1",
                    "metadata": {
                        "actual_domain": result.actual_domain,
                        "reputation_status": result.reputation_status,
                        "reputation_provider": result.reputation_provider,
                        "is_https": result.is_https,
                        "impersonated_brands": result.impersonated_brands,
                    },
                },
            )
            if inserted and inserted.get("id"):
                result.scan_id = str(inserted["id"])
                result.saved_to_history = True

    return result


@router.post("/analyze-combined", response_model=CombinedAnalyzeResponse)
async def api_analyze_combined(
    payload: CombinedAnalyzeRequest,
    request: Request,
    token: Optional[str] = Depends(extract_bearer_token),
) -> CombinedAnalyzeResponse:
    enforce_rate_limit(request)
    msg = payload.message.strip()
    if not msg:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    result = await analyze_combined(msg, url=payload.url, language=payload.language)

    if payload.store_history and token:
        user = await _verify_optional_user(token)
        if user and user.get("id"):
            uid = user["id"]
            store_raw = await _should_store_raw(token, uid)
            inserted = await _persist_scan(
                token,
                {
                    "user_id": uid,
                    "scan_type": "combined",
                    "message_text": msg if store_raw else None,
                    "url": (result.url_analysis.normalized_url if result.url_analysis else None) if store_raw else None,
                    "raw_content_stored": store_raw,
                    "detected_language": result.message_analysis.detected_language,
                    "classification": "Potential Scam" if result.overall_risk == "HIGH RISK" else (
                        "Suspicious Message" if result.overall_risk == "SUSPICIOUS" else "No major scam indicators detected"
                    ),
                    "risk_level": result.overall_risk,
                    "risk_score": result.overall_score,
                    "model_confidence": result.message_analysis.confidence,
                    "scam_category": result.message_analysis.scam_category,
                    "detected_tactics": result.combined_tactics,
                    "indicators": [i.model_dump() for i in result.message_analysis.indicators],
                    "explanation": result.explanation,
                    "explanation_te": result.explanation_te,
                    "recommended_action": result.recommended_action,
                    "recommended_action_te": result.recommended_action_te,
                    "model_version": f"{result.message_analysis.model_version}+url-v1",
                    "metadata": {
                        "message_risk": result.message_analysis.risk_level,
                        "message_score": result.message_analysis.risk_score,
                        "url_risk": result.url_analysis.risk_level if result.url_analysis else None,
                        "url_score": result.url_analysis.risk_score if result.url_analysis else None,
                        "actual_domain": result.url_analysis.actual_domain if result.url_analysis else None,
                        "reputation_status": result.url_analysis.reputation_status if result.url_analysis else None,
                    },
                },
            )
            if inserted and inserted.get("id"):
                result.scan_id = str(inserted["id"])
                result.saved_to_history = True

    return result


# ------------------------------------------------------------------------------
# Chat Endpoints
# ------------------------------------------------------------------------------
@router.post("/chat", response_model=ChatResponse)
async def api_chat(
    payload: ChatRequest,
    request: Request,
    token: Optional[str] = Depends(extract_bearer_token),
) -> ChatResponse:
    enforce_rate_limit(request)
    msg = payload.message.strip()
    if not msg:
        raise HTTPException(status_code=400, detail="Chat message cannot be empty.")

    res = await handle_chat(
        message=msg,
        language=payload.language,
        mode=payload.mode,
        scan_context=payload.scan_context,
        session_id=payload.session_id,
    )

    if _use_local() and token:
        user = local_db.verify_token(token)
        if user and user.get("id"):
            sid = local_db.save_chat_turn(
                user_id=user["id"],
                user_message=msg,
                assistant_message=res.assistant_response,
                response_type=res.response_type,
                mode=payload.mode,
                session_id=payload.session_id,
            )
            res.session_id = sid

    return res


@router.get("/chat-history")
async def api_get_chat_history(
    auth: tuple[str, Dict[str, Any]] = Depends(_require_auth),
) -> Dict[str, Any]:
    _, user = auth
    if _use_local():
        return local_db.get_latest_chat(user["id"])
    return {"session_id": None, "messages": []}


@router.delete("/chat-history")
async def api_clear_chat_history(
    auth: tuple[str, Dict[str, Any]] = Depends(_require_auth),
) -> Dict[str, Any]:
    _, user = auth
    if _use_local():
        local_db.clear_chat(user["id"])
    return {"cleared": True}


# ------------------------------------------------------------------------------
# Scan History Endpoints
# ------------------------------------------------------------------------------
@router.get("/history")
async def api_get_history(
    limit: int = Query(default=200, ge=1, le=500),
    risk_level: Optional[str] = Query(default=None),
    scan_type: Optional[str] = Query(default=None),
    auth: tuple[str, Dict[str, Any]] = Depends(_require_auth),
) -> Dict[str, Any]:
    token, user = auth
    if _use_local():
        rows = local_db.list_scans(user["id"], limit=limit, risk_level=risk_level, scan_type=scan_type)
    else:
        rows = await supabase_service.list_scans(
            token, user["id"], limit=limit, risk_level=risk_level, scan_type=scan_type
        )
    return {"scans": rows, "count": len(rows)}


@router.get("/history/{scan_id}")
async def api_get_scan_detail(
    scan_id: str,
    auth: tuple[str, Dict[str, Any]] = Depends(_require_auth),
) -> Dict[str, Any]:
    token, user = auth
    if _use_local():
        row = local_db.get_scan(user["id"], scan_id)
    else:
        rows = await supabase_service.list_scans(token, user["id"], limit=500)
        row = next((r for r in rows if r.get("id") == scan_id), None)
    if not row:
        raise HTTPException(status_code=404, detail="Scan record not found.")
    return row


@router.delete("/history/{scan_id}")
async def api_delete_scan(
    scan_id: str,
    auth: tuple[str, Dict[str, Any]] = Depends(_require_auth),
) -> Dict[str, Any]:
    token, user = auth
    ok = (
        local_db.delete_scan(user["id"], scan_id)
        if _use_local()
        else await supabase_service.delete_scan(token, user["id"], scan_id)
    )
    if not ok:
        raise HTTPException(status_code=404, detail="Scan record not found or could not be deleted.")
    return {"deleted": True, "scan_id": scan_id}


@router.delete("/history")
async def api_delete_all_scans(
    auth: tuple[str, Dict[str, Any]] = Depends(_require_auth),
) -> Dict[str, Any]:
    token, user = auth
    ok = (
        local_db.delete_all_scans(user["id"])
        if _use_local()
        else await supabase_service.delete_all_scans(token, user["id"])
    )
    if not ok:
        raise HTTPException(status_code=500, detail="Failed to clear scan history.")
    return {"deleted_all": True}


# ------------------------------------------------------------------------------
# Profile & Account Endpoints
# ------------------------------------------------------------------------------
@router.get("/profile", response_model=ProfileResponse)
async def api_get_profile(
    auth: tuple[str, Dict[str, Any]] = Depends(_require_auth),
) -> ProfileResponse:
    token, user = auth
    profile = (
        local_db.get_profile(user["id"])
        if _use_local()
        else await supabase_service.ensure_profile(token, user)
    )
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found.")
    return _profile_to_response(profile, user.get("email"))


@router.put("/profile", response_model=ProfileResponse)
async def api_update_profile(
    payload: ProfileUpdateRequest,
    auth: tuple[str, Dict[str, Any]] = Depends(_require_auth),
) -> ProfileResponse:
    token, user = auth
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return await api_get_profile(auth)
    updated = (
        local_db.update_profile(user["id"], updates)
        if _use_local()
        else await supabase_service.update_profile(token, user["id"], updates)
    )
    if not updated:
        raise HTTPException(status_code=400, detail="Could not update profile.")
    return _profile_to_response(updated, user.get("email"))


@router.delete("/account")
async def api_delete_account(
    auth: tuple[str, Dict[str, Any]] = Depends(_require_auth),
) -> Dict[str, Any]:
    _, user = auth
    if _use_local():
        ok = local_db.delete_user_account(user["id"])
        if not ok:
            raise HTTPException(status_code=404, detail="Account not found.")
        return {"deleted": True}

    ok = await supabase_service.delete_user_account(user["id"])
    if not ok:
        raise HTTPException(
            status_code=503,
            detail=(
                "Account deletion requires SUPABASE_SERVICE_ROLE_KEY to be configured on the backend server. "
                "Your scan history can still be cleared from Settings."
            ),
        )
    return {"deleted": True}


# ------------------------------------------------------------------------------
# Saved Reports & Feedback Endpoints
# ------------------------------------------------------------------------------
@router.get("/saved-reports")
async def api_list_saved_reports(
    auth: tuple[str, Dict[str, Any]] = Depends(_require_auth),
) -> Dict[str, Any]:
    _, user = auth
    if _use_local():
        rows = local_db.list_saved_reports(user["id"])
        return {"reports": rows, "count": len(rows)}
    return {"reports": [], "count": 0}


@router.post("/saved-reports")
async def api_save_report(
    payload: SavedReportCreateRequest,
    auth: tuple[str, Dict[str, Any]] = Depends(_require_auth),
) -> Dict[str, Any]:
    token, user = auth
    if _use_local():
        saved = local_db.save_report(
            user_id=user["id"],
            scan_id=payload.scan_id,
            report_title=payload.report_title.strip(),
            notes=payload.notes,
        )
    else:
        saved = await supabase_service.save_report(
            token,
            {
                "user_id": user["id"],
                "scan_id": payload.scan_id,
                "report_title": payload.report_title.strip(),
                "notes": payload.notes,
            },
        )
    if not saved:
        raise HTTPException(status_code=400, detail="Could not save report (it may already be saved).")
    return saved


@router.delete("/saved-reports/{report_id}")
async def api_delete_saved_report(
    report_id: str,
    auth: tuple[str, Dict[str, Any]] = Depends(_require_auth),
) -> Dict[str, Any]:
    _, user = auth
    if _use_local():
        ok = local_db.delete_saved_report(user["id"], report_id)
        if not ok:
            raise HTTPException(status_code=404, detail="Saved report not found.")
        return {"deleted": True}
    raise HTTPException(status_code=400, detail="Use Supabase client in cloud mode.")


@router.post("/feedback")
async def api_submit_feedback(
    payload: FeedbackCreateRequest,
    auth: tuple[str, Dict[str, Any]] = Depends(_require_auth),
) -> Dict[str, Any]:
    token, user = auth
    if _use_local():
        return local_db.insert_feedback(
            user_id=user["id"],
            feedback_type=payload.feedback_type,
            scan_id=payload.scan_id,
            corrected_label=payload.corrected_label,
            comment=payload.comment,
        )
    created = await supabase_service.insert_feedback(
        token,
        {
            "user_id": user["id"],
            "scan_id": payload.scan_id,
            "feedback_type": payload.feedback_type,
            "corrected_label": payload.corrected_label,
            "comment": payload.comment,
        },
    )
    if not created:
        raise HTTPException(status_code=400, detail="Could not submit feedback.")
    return created
