from typing import List

from app.ml.classifier import classifier_instance
from app.ml.indicators import analyze_indicators, is_defensive_context
from app.schemas.message import MessageAnalyzeResponse, URLSummary
from app.services.url_analyzer import analyze_url
from app.utils.text_preprocessing import preprocess_message


async def analyze_message(message: str, language_hint: str = "auto") -> MessageAnalyzeResponse:
    """
    Full ScamShield AI analysis pipeline:
      1. Text preprocessing & Unicode normalization (Telugu-preserving)
      2. Language & script detection (EN / TE / Roman TE / Code-Mixed)
      3. ML scam classification (if trained artifact loaded) or honest fallback
      4. Bilingual indicator, intent category & tactic extraction
      5. Embedded URL analysis (static + Safe Browsing if configured)
      6. Evidence-based risk fusion & bilingual explanations (EN + TE)
    """
    prep = preprocess_message(message, language_hint=language_hint)
    indicators, rule_score, categories, tactics = analyze_indicators(
        prep.normalized_text,
        prep.lower_normalized,
    )
    ml_res = await classifier_instance.predict_async(prep.lower_normalized)

    # Analyze extracted URLs
    url_summaries: List[URLSummary] = []
    max_url_score = 0.0
    impersonated_brands: List[str] = []
    for raw_url in prep.extracted_urls[:5]:
        u_res = await analyze_url(raw_url)
        url_summaries.append(
            URLSummary(
                original_url=u_res.original_url,
                actual_domain=u_res.actual_domain,
                risk_level=u_res.risk_level,
                risk_score=u_res.risk_score,
                reputation_status=u_res.reputation_status,
                suspicious_indicators=u_res.suspicious_indicators,
            )
        )
        max_url_score = max(max_url_score, u_res.risk_score)
        for b in u_res.impersonated_brands:
            if b not in impersonated_brands:
                impersonated_brands.append(b)
        if u_res.risk_level in ("SUSPICIOUS", "HIGH RISK") and "Suspicious link usage" not in tactics:
            tactics.append("Suspicious link usage")

    # Fuse rule score, URL risk, and optional ML probability
    defensive = is_defensive_context(prep.normalized_text)
    if ml_res.scam_probability is not None:
        ml_score = ml_res.scam_probability * 100.0
        # Weighted ensemble: combine ML + rule evidence, keeping strong URL/OTP signals dominant
        combined_score = 0.45 * ml_score + 0.55 * rule_score
        if defensive and rule_score < 20:
            # Avoid false positives on genuine bank safety tips mentioning "OTP"
            combined_score = min(combined_score, 26.0)
        if max_url_score >= 60:
            combined_score = max(combined_score, 0.4 * combined_score + 0.6 * max_url_score)
        elif max_url_score >= 25:
            combined_score = max(combined_score, min(combined_score + 12.0, max_url_score + 15.0))
        if rule_score >= 60:
            combined_score = max(combined_score, rule_score * 0.92)
    else:
        combined_score = max(rule_score, max_url_score * 0.95)
        if rule_score >= 20 and max_url_score >= 25:
            combined_score = min(100.0, rule_score + max_url_score * 0.35)

    # Slight boost when hidden zero-width obfuscation characters were stripped
    if prep.zero_width_removed >= 2:
        combined_score = min(100.0, combined_score + 8.0)

    risk_score = round(min(100.0, max(0.0, combined_score)), 1)

    if risk_score >= 60:
        risk_level = "HIGH RISK"
        classification = "Potential Scam"
    elif risk_score >= 30:
        risk_level = "SUSPICIOUS"
        classification = "Suspicious Message"
    else:
        risk_level = "LOW RISK"
        classification = "No major scam indicators detected"

    # Choose primary scam category
    if risk_level == "LOW RISK":
        primary_category = "None detected"
        if not categories:
            categories = []
    else:
        if categories:
            primary_category = categories[0]
        elif max_url_score >= 40:
            primary_category = "Phishing"
            categories = ["Phishing"]
        else:
            primary_category = "Other suspicious activity"
            categories = ["Other suspicious activity"]

    # Build grounded, evidence-based explanations (English & Telugu)
    if risk_level == "HIGH RISK":
        evidence_snippets = [f'"{ind.phrase}" ({ind.tactic})' for ind in indicators[:4]]
        ev_text = ", ".join(evidence_snippets)
        url_note = (
            f" It also includes a suspicious link pointing to '{url_summaries[0].actual_domain}'."
            if url_summaries and url_summaries[0].risk_level != "LOW RISK"
            else ""
        )
        explanation = (
            f"This message shows strong warning indicators of {primary_category}. "
            + (f"Evidence detected in the message: {ev_text}." if ev_text else "Multiple risk signals were detected.")
            + url_note
            + " Scammers commonly combine urgency, threats, or rewards to push recipients into acting before verifying."
        )
        explanation_te = (
            f"ఈ మెసేజ్‌లో {primary_category} కు సంబంధించిన తీవ్రమైన హెచ్చరిక సూచనలు కనిపిస్తున్నాయి. "
            + (f"గుర్తించిన పదాలు: {', '.join(f'\"{i.phrase}\"' for i in indicators[:3])}. " if indicators else "")
            + "అత్యవసర ఒత్తిడి, భయం లేదా ఆశ చూపి OTP/లింక్/డబ్బు పొందేందుకు ప్రయత్నిస్తున్నట్లు అనిపిస్తోంది."
        )
        rec = (
            "Do NOT click links, share OTP/PIN/CVV, install remote-access apps, or transfer money. "
            "Verify independently via the official bank app or helpline. "
            "If you already lost money or shared credentials in India, contact your bank immediately, call 1930, or report at cybercrime.gov.in."
        )
        rec_te = (
            "ఈ లింక్‌లను క్లిక్ చేయవద్దు, OTP/PIN/CVV చెప్పవద్దు, రిమోట్ యాప్‌లు ఇన్‌స్టాల్ చేయవద్దు మరియు డబ్బు పంపవద్దు. "
            "అధికారిక యాప్ లేదా హెల్ప్‌లైన్ ద్వారా మాత్రమే తనిఖీ చేయండి. "
            "మీరు ఇప్పటికే డబ్బు కోల్పోతే వెంటనే మీ బ్యాంకుకు కాల్ చేయండి, 1930 కు డయల్ చేయండి లేదా cybercrime.gov.in లో ఫిర్యాదు చేయండి."
        )
    elif risk_level == "SUSPICIOUS":
        evidence_snippets = [f'"{ind.phrase}" ({ind.tactic})' for ind in indicators[:3]]
        explanation = (
            f"This message contains suspicious cues associated with {primary_category}. "
            + (f"Detected phrases: {', '.join(evidence_snippets)}. " if evidence_snippets else "")
            + "Pause and verify the sender independently before clicking links or sharing any information."
        )
        explanation_te = (
            "ఈ మెసేజ్‌లో కొన్ని అనుమానాస్పద సూచనలు ఉన్నాయి. "
            "ఏదైనా లింక్ క్లిక్ చేయడానికి లేదా వివరాలు ఇవ్వడానికి ముందు అధికారిక మార్గాల ద్వారా పంపినవారిని ధృవీకరించండి."
        )
        rec = (
            "Treat this message with caution. Do not respond directly with personal details or open embedded links. "
            "Check directly inside the official service app or call a verified customer care number."
        )
        rec_te = (
            "జాగ్రత్తగా ఉండండి. ఈ మెసేజ్‌కు వ్యక్తిగత వివరాలతో సమాధానం ఇవ్వవద్దు. "
            "అధికారిక యాప్ లేదా ధృవీకరించిన కస్టమర్ కేర్ నంబర్ ద్వారా మాత్రమే నిర్ధారించుకోండి."
        )
    else:
        explanation = (
            "No major scam indicators detected in the message text or extracted links. "
            + (
                "Educational or defensive safety wording was recognized (e.g., warning not to share OTPs). "
                if defensive
                else ""
            )
            + "However, automated analysis cannot guarantee that any message is completely safe—stay cautious with unexpected requests."
        )
        explanation_te = (
            "ఈ మెసేజ్‌లో పెద్ద ప్రమాద సూచనలు కనిపించలేదు. "
            "అయినప్పటికీ, ఆటోమేటెడ్ విశ్లేషణ 100% భద్రతను హామీ ఇవ్వలేదు—అనుమానాస్పద అభ్యర్థనల విషయంలో ఎల్లప్పుడూ జాగ్రత్తగా ఉండండి."
        )
        rec = (
            "No immediate high-risk indicators found. Continue to follow safe habits: never share OTPs, UPI PINs, "
            "or passwords, and verify unexpected financial or account requests directly with the sender."
        )
        rec_te = (
            "తక్షణ ప్రమాద సూచనలు కనిపించలేదు. అయినా OTP, UPI PIN లేదా పాస్‌వర్డ్ ఎవరికీ చెప్పకండి మరియు ఆర్థిక అభ్యర్థనలను నేరుగా ధృవీకరించండి."
        )

    return MessageAnalyzeResponse(
        classification=classification,
        risk_level=risk_level,  # type: ignore[arg-type]
        risk_score=risk_score,
        confidence=ml_res.scam_probability if ml_res.scam_probability is not None else None,
        detected_language=prep.detected_language,
        language_code=prep.language_code,
        language_confidence=prep.language_confidence,
        scam_category=primary_category,
        detected_categories=categories,
        tactics=tactics,
        indicators=indicators,
        extracted_urls=url_summaries,
        impersonated_brands=impersonated_brands,
        explanation=explanation,
        explanation_te=explanation_te,
        recommended_action=rec,
        recommended_action_te=rec_te,
        model_version=ml_res.model_version,
        analysis_mode=ml_res.analysis_mode,
        metadata={
            "telugu_ratio": prep.telugu_ratio,
            "roman_telugu_hits": prep.roman_telugu_hits,
            "rule_score": rule_score,
            "ml_score": round(ml_res.scam_probability * 100, 1) if ml_res.scam_probability is not None else None,
            "max_url_score": max_url_score,
            "zero_width_removed": prep.zero_width_removed,
            "defensive_context": defensive,
            "dataset_note": ml_res.model_metadata.get("dataset_note") if ml_res.model_metadata else None,
        },
    )
