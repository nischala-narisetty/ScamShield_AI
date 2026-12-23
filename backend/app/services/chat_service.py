import re
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import get_settings
from app.core.logging import logger
from app.schemas.chat import ChatResponse
from app.services.message_analyzer import analyze_message
from app.services.url_analyzer import analyze_url
from app.utils.text_preprocessing import detect_language_and_script, extract_urls


_SYSTEM_PROMPT = """You are ScamShield AI's Cyber Safety Assistant, helping users in India understand scams in English, Telugu script, Roman Telugu, and Telugu-English code-mixed text.

Strict safety rules:
1. Never ask users to share OTPs, UPI PINs, CVVs, passwords, Aadhaar numbers, or bank credentials.
2. Never instruct users to click suspicious links.
3. Never guarantee that any message, caller, or website is 100% safe.
4. For active financial fraud in India, advise contacting their bank immediately and reporting via official Indian cybercrime channels: helpline 1930 or cybercrime.gov.in. Do not invent other government phone numbers or links.
5. Keep guidance clear, empathetic, practical, and concise. Reply in the user's preferred language (English, Telugu script, or Roman Telugu)."""


def _wants_telugu(message: str, language_hint: str) -> str:
    if language_hint in ("te", "roman-te", "en", "code-mixed"):
        return language_hint
    detected = detect_language_and_script(message)
    return detected["code"]


async def _call_external_llm(
    message: str,
    lang: str,
    mode: str,
    scan_context: Optional[Dict[str, Any]],
) -> Optional[str]:
    settings = get_settings()
    if not settings.llm_configured:
        return None

    context_block = ""
    if scan_context:
        safe_keys = (
            "classification", "risk_level", "risk_score", "scam_category",
            "tactics", "actual_domain", "reputation_status", "explanation",
        )
        filtered = {k: scan_context.get(k) for k in safe_keys if scan_context.get(k) is not None}
        context_block = f"\n\nLatest scan context (for explanation only): {filtered}"

    user_prompt = (
        f"[Mode: {mode} | Preferred Language: {lang}]\n"
        f"User question: {message}{context_block}"
    )

    url = settings.llm_base_url.rstrip("/") + "/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.llm_api_key.strip()}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.llm_model,
        "messages": [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.3,
        "max_tokens": 550,
    }

    try:
        async with httpx.AsyncClient(timeout=18.0) as client:
            resp = await client.post(url, headers=headers, json=payload)
            if resp.status_code != 200:
                logger.warning("External LLM returned HTTP %s; using local fallback.", resp.status_code)
                return None
            data = resp.json()
            choices = data.get("choices") or []
            if choices and choices[0].get("message", {}).get("content"):
                return str(choices[0]["message"]["content"]).strip()
    except Exception as exc:
        logger.warning("External LLM request failed (%s); using local fallback.", type(exc).__name__)
    return None


def _format_link_report_text(report: Dict[str, Any], lang: str) -> str:
    if lang == "te":
        lines = [
            f"లింక్ విశ్లేషణ నివేదిక ({report['risk_level']} - {report['risk_score']}/100)",
            f"• అసలు రిజిస్టర్డ్ డొమైన్: {report['actual_domain']}",
            f"• HTTPS: {'ఉంది (కానీ ఇది వెబ్‌సైట్ నిజమైనదని నిరూపించదు)' if report['is_https'] else 'లేదు (అసురక్షిత HTTP కనెక్షన్)'}",
            f"• రిప్యుటేషన్ స్థితి: {report['reputation_status']}",
        ]
        if report["suspicious_indicators"]:
            lines.append("• గుర్తించిన సూచనలు: " + ", ".join(report["suspicious_indicators"]))
        lines.append(f"\nవివరణ: {report['explanation_te']}")
        lines.append(f"సిఫార్సు: {report['recommended_action_te']}")
        return "\n".join(lines)

    lines = [
        f"Link Verification Report — {report['risk_level']} ({report['risk_score']}/100)",
        f"• Actual registered domain: {report['actual_domain']}",
        f"• Protocol: {report['scheme'].upper()} — {report['https_note']}",
        f"• Reputation status: {report['reputation_status']} ({report['reputation_provider']})",
    ]
    if report["impersonated_brands"]:
        lines.append("• Possible brand impersonation clues: " + ", ".join(report["impersonated_brands"]))
    if report["suspicious_indicators"]:
        lines.append("• Structural indicators: " + ", ".join(report["suspicious_indicators"]))
    lines.append(f"\nExplanation: {report['explanation']}")
    lines.append(f"Recommended step: {report['recommended_action']}")
    return "\n".join(lines)


async def _local_safety_fallback(
    message: str,
    lang: str,
    mode: str,
    scan_context: Optional[Dict[str, Any]],
    precomputed_link_report: Optional[Dict[str, Any]] = None,
) -> tuple[str, Optional[Dict[str, Any]], List[str]]:
    """
    Transparent local intent-based safety fallback (NOT a generative LLM).
    Provides real URL parsing, message analysis, and verified Indian cyber safety guidance.
    """
    lower = message.lower()
    urls = extract_urls(message)
    # Also detect bare domains pasted into Link Verification mode
    if mode == "link" and not urls:
        domain_match = re.search(r"\b([a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}(?:/[^\s]*)?", message)
        if domain_match:
            urls = ["http://" + domain_match.group(0)]

    # 1. Reuse precomputed link report (avoids double Safe Browsing API calls) or inspect URL once
    if precomputed_link_report is not None:
        return (
            _format_link_report_text(precomputed_link_report, lang),
            precomputed_link_report,
            [
                "Verify the actual registered domain before the first single slash (/).",
                "Remember: HTTPS only encrypts the connection — phishing sites also use HTTPS.",
                "Never enter OTPs, UPI PINs, or banking passwords from a link received via SMS or WhatsApp.",
            ],
        )

    if urls and (mode == "link" or any(w in lower for w in ("link", "url", "trust", "genuine", "safe", "website", "open", "click"))):
        u_res = await analyze_url(urls[0])
        report_dict = u_res.model_dump()
        return (
            _format_link_report_text(report_dict, lang),
            report_dict,
            [
                "Verify the actual registered domain before the first single slash (/).",
                "Remember: HTTPS only encrypts the connection — phishing sites also use HTTPS.",
                "Never enter OTPs, UPI PINs, or banking passwords from a link received via SMS or WhatsApp.",
            ],
        )

    # 2. If user pasted a brand-new full suspicious message (with URL or multi-clause scam text),
    #    run the real message analyzer BEFORE generic keyword Q&A!
    looks_like_pasted_message = bool(urls) or (
        len(message.strip()) >= 45
        and any(
            kw in lower
            for kw in ("kyc", "lottery", "cashback", "block avuthundi", "account", "బ్లాక్", "లాటరీ", "click", "verify", "reward")
        )
    )
    if looks_like_pasted_message and not any(
        q in lower for q in ("lost money", "clicked", "opened link", "link click chesa", "report", "complaint")
    ):
        msg_res = await analyze_message(message, language_hint=lang)
        if lang == "te":
            reply = (
                f"మెసేజ్ విశ్లేషణ: **{msg_res.risk_level}** ({msg_res.risk_score}/100) — {msg_res.scam_category}\n\n"
                f"{msg_res.explanation_te}\n\n"
                f"సిఫార్సు: {msg_res.recommended_action_te}"
            )
        else:
            reply = (
                f"Quick ScamShield Analysis: **{msg_res.risk_level}** ({msg_res.risk_score}/100) — {msg_res.scam_category}\n\n"
                f"{msg_res.explanation}\n\n"
                f"Recommended action: {msg_res.recommended_action}"
            )
        return reply, None, msg_res.tactics[:3] or ["Stay cautious with unexpected messages"]

    # 3. Active financial fraud / lost money
    if any(k in lower for k in ("lost money", "debited", "fraud happened", "scammed", "money cut", "dabbulu poyayi", "డబ్బు పోయింది", "మోసపోయాను")):
        if lang == "te":
            reply = (
                "మీరు మోసానికి గురైనట్లు లేదా డబ్బు కోల్పోయినట్లు ఉంటే వెంటనే ఈ చర్యలు తీసుకోండి:\n"
                "1. వెంటనే మీ బ్యాంక్ అధికారిక హెల్ప్‌లైన్‌కు కాల్ చేసి కార్డ్ / ఖాతా / UPI బ్లాక్ చేయండి.\n"
                "2. భారత ప్రభుత్వ జాతీయ సైబర్ క్రైమ్ హెల్ప్‌లైన్ **1930** కు వెంటనే కాల్ చేయండి (మొదటి 2 గంటలలోపు ఫిర్యాదు చేయడం చాలా ముఖ్యం).\n"
                "3. అధికారిక పోర్టల్ **cybercrime.gov.in** లో ఆన్‌లైన్ ఫిర్యాదు నమోదు చేయండి.\n"
                "4. SMS, కాల్ లాగ్స్, UPI ట్రాన్సాక్షన్ ID మరియు స్క్రీన్‌షాట్‌లను భద్రపరచండి.\n"
                "5. ఎవరికీ OTP, PIN లేదా పాస్‌వర్డ్ ఇవ్వకండి."
            )
        elif lang in ("roman-te", "code-mixed"):
            reply = (
                "Dabbulu poyina ventane ee steps follow avvandi:\n"
                "1. Mee bank official helpline ki call chesi card/account/UPI ventane freeze cheyinchandi.\n"
                "2. India official Cyber Crime Helpline **1930** ki call cheyyandi (golden hour lo report cheste recovery chances ekkuva).\n"
                "3. **cybercrime.gov.in** lo complaint file cheyyandi.\n"
                "4. Screenshots, UPI transaction ID, phone number mariyu SMS save chesi pettukondi.\n"
                "5. Evariki OTP, PIN leda recovery agent anicheppe strangers ki fees pampavaddu."
            )
        else:
            reply = (
                "If you lost money to an online scam, act immediately:\n"
                "1. Call your bank's official helpline right away to freeze your account, card, or UPI.\n"
                "2. Call India's official National Cyber Crime Helpline at **1930** as soon as possible.\n"
                "3. File a formal report at **cybercrime.gov.in**.\n"
                "4. Preserve evidence: screenshots, transaction/UTR IDs, sender phone numbers, and message headers.\n"
                "5. Do NOT pay any 'recovery fee' or share OTPs/PINs with anyone claiming they can retrieve your money."
            )
        return (
            reply,
            None,
            ["Call 1930 immediately", "File report at cybercrime.gov.in", "Freeze card/UPI with your bank"],
        )

    # 3. Clicked a suspicious link
    if any(k in lower for k in ("clicked", "opened link", "link click chesa", "లింక్ క్లిక్ చేశాను")):
        if lang == "te":
            reply = (
                "మీరు అనుమానాస్పద లింక్‌ను క్లిక్ చేసినట్లయితే భయపడకండి, వెంటనే ఇవి చేయండి:\n"
                "1. వెంటనే ఆ వెబ్‌పేజీని మూసివేయండి. ఏ యాప్/APK ఫైల్ డౌన్‌లోడ్ లేదా ఇన్‌స్టాల్ చేయకండి.\n"
                "2. మీరు OTP, PIN, కార్డ్ వివరాలు లేదా పాస్‌వర్డ్ నమోదు చేసినట్లయితే, అధికారిక యాప్ ద్వారా వెంటనే పాస్‌వర్డ్ మార్చి బ్యాంకుకు తెలియజేయండి.\n"
                "3. ఫోన్/కంప్యూటర్‌లో తెలియని యాప్స్ (ముఖ్యంగా AnyDesk/QuickSupport వంటివి) ఇన్‌స్టాల్ అయ్యాయో లేదో చెక్ చేసి తొలగించండి.\n"
                "4. డబ్బు పోతే వెంటనే 1930 కు కాల్ చేసి cybercrime.gov.in లో ఫిర్యాదు చేయండి."
            )
        else:
            reply = (
                "If you clicked a suspicious link, take these steps calmly:\n"
                "1. Close the browser tab immediately. Do NOT download or install any APK/app it suggests.\n"
                "2. If you entered a password, OTP, or card details, change your password immediately via the official app/website and notify your bank.\n"
                "3. Check your device for recently installed unknown apps (especially remote-access tools like AnyDesk or QuickSupport) and remove them.\n"
                "4. Enable 2-factor authentication and monitor bank/UPI alerts closely.\n"
                "5. If any unauthorized transaction occurs, call **1930** and report at **cybercrime.gov.in**."
            )
        return (
            reply,
            None,
            ["Close tab & do not install APKs", "Reset passwords if entered", "Check for remote-access apps"],
        )

    # 4. Asked for OTP / PIN / CVV
    if any(k in lower for k in ("otp", "upi pin", "cvv", "password", "pin adigaru", "ఓటీపీ")):
        if lang in ("roman-te", "code-mixed"):
            reply = (
                "Evaraina OTP, UPI PIN, CVV leda password adigite **ASSALU CHEPPADDU**.\n"
                "• Nijamaina banks, PhonePe, GPay, Paytm, police leda govt officers call/SMS lo OTP eppudu adagaru.\n"
                "• Money RECEIVE chesukodaniki UPI PIN avasaram ledu — PIN enter cheste mee account nundi dabbulu cut avuthayi.\n"
                "• Call cut chesi official bank app lo balance check chesukondi."
            )
        elif lang == "te":
            reply = (
                "ఎవరైనా OTP, UPI PIN, CVV లేదా పాస్‌వర్డ్ అడిగితే **ఎప్పుడూ చెప్పకండి**.\n"
                "• నిజమైన బ్యాంకులు, PhonePe, Google Pay, Paytm లేదా ప్రభుత్వ అధికారులు OTP అడగరు.\n"
                "• డబ్బు స్వీకరించడానికి UPI PIN అవసరం లేదు — PIN నమోదు చేస్తే మీ ఖాతా నుండి డబ్బు పోతుంది.\n"
                "• వెంటనే కాల్ కట్ చేసి అధికారిక యాప్ ద్వారా మాత్రమే తనిఖీ చేయండి."
            )
        else:
            reply = (
                "Never share an OTP, UPI PIN, CVV, or password with anyone.\n"
                "• Legitimate banks, payment apps, and government agencies never call or message to ask for your OTP.\n"
                "• A UPI PIN is ONLY needed to **send** money — never to receive money, refunds, or cashback.\n"
                "• Disconnect the call/chat and verify directly inside your official bank or payment app."
            )
        return (
            reply,
            None,
            ["Never share OTPs or CVV", "UPI PIN is only for sending money", "Verify in official app"],
        )

    # 5. How to report fraud in India
    if any(k in lower for k in ("report", "complaint", "1930", "cybercrime", "ఫిర్యాదు", "police")):
        reply = (
            "Official channels to report online fraud in India:\n"
            "• **National Cyber Crime Helpline:** Call **1930** (especially urgent for financial/UPI fraud).\n"
            "• **Official Portal:** Submit a complaint at **cybercrime.gov.in**.\n"
            "• **Your Bank:** Contact the official customer care number printed on the back of your card or inside your official banking app.\n"
            "Keep screenshots, transaction/UTR IDs, sender phone numbers, and suspicious URLs ready before filing."
        )
        return (
            reply,
            None,
            ["Dial 1930 for financial fraud", "Visit cybercrime.gov.in", "Save UTR IDs and screenshots"],
        )

    # 6. If user pasted a brand-new suspicious message asking to analyze it, run real message analyzer FIRST
    looks_like_new_message = len(message.strip()) >= 35 or any(
        kw in lower for kw in ("http://", "https://", "kyc", "lottery", "cashback", "block avuthundi", "బ్లాక్", "లాటరీ")
    )
    if looks_like_new_message and (
        "scam" in lower or "is this" in lower or "genuine" in lower or "http" in lower or "otp" in lower or "kyc" in lower
    ):
        msg_res = await analyze_message(message, language_hint=lang)
        if lang == "te":
            reply = (
                f"మెసేజ్ విశ్లేషణ: **{msg_res.risk_level}** ({msg_res.risk_score}/100) — {msg_res.scam_category}\n\n"
                f"{msg_res.explanation_te}\n\n"
                f"సిఫార్సు: {msg_res.recommended_action_te}"
            )
        else:
            reply = (
                f"Quick ScamShield Analysis: **{msg_res.risk_level}** ({msg_res.risk_score}/100) — {msg_res.scam_category}\n\n"
                f"{msg_res.explanation}\n\n"
                f"Recommended action: {msg_res.recommended_action}"
            )
        return reply, None, msg_res.tactics[:3] or ["Stay cautious with unexpected messages"]

    # 7. Explain latest scan context if user asks a follow-up question about it
    if scan_context and any(k in lower for k in ("this result", "why", "explain", "scan", "ee message", "scam aa", "meaning")):
        risk = scan_context.get("risk_level", "UNKNOWN")
        cat = scan_context.get("scam_category", "Unknown")
        exp = scan_context.get("explanation", "")
        rec = scan_context.get("recommended_action", "")
        reply = (
            f"Based on your latest scan ({risk} — {cat}):\n\n"
            f"{exp}\n\n"
            f"Recommended next step: {rec}"
        )
        return reply, None, ["Verify through official channels", "Do not act under urgency"]

    # 8. General helpful guidance
    if lang == "te":
        reply = (
            "నేను ScamShield AI యొక్క **లోకల్ సైబర్ సేఫ్టీ గైడెన్స్ అసిస్టెంట్** (LLM API కీ సెటప్ కానందున ప్రీడిఫైన్డ్ భద్రతా నియమాలతో పని చేస్తున్నాను).\n"
            "మీరు నన్ను ఈ విషయాల గురించి అడగవచ్చు:\n"
            "• అనుమానాస్పద మెసేజ్ లేదా లింక్ పేస్ట్ చేసి తనిఖీ చేయడం\n"
            "• \"OTP అడిగారు, ఏం చేయాలి?\"\n"
            "• \"లింక్ క్లిక్ చేశాను, ఏం చేయాలి?\"\n"
            "• \"భారతదేశంలో ఆన్‌లైన్ మోసాన్ని ఎలా రిపోర్ట్ చేయాలి?\""
        )
    else:
        reply = (
            "I'm currently running in **transparent local safety-guidance mode** (no external LLM API key is configured). "
            "I can still analyze messages/links directly and guide you on:\n"
            "• Checking whether a pasted message or URL shows scam indicators\n"
            "• What to do if someone asks for an OTP, UPI PIN, or CVV\n"
            "• Immediate steps if you clicked a suspicious link or lost money\n"
            "• How to report cyber fraud in India (1930 / cybercrime.gov.in)"
        )
    return (
        reply,
        None,
        ["Paste a suspicious URL to inspect it", "Ask about OTP or UPI PIN safety", "Ask how to report fraud in India"],
    )


async def handle_chat(
    message: str,
    language: str = "auto",
    mode: str = "safety",
    scan_context: Optional[Dict[str, Any]] = None,
    session_id: Optional[str] = None,
) -> ChatResponse:
    lang = _wants_telugu(message, language)
    settings = get_settings()

    # In Link Verification mode, always run the deterministic URL analyzer first when a URL is present
    structured_link: Optional[Dict[str, Any]] = None
    urls = extract_urls(message)
    if mode == "link" and not urls:
        dm = re.search(r"\b([a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}(?:/[^\s]*)?", message)
        if dm:
            urls = ["http://" + dm.group(0)]

    if mode == "link" and urls:
        u_res = await analyze_url(urls[0])
        structured_link = u_res.model_dump()
        if scan_context is None:
            scan_context = structured_link

    # Try real LLM API when configured
    llm_reply = await _call_external_llm(message, lang, mode, scan_context)
    if llm_reply:
        return ChatResponse(
            assistant_response=llm_reply,
            language=lang,
            response_type="llm",
            model_used=settings.llm_model,
            session_id=session_id,
            structured_link_report=structured_link,
            safety_tips=[
                "Verify claims via official apps or websites.",
                "Never disclose OTPs, PINs, or CVVs.",
            ],
        )

    # Otherwise, use honest transparent local safety fallback (reusing precomputed URL report if any)
    fallback_text, link_report, tips = await _local_safety_fallback(
        message, lang, mode, scan_context, precomputed_link_report=structured_link
    )
    return ChatResponse(
        assistant_response=fallback_text,
        language=lang,
        response_type="local-safety-fallback",
        model_used="scamshield-local-intent-engine-v1",
        session_id=session_id,
        structured_link_report=structured_link or link_report,
        safety_tips=tips,
    )
