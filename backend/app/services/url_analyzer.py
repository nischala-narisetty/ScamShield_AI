from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.core.config import get_settings
from app.core.logging import logger
from app.core.security import validate_url_for_safe_fetch
from app.schemas.url import URLAnalyzeResponse, URLIndicator
from app.utils.url_utils import DECEPTIVE_WORDS, parse_and_inspect_url


async def _check_google_safe_browsing(url: str) -> Tuple[str, str, Optional[str]]:
    """
    Query Google Safe Browsing API v4 (server-side only).
    Returns (reputation_status, provider, detail).
    Never interprets 'no match' as 'guaranteed safe'.
    """
    settings = get_settings()
    if not settings.safe_browsing_configured:
        return (
            "Unverified",
            "Google Safe Browsing (not configured)",
            "Set GOOGLE_SAFE_BROWSING_API_KEY in backend/.env to enable live reputation checks.",
        )

    endpoint = (
        "https://safebrowsing.googleapis.com/v4/threatMatches:find"
        f"?key={settings.google_safe_browsing_api_key.strip()}"
    )
    payload: Dict[str, Any] = {
        "client": {"clientId": "scamshield-ai", "clientVersion": "1.0.0"},
        "threatInfo": {
            "threatTypes": [
                "MALWARE",
                "SOCIAL_ENGINEERING",
                "UNWANTED_SOFTWARE",
                "POTENTIALLY_HARMFUL_APPLICATION",
            ],
            "platformTypes": ["ANY_PLATFORM"],
            "threatEntryTypes": ["URL"],
            "threatEntries": [{"url": url}],
        },
    }

    try:
        async with httpx.AsyncClient(timeout=6.0) as client:
            resp = await client.post(endpoint, json=payload)
            if resp.status_code != 200:
                logger.warning("Safe Browsing API returned status %s", resp.status_code)
                return (
                    "Reputation service unavailable",
                    "Google Safe Browsing",
                    f"Reputation lookup returned HTTP {resp.status_code}. Static analysis still applied.",
                )
            data = resp.json()
            matches = data.get("matches", [])
            if matches:
                threat_types = sorted({m.get("threatType", "UNKNOWN") for m in matches})
                return (
                    "Known malicious",
                    "Google Safe Browsing",
                    f"Flagged by Google Safe Browsing for: {', '.join(threat_types)}.",
                )
            return (
                "No known threat detected",
                "Google Safe Browsing",
                "URL was not listed in threat databases at check time. This does NOT guarantee the site is safe.",
            )
    except httpx.TimeoutException:
        return (
            "Reputation service unavailable",
            "Google Safe Browsing",
            "Lookup timed out. Rely on official verification before visiting.",
        )
    except Exception as exc:
        logger.warning("Safe Browsing error: %s", type(exc).__name__)
        return (
            "Reputation service unavailable",
            "Google Safe Browsing",
            "Could not reach reputation service. Static domain analysis still applied.",
        )


async def _safe_check_redirects(url: str) -> List[str]:
    """Optional SSRF-guarded HEAD redirect inspector (disabled by default)."""
    settings = get_settings()
    if not settings.enable_safe_redirect_check:
        return []

    chain: List[str] = []
    current = url
    async with httpx.AsyncClient(timeout=4.0, follow_redirects=False, max_redirects=0) as client:
        for _ in range(5):
            ok, reason = validate_url_for_safe_fetch(current)
            if not ok:
                chain.append(f"BLOCKED: {reason}")
                break
            try:
                resp = await client.head(current)
            except Exception:
                break
            location = resp.headers.get("location")
            if resp.status_code in (301, 302, 303, 307, 308) and location:
                next_url = str(resp.url.join(location))
                chain.append(next_url)
                current = next_url
            else:
                break
    return chain


async def analyze_url(raw_url: str) -> URLAnalyzeResponse:
    info = parse_and_inspect_url(raw_url)
    indicators: List[URLIndicator] = []
    risk_score = 0.0

    # Block dangerous schemes outright
    if info.scheme in ("javascript", "data", "vbscript", "file"):
        indicators.append(
            URLIndicator(
                code="DANGEROUS_SCHEME",
                label="Dangerous URL scheme",
                severity="high",
                detail=f"Scheme '{info.scheme}:' can execute scripts or access unintended resources instead of opening a web page.",
            )
        )
        risk_score += 85.0
    elif info.scheme not in ("http", "https", ""):
        indicators.append(
            URLIndicator(
                code="UNUSUAL_SCHEME",
                label=f"Non-web protocol ({info.scheme}:)",
                severity="medium",
                detail=f"Links sent via SMS/WhatsApp using '{info.scheme}:' instead of HTTP/HTTPS should be treated with caution.",
            )
        )
        risk_score += 28.0

    if info.has_userinfo_trick:
        indicators.append(
            URLIndicator(
                code="USERINFO_TRICK",
                label="Deceptive '@' credential prefix",
                severity="high",
                detail="URL contains '@' in the authority section — browsers ignore text before '@' and connect to the host after it.",
            )
        )
        risk_score += 40.0

    if info.is_ip_address:
        indicators.append(
            URLIndicator(
                code="IP_ADDRESS_HOST",
                label="IP-address-based URL",
                severity="high",
                detail=f"Uses raw IP address '{info.hostname}' instead of a verified domain name, commonly seen in phishing or malware links.",
            )
        )
        risk_score += 36.0

    if info.brand_clues:
        for clue in info.brand_clues:
            sev = "high" if clue["type"] in ("deceptive_subdomain_domain", "lookalike_spelling") else "medium"
            indicators.append(
                URLIndicator(
                    code="BRAND_IMPERSONATION",
                    label=f"Possible {clue['brand']} impersonation",
                    severity=sev,
                    detail=clue["explanation"],
                )
            )
        risk_score += 42.0 if any(c["type"] in ("deceptive_subdomain_domain", "lookalike_spelling") for c in info.brand_clues) else 28.0

    if info.has_mixed_script:
        indicators.append(
            URLIndicator(
                code="HOMOGRAPH_RISK",
                label="Mixed-script Unicode homograph risk",
                severity="high",
                detail="Hostname mixes Latin characters with Cyrillic/Greek glyphs that visually mimic trusted letters.",
            )
        )
        risk_score += 42.0
    elif info.has_punycode_or_unicode:
        indicators.append(
            URLIndicator(
                code="PUNYCODE_DOMAIN",
                label="Internationalized / Punycode domain",
                severity="medium",
                detail="Hostname contains Punycode (xn--) or non-ASCII characters; verify carefully for lookalike spoofing.",
            )
        )
        risk_score += 20.0

    if info.is_shortener:
        indicators.append(
            URLIndicator(
                code="URL_SHORTENER",
                label="Shortened URL hides destination",
                severity="medium",
                detail=f"'{info.actual_domain}' masks the true destination website. Never enter credentials after following a shortened link.",
            )
        )
        risk_score += 28.0

    if info.has_suspicious_tld:
        indicators.append(
            URLIndicator(
                code="SUSPICIOUS_TLD",
                label=f"High-abuse TLD (.{info.tld})",
                severity="medium",
                detail=f"The top-level domain '.{info.tld}' is frequently abused in low-cost phishing campaigns.",
            )
        )
        risk_score += 18.0

    if info.has_suspicious_port:
        indicators.append(
            URLIndicator(
                code="UNUSUAL_PORT",
                label=f"Unusual port (:{info.port})",
                severity="medium",
                detail=f"Legitimate public portals rarely use non-standard port {info.port}.",
            )
        )
        risk_score += 20.0

    if not info.is_https and info.scheme == "http":
        indicators.append(
            URLIndicator(
                code="NO_HTTPS",
                label="Unencrypted HTTP connection",
                severity="medium",
                detail="Connection uses plain HTTP without TLS encryption. Do not enter sensitive details.",
            )
        )
        risk_score += 16.0

    # Extra hyphenation or deceptive words in hostname
    hyphen_count = info.hostname.count("-")
    if hyphen_count >= 2:
        indicators.append(
            URLIndicator(
                code="EXCESSIVE_HYPHENS",
                label="Multiple hyphens in hostname",
                severity="low",
                detail=f"Hostname contains {hyphen_count} hyphens, a pattern often used in newly created phishing domains.",
            )
        )
        risk_score += 10.0

    deceptive_hits = sorted(
        {
            w for w in DECEPTIVE_WORDS
            if len(w) >= 3 and w in f"{info.subdomain}.{info.domain_name}".lower()
        }
    )
    if deceptive_hits and (info.impersonated_brands or info.has_suspicious_tld or hyphen_count >= 1 or not info.is_https):
        indicators.append(
            URLIndicator(
                code="DECEPTIVE_KEYWORDS",
                label="Deceptive action words in domain",
                severity="medium",
                detail=f"Domain contains persuasive keywords: {', '.join(deceptive_hits[:6])}.",
            )
        )
        risk_score += min(20.0, 6.0 * len(deceptive_hits))

    if info.suspicious_query_keys:
        indicators.append(
            URLIndicator(
                code="SUSPICIOUS_QUERY",
                label="Sensitive/redirect query parameters",
                severity="medium",
                detail=f"URL includes query parameter(s): {', '.join(info.suspicious_query_keys)}.",
            )
        )
        risk_score += 14.0

    # Excessive subdomain nesting (e.g. a.b.c.d.example.com)
    sub_depth = len([p for p in info.subdomain.split(".") if p]) if info.subdomain else 0
    if sub_depth >= 3:
        indicators.append(
            URLIndicator(
                code="DEEP_SUBDOMAIN",
                label="Excessive subdomain nesting",
                severity="medium",
                detail=f"URL uses {sub_depth} subdomain levels, which is often used to push the true registered domain out of view on mobile screens.",
            )
        )
        risk_score += 18.0

    # Reputation lookup (Google Safe Browsing API v4)
    rep_status, rep_provider, rep_detail = await _check_google_safe_browsing(info.normalized_url)
    if rep_status == "Known malicious":
        indicators.append(
            URLIndicator(
                code="SAFE_BROWSING_MALICIOUS",
                label="Known malicious threat match",
                severity="high",
                detail=rep_detail or "Flagged by threat intelligence reputation database.",
            )
        )
        risk_score = max(risk_score, 92.0)

    # Optional SSRF-guarded redirect inspection
    redirect_chain = await _safe_check_redirects(info.normalized_url)
    if len(redirect_chain) >= 3:
        indicators.append(
            URLIndicator(
                code="EXCESSIVE_REDIRECTS",
                label="Excessive redirect chain",
                severity="medium",
                detail=f"URL redirects {len(redirect_chain)} times before reaching its final destination.",
            )
        )
        risk_score += 18.0

    risk_score = round(min(100.0, risk_score), 1)
    if risk_score >= 60 or rep_status == "Known malicious":
        risk_level = "HIGH RISK"
    elif risk_score >= 25:
        risk_level = "SUSPICIOUS"
    else:
        risk_level = "LOW RISK"

    https_note = (
        "HTTPS encrypts data in transit between your browser and the server, but it does NOT prove the website is legitimate or affiliated with a trusted brand."
        if info.is_https
        else "This URL does not use HTTPS. Any data sent over HTTP could be intercepted, and official banks do not use plain HTTP login pages."
    )

    # Build grounded explanations
    if info.brand_clues:
        lead_exp = info.brand_clues[0]["explanation"]
    elif risk_level == "HIGH RISK":
        lead_exp = (
            f"The actual registered domain is '{info.actual_domain or info.hostname}', "
            f"and {len(indicators)} strong warning indicator(s) were detected."
        )
    elif risk_level == "SUSPICIOUS":
        lead_exp = (
            f"The actual registered domain is '{info.actual_domain or info.hostname}'. "
            "Multiple structural cues suggest verifying this website independently before clicking or sharing data."
        )
    else:
        lead_exp = (
            f"The actual registered domain is '{info.actual_domain or info.hostname}'. "
            "No major structural scam indicators were detected, though static analysis cannot guarantee the site is safe."
        )

    explanation = f"{lead_exp} Reputation check status: {rep_status}."
    if risk_level == "HIGH RISK":
        explanation_te = (
            f"ఈ లింక్ యొక్క అసలు డొమైన్ '{info.actual_domain or info.hostname}'. "
            f"{len(indicators)} తీవ్రమైన ప్రమాద సూచనలు గుర్తించబడ్డాయి. ఈ లింక్‌ను క్లిక్ చేయకండి మరియు వ్యక్తిగత వివరాలు నమోదు చేయకండి."
        )
        rec = "Do NOT click this link or enter any OTP, PIN, password, or payment details. Navigate directly to the organization's official website or mobile app instead."
        rec_te = "ఈ లింక్‌ను క్లిక్ చేయవద్దు మరియు OTP, PIN, పాస్‌వర్డ్ లేదా బ్యాంక్ వివరాలు ఇవ్వవద్దు. అధికారిక వెబ్‌సైట్ లేదా యాప్ ద్వారా మాత్రమే తనిఖీ చేయండి."
    elif risk_level == "SUSPICIOUS":
        explanation_te = (
            f"ఈ లింక్ యొక్క అసలు డొమైన్ '{info.actual_domain or info.hostname}'. "
            "అనుమానాస్పద సంకేతాలు ఉన్నాయి. ముందుగా అధికారిక యాప్ లేదా హెల్ప్‌లైన్ ద్వారా ధృవీకరించండి."
        )
        rec = "Avoid opening this link until you verify the sender independently through official channels (e.g., typing the official domain manually or opening the verified app)."
        rec_te = "అధికారిక యాప్ లేదా వెబ్‌సైట్ ద్వారా పంపినవారిని ధృవీకరించే వరకు ఈ లింక్‌ను ఓపెన్ చేయకండి."
    else:
        explanation_te = (
            f"ఈ లింక్ యొక్క అసలు డొమైన్ '{info.actual_domain or info.hostname}'. "
            "పెద్ద ప్రమాద సూచనలు కనిపించలేదు, అయినప్పటికీ ఏ లింక్ కూడా 100% సురక్షితమని హామీ ఇవ్వలేము."
        )
        rec = "No major scam indicators detected, but still verify the domain spelling and sender identity before entering any personal or financial information."
        rec_te = "పెద్ద ప్రమాద సూచనలు కనిపించలేదు. అయినప్పటికీ వ్యక్తిగత వివరాలు ఇచ్చే ముందు డొమైన్ మరియు పంపినవారిని జాగ్రత్తగా తనిఖీ చేయండి."

    return URLAnalyzeResponse(
        original_url=info.original_url,
        normalized_url=info.normalized_url,
        scheme=info.scheme,
        hostname=info.hostname,
        subdomain=info.subdomain,
        actual_domain=info.actual_domain or info.hostname,
        tld=info.tld,
        port=info.port,
        is_https=info.is_https,
        https_note=https_note,
        is_shortener=info.is_shortener,
        is_ip_address=info.is_ip_address,
        risk_level=risk_level,  # type: ignore[arg-type]
        risk_score=risk_score,
        reputation_status=rep_status,
        reputation_provider=rep_provider,
        reputation_details=rep_detail,
        impersonated_brands=info.impersonated_brands,
        suspicious_indicators=[ind.label for ind in indicators],
        indicator_details=indicators,
        explanation=explanation,
        explanation_te=explanation_te,
        recommended_action=rec,
        recommended_action_te=rec_te,
        metadata={
            "query_params": info.query_params,
            "redirect_chain": redirect_chain,
            "redirect_check_enabled": get_settings().enable_safe_redirect_check,
        },
    )
