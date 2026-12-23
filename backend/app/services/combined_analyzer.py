from typing import List, Optional

from app.schemas.combined import CombinedAnalyzeResponse
from app.services.message_analyzer import analyze_message
from app.services.url_analyzer import analyze_url


async def analyze_combined(
    message: str,
    url: Optional[str] = None,
    language: str = "auto",
) -> CombinedAnalyzeResponse:
    msg_res = await analyze_message(message, language_hint=language)
    url_res = None

    clean_url = (url or "").strip()
    if not clean_url and msg_res.extracted_urls:
        clean_url = msg_res.extracted_urls[0].original_url

    if clean_url:
        url_res = await analyze_url(clean_url)

    # Fuse message + URL risk conservatively (high risk in either raises overall risk)
    if url_res is not None:
        base_score = 0.55 * msg_res.risk_score + 0.45 * url_res.risk_score
        peak = max(msg_res.risk_score, url_res.risk_score)
        overall_score = round(min(100.0, max(base_score, peak * 0.92)), 1)
    else:
        overall_score = msg_res.risk_score

    if overall_score >= 60 or msg_res.risk_level == "HIGH RISK" or (url_res and url_res.risk_level == "HIGH RISK"):
        overall_risk = "HIGH RISK"
        high_risk_warning = True
    elif overall_score >= 30 or msg_res.risk_level == "SUSPICIOUS" or (url_res and url_res.risk_level == "SUSPICIOUS"):
        overall_risk = "SUSPICIOUS"
        high_risk_warning = False
    else:
        overall_risk = "LOW RISK"
        high_risk_warning = False

    combined_tactics: List[str] = list(msg_res.tactics)
    if url_res and url_res.risk_level != "LOW RISK" and "Suspicious link usage" not in combined_tactics:
        combined_tactics.append("Suspicious link usage")

    evidence_summary: List[str] = [f"Message: \"{i.phrase}\" → {i.tactic}" for i in msg_res.indicators[:5]]
    if url_res:
        for ind in url_res.indicator_details[:5]:
            evidence_summary.append(f"Link ({url_res.actual_domain}): {ind.label}")

    parts = [f"Message risk is {msg_res.risk_level} ({msg_res.risk_score}/100)."]
    if url_res:
        parts.append(
            f"Link risk for '{url_res.actual_domain}' is {url_res.risk_level} ({url_res.risk_score}/100, "
            f"reputation: {url_res.reputation_status})."
        )
    if high_risk_warning:
        parts.append("Combined assessment indicates significant scam/phishing risk — DO NOT click or respond.")
    elif overall_risk == "SUSPICIOUS":
        parts.append("Verify independently through official channels before interacting.")
    else:
        parts.append("No major scam indicators detected, though no automated check guarantees 100% safety.")

    explanation = " ".join(parts)
    explanation_te = (
        f"మెసేజ్ రిస్క్: {msg_res.risk_level} ({msg_res.risk_score}/100). "
        + (f"లింక్ రిస్క్ ({url_res.actual_domain}): {url_res.risk_level} ({url_res.risk_score}/100). " if url_res else "")
        + (
            "ఇది అధిక ప్రమాదం కలిగిన మోసపూరిత ప్రయత్నం కావచ్చు — క్లిక్ చేయవద్దు, OTP/డబ్బు పంచుకోవద్దు."
            if high_risk_warning
            else "అధికారిక యాప్ లేదా వెబ్‌సైట్ ద్వారా ధృవీకరించిన తర్వాతే స్పందించండి."
        )
    )

    return CombinedAnalyzeResponse(
        overall_risk=overall_risk,  # type: ignore[arg-type]
        overall_score=overall_score,
        message_analysis=msg_res,
        url_analysis=url_res,
        combined_tactics=combined_tactics,
        evidence_summary=evidence_summary,
        explanation=explanation,
        explanation_te=explanation_te,
        recommended_action=msg_res.recommended_action if not url_res or msg_res.risk_score >= url_res.risk_score else url_res.recommended_action,
        recommended_action_te=msg_res.recommended_action_te if not url_res or msg_res.risk_score >= url_res.risk_score else url_res.recommended_action_te,
        high_risk_warning=high_risk_warning,
    )
