import ipaddress
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

try:
    import tldextract
    _TLD_EXTRACTOR = tldextract.TLDExtract(suffix_list_urls=())  # offline-safe, no unexpected HTTP fetches
except Exception:
    _TLD_EXTRACTOR = None


# Known URL shortening domains
SHORTENER_DOMAINS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd", "buff.ly",
    "cutt.ly", "rb.gy", "shorturl.at", "tiny.cc", "rebrand.ly", "t.ly",
    "lnkd.in", "soo.gd", "s.id", "clk.sh", "v.gd", "qr.ae",
}

# Frequently abused / low-reputation TLDs in SMS phishing campaigns
SUSPICIOUS_TLDS = {
    "xyz", "top", "club", "vip", "click", "loan", "work", "gq", "ml", "tk",
    "cf", "ga", "buzz", "rest", "icu", "cam", "support", "help", "verify",
    "info", "online", "site", "shop", "live", "monster", "zip", "mov",
}

# Multi-part public suffixes fallback (used if tldextract is unavailable)
_MULTI_PART_SUFFIXES = {
    "co.in", "gov.in", "nic.in", "org.in", "net.in", "ac.in", "edu.in",
    "co.uk", "org.uk", "gov.uk", "com.au", "co.jp", "com.br", "co.za",
}

# Legitimate Indian banking, payments, government, and global brands
KNOWN_BRANDS: Dict[str, List[str]] = {
    "SBI": ["sbi.co.in", "onlinesbi.sbi", "sbi.in"],
    "HDFC Bank": ["hdfcbank.com"],
    "ICICI Bank": ["icicibank.com"],
    "Axis Bank": ["axisbank.com"],
    "Kotak Bank": ["kotak.com"],
    "Canara Bank": ["canarabank.com"],
    "PhonePe": ["phonepe.com"],
    "Google Pay": ["pay.google.com", "google.com"],
    "Paytm": ["paytm.com"],
    "Amazon": ["amazon.in", "amazon.com"],
    "Flipkart": ["flipkart.com"],
    "India Post": ["indiapost.gov.in"],
    "Income Tax India": ["incometax.gov.in", "incometaxindia.gov.in"],
    "UIDAI / Aadhaar": ["uidai.gov.in"],
    "TRAI": ["trai.gov.in"],
    "Netflix": ["netflix.com"],
    "Microsoft": ["microsoft.com", "office.com", "live.com"],
    "Google": ["google.com", "accounts.google.com"],
    "WhatsApp": ["whatsapp.com", "wa.me"],
    "FedEx": ["fedex.com"],
    "NPCI / UPI": ["npci.org.in"],
    "RBI": ["rbi.org.in"],
}

# Common brand keywords to check in deceptive hostnames/subdomains
BRAND_KEYWORDS: Dict[str, str] = {
    "sbi": "SBI",
    "onlinesbi": "SBI",
    "yono": "SBI",
    "hdfc": "HDFC Bank",
    "icici": "ICICI Bank",
    "axisbank": "Axis Bank",
    "axis": "Axis Bank",
    "kotak": "Kotak Bank",
    "canara": "Canara Bank",
    "phonepe": "PhonePe",
    "gpay": "Google Pay",
    "googlepay": "Google Pay",
    "paytm": "Paytm",
    "amazon": "Amazon",
    "amzn": "Amazon",
    "flipkart": "Flipkart",
    "indiapost": "India Post",
    "indpost": "India Post",
    "incometax": "Income Tax India",
    "uidai": "UIDAI / Aadhaar",
    "aadhaar": "UIDAI / Aadhaar",
    "aadhar": "UIDAI / Aadhaar",
    "trai": "TRAI",
    "netflix": "Netflix",
    "microsoft": "Microsoft",
    "ms365": "Microsoft",
    "whatsapp": "WhatsApp",
    "fedex": "FedEx",
    "npci": "NPCI / UPI",
    "rbi": "RBI",
}

DECEPTIVE_WORDS = {
    "login", "signin", "verify", "verification", "kyc", "update", "secure",
    "security", "account", "suspend", "suspended", "blocked", "block", "alert",
    "refund", "claim", "reward", "rewards", "prize", "bonus", "cashback",
    "free", "offer", "restore", "unlock", "confirm", "bank", "banking", "otp",
    "pin", "pan", "tax", "fine", "fee", "support", "helpdesk", "care", "auth",
    "wallet", "renew", "renewal", "billing", "fake",
}

SUSPICIOUS_QUERY_PARAMS = {
    "otp", "pin", "cvv", "password", "pass", "pwd", "token", "session",
    "redirect", "redirect_uri", "next", "url", "target", "goto", "return",
    "auth", "verify", "card", "aadhaar", "pan", "upi",
}

# Confusable / leetspeak substitutions for lookalike check
_LEET_MAP = str.maketrans({
    "0": "o", "1": "l", "3": "e", "4": "a", "5": "s", "7": "t", "8": "b", "@": "a", "$": "s",
})


@dataclass
class ParsedURLInfo:
    original_url: str
    normalized_url: str
    scheme: str
    hostname: str
    subdomain: str
    domain_name: str
    tld: str
    actual_domain: str
    port: Optional[int]
    path: str
    query_params: List[str] = field(default_factory=list)
    is_https: bool = False
    is_ip_address: bool = False
    is_shortener: bool = False
    has_userinfo_trick: bool = False
    has_punycode_or_unicode: bool = False
    has_mixed_script: bool = False
    has_suspicious_port: bool = False
    has_suspicious_tld: bool = False
    suspicious_query_keys: List[str] = field(default_factory=list)
    impersonated_brands: List[str] = field(default_factory=list)
    brand_clues: List[Dict[str, str]] = field(default_factory=list)


def normalize_input_url(raw_url: str) -> str:
    url = raw_url.strip()
    if not url:
        return url
    # Only add http:// when no scheme is present (do not silently accept javascript: or data:)
    if "://" not in url and not url.lower().startswith(("javascript:", "data:", "vbscript:", "file:")):
        url = "http://" + url
    return url


def extract_registered_domain(hostname: str) -> Tuple[str, str, str, str]:
    """Return (subdomain, domain_name, suffix, registered_domain)."""
    host = hostname.strip().lower().rstrip(".")
    # Literal IP
    try:
        ipaddress.ip_address(host)
        return "", host, "", host
    except ValueError:
        pass

    if _TLD_EXTRACTOR is not None:
        ext = _TLD_EXTRACTOR(host)
        if ext.domain and ext.suffix:
            return ext.subdomain, ext.domain, ext.suffix, f"{ext.domain}.{ext.suffix}"
        if ext.domain:
            return ext.subdomain, ext.domain, "", ext.domain

    labels = [p for p in host.split(".") if p]
    if len(labels) >= 3 and ".".join(labels[-2:]) in _MULTI_PART_SUFFIXES:
        suffix = ".".join(labels[-2:])
        domain = labels[-3]
        sub = ".".join(labels[:-3])
        return sub, domain, suffix, f"{domain}.{suffix}"
    if len(labels) >= 2:
        suffix = labels[-1]
        domain = labels[-2]
        sub = ".".join(labels[:-2])
        return sub, domain, suffix, f"{domain}.{suffix}"
    return "", host, "", host


def _detect_unicode_homograph(hostname: str) -> Tuple[bool, bool]:
    has_punycode = "xn--" in hostname.lower() or any(ord(c) > 127 for c in hostname)
    has_cyrillic = any("\u0400" <= c <= "\u04FF" for c in hostname)
    has_greek = any("\u0370" <= c <= "\u03FF" for c in hostname)
    has_latin = any("a" <= c.lower() <= "z" for c in hostname)
    has_mixed_script = has_latin and (has_cyrillic or has_greek)
    return has_punycode, has_mixed_script


def _check_brand_impersonation(
    subdomain: str,
    domain_name: str,
    actual_domain: str,
    path: str,
) -> Tuple[List[str], List[Dict[str, str]]]:
    brands_found: List[str] = []
    clues: List[Dict[str, str]] = []

    sub_lower = subdomain.lower()
    dom_lower = domain_name.lower()
    dom_deleet = dom_lower.translate(_LEET_MAP)
    dom_deleet_i = dom_lower.translate(_LEET_MAP).replace("l", "i")
    actual_lower = actual_domain.lower()
    path_lower = path.lower()

    for keyword, brand in BRAND_KEYWORDS.items():
        if brand in brands_found:
            continue
        official_domains = KNOWN_BRANDS.get(brand, [])
        is_official = any(
            actual_lower == od or actual_lower.endswith("." + od)
            for od in official_domains
        )
        if is_official:
            continue

        # Check embedded official domain inside subdomain (e.g., sbi.co.in.fake-login.com)
        official_in_sub = next((od for od in official_domains if od in sub_lower), None)
        if official_in_sub:
            if brand not in brands_found:
                brands_found.append(brand)
            clues.append({
                "brand": brand,
                "matched": official_in_sub,
                "type": "deceptive_subdomain_domain",
                "explanation": (
                    f"The actual registered domain is {actual_domain}. "
                    f"The presence of {official_in_sub} in the subdomain does not establish affiliation with {brand}."
                ),
            })
            continue

        # Check brand keyword in subdomain
        if len(keyword) >= 3 and re.search(rf"(^|[\.\-_]){re.escape(keyword)}([\.\-_]|$)", sub_lower):
            if brand not in brands_found:
                brands_found.append(brand)
            clues.append({
                "brand": brand,
                "matched": keyword,
                "type": "brand_in_subdomain",
                "explanation": (
                    f"Subdomain contains '{keyword}' ({brand}), while the actual registered domain is {actual_domain}."
                ),
            })
            continue

        # Check brand keyword or leet-spoof inside unofficial registered domain (handles 1->l and 1->i)
        if len(keyword) >= 3 and (
            keyword in dom_lower or keyword in dom_deleet or keyword in dom_deleet_i
        ):
            # Avoid noisy short substring match like 'rbi' inside 'orbit' or 'pan'
            if len(keyword) <= 3 and not (
                re.search(rf"(^|[\-_]){re.escape(keyword)}([\-_]|$)", dom_lower)
                or re.search(rf"(^|[\-_]){re.escape(keyword)}([\-_]|$)", dom_deleet)
                or re.search(rf"(^|[\-_]){re.escape(keyword)}([\-_]|$)", dom_deleet_i)
            ):
                continue
            if brand not in brands_found:
                brands_found.append(brand)
            clue_type = (
                "lookalike_spelling"
                if keyword not in dom_lower and (keyword in dom_deleet or keyword in dom_deleet_i)
                else "brand_in_domain"
            )
            clues.append({
                "brand": brand,
                "matched": domain_name,
                "type": clue_type,
                "explanation": (
                    f"Registered domain '{actual_domain}' references or mimics '{brand}' "
                    f"but does not match known official domain(s): {', '.join(official_domains)}."
                ),
            })
            continue

        # Check brand keyword in URL path on suspicious domain
        if len(keyword) >= 4 and f"/{keyword}" in path_lower and brand not in brands_found:
            brands_found.append(brand)
            clues.append({
                "brand": brand,
                "matched": f"/{keyword}",
                "type": "brand_in_path",
                "explanation": (
                    f"URL path references '{brand}' on an unrelated registered domain ({actual_domain})."
                ),
            })

    return brands_found, clues


def parse_and_inspect_url(raw_url: str) -> ParsedURLInfo:
    normalized = normalize_input_url(raw_url)
    parsed = urlparse(normalized)
    scheme = (parsed.scheme or "").lower()
    hostname = (parsed.hostname or "").strip().lower().rstrip(".")
    try:
        port = parsed.port
    except ValueError:
        port = None

    has_userinfo = bool(parsed.username or parsed.password or "@" in (parsed.netloc or ""))

    is_ip = False
    try:
        ipaddress.ip_address(hostname)
        is_ip = True
    except ValueError:
        pass

    subdomain, domain_name, tld, actual_domain = extract_registered_domain(hostname)
    is_shortener = actual_domain in SHORTENER_DOMAINS or hostname in SHORTENER_DOMAINS
    has_puny, has_mixed = _detect_unicode_homograph(hostname)
    has_susp_port = port is not None and port not in (80, 443)
    primary_tld = tld.split(".")[-1] if tld else ""
    has_susp_tld = primary_tld in SUSPICIOUS_TLDS

    query_dict = parse_qs(parsed.query, keep_blank_values=True)
    query_keys = list(query_dict.keys())
    susp_query = [k for k in query_keys if k.lower() in SUSPICIOUS_QUERY_PARAMS]

    brands, brand_clues = _check_brand_impersonation(
        subdomain=subdomain,
        domain_name=domain_name,
        actual_domain=actual_domain,
        path=parsed.path or "",
    )

    return ParsedURLInfo(
        original_url=raw_url.strip(),
        normalized_url=normalized,
        scheme=scheme,
        hostname=hostname,
        subdomain=subdomain,
        domain_name=domain_name,
        tld=tld,
        actual_domain=actual_domain,
        port=port,
        path=parsed.path or "/",
        query_params=query_keys,
        is_https=(scheme == "https"),
        is_ip_address=is_ip,
        is_shortener=is_shortener,
        has_userinfo_trick=has_userinfo,
        has_punycode_or_unicode=has_puny,
        has_mixed_script=has_mixed,
        has_suspicious_port=has_susp_port,
        has_suspicious_tld=has_susp_tld,
        suspicious_query_keys=susp_query,
        impersonated_brands=brands,
        brand_clues=brand_clues,
    )
