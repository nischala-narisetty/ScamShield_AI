import re
import unicodedata
from dataclasses import dataclass, field
from typing import List


# Telugu Unicode block: U+0C00–U+0C7F
_TELUGU_CHAR_RE = re.compile(r"[\u0C00-\u0C7F]")
_LATIN_CHAR_RE = re.compile(r"[A-Za-z]")
_URL_RE = re.compile(
    r"(?i)\b(?:https?://|www\.)[^\s<>\"'()\[\]{}]+"
)
_WHITESPACE_RE = re.compile(r"\s+")
_ZERO_WIDTH_RE = re.compile(r"[\u200B-\u200F\u202A-\u202E\u2060-\u206F\uFEFF]")
_REPEATED_CHAR_RE = re.compile(r"([a-zA-Z])\1{2,}")

# Common Roman Telugu (Telugu written in English script) lexical markers
ROMAN_TELUGU_MARKERS = {
    "mee", "meeku", "meku", "naku", "naaku", "neeku", "neku", "nenu", "memu", "manam",
    "ivala", "eeroju", "eroju", "repu", "ninna", "ippude", "ventane", "thondarga",
    "avuthundi", "avutundi", "ayyindi", "ayindi", "avvandi", "avvu", "undi", "unnayi",
    "unna", "unnaru", "cheyyandi", "cheyandi", "cheyyi", "cheyi", "cheste", "cheseyandi",
    "cheyyakapothe", "cheyakapothe", "cheppandi", "cheppu", "cheppakandi", "chesanu",
    "pampandi", "pampu", "pampanu", "pampava", "pampadaniki", "pampanu", "paduthundi",
    "vastundi", "vachindi", "vachesanu", "vacheyi", "vachey", "vachina", "velthunna",
    "veldam", "kaluddam", "ledu", "levu", "kadu", "kaadu", "avunu", "kuda", "kooda",
    "mariyu", "nundi", "daggara", "deggara", "kosam", "lo", "ki", "ni", "lona",
    "annayya", "anna", "akka", "amma", "nanna", "ra", "garu", "babu", "em", "emaina",
    "ela", "ekkada", "eppudu", "enduku", "evaru", "evariki", "evarithonu",
    "dabbulu", "rupayalu", "khatha", "khata", "sampadinchandi", "theesukondi",
    "raastunna", "raayandi", "chudandi", "teliyani", "bagundi", "bagunnayi",
    "intlo", "intiki", "rojuku", "kotha", "pata", "poindi", "poyindi", "jarigindi",
    "agipoindi", "block", "cheskondi", "chesukondi", "cheyataniki", "cheyadaniki",
    "avalante", "avvalante", "ledante", "leda", "lekunda", "chala", "konchem",
    "tarvata", "mundu", "varaku", "meeda", "paiki", "kindha", "ippatike",
    "dhanyavadalu", "namaskaram", "baagunnara", "chesthunna", "chesthanu",
    "veldam", "thinali", "chadavali", "chala", "matladali", "aipotundi", "avthundi",
}

# Common spelling variation normalizations for Roman Telugu & scam slang
_SPELLING_NORMALIZATIONS = {
    "chyyandi": "cheyyandi",
    "cheyndi": "cheyyandi",
    "chypandi": "cheppandi",
    "ventne": "ventane",
    "ivla": "ivala",
    "avtundi": "avuthundi",
    "avthundi": "avuthundi",
    "vachndi": "vachindi",
    "pmpandi": "pampandi",
    "acnt": "account",
    "acct": "account",
    "acc": "account",
    "verfy": "verify",
    "verifcation": "verification",
    "urgnt": "urgent",
    "immdtly": "immediately",
    "blcked": "blocked",
    "suspnded": "suspended",
    "updte": "update",
    "clck": "click",
    "lnk": "link",
    "pswd": "password",
    "passwd": "password",
    "rupes": "rupees",
}


@dataclass
class PreprocessedMessage:
    original_text: str
    normalized_text: str
    lower_normalized: str
    extracted_urls: List[str] = field(default_factory=list)
    detected_language: str = "Unknown"
    language_code: str = "en"
    language_confidence: float = 0.0
    telugu_ratio: float = 0.0
    roman_telugu_hits: List[str] = field(default_factory=list)
    has_telugu_script: bool = False
    has_latin_script: bool = False
    zero_width_removed: int = 0


def normalize_unicode_and_whitespace(text: str) -> tuple[str, int]:
    """Normalize Unicode (NFC) while preserving Telugu glyphs and removing invisible obfuscators."""
    zero_width_count = len(_ZERO_WIDTH_RE.findall(text))
    cleaned = _ZERO_WIDTH_RE.sub("", text)
    # Use NFC so Telugu combining marks (matras/ottulu) stay canonical and intact
    cleaned = unicodedata.normalize("NFC", cleaned)
    cleaned = _WHITESPACE_RE.sub(" ", cleaned).strip()
    return cleaned, zero_width_count


def normalize_spelling_variants(text: str) -> str:
    """Normalize elongated Latin letters and frequent SMS/Roman Telugu spelling variants."""
    def _replace_token(match: re.Match[str]) -> str:
        tok = match.group(0)
        low = tok.lower()
        collapsed = _REPEATED_CHAR_RE.sub(r"\1\1", low)
        return _SPELLING_NORMALIZATIONS.get(collapsed, collapsed)

    return re.sub(r"[A-Za-z]+", _replace_token, text)


def extract_urls(text: str) -> List[str]:
    """Extract unique HTTP/HTTPS/www URLs from a message without altering meaning."""
    found = _URL_RE.findall(text)
    cleaned: List[str] = []
    seen = set()
    for raw in found:
        url = raw.rstrip(".,;:!?\"')]>")
        if url.lower().startswith("www."):
            url = "http://" + url
        if url and url not in seen:
            seen.add(url)
            cleaned.append(url)
    return cleaned


def detect_language_and_script(text: str, user_hint: str = "auto") -> dict:
    """Detect whether message is English, Telugu script, Roman Telugu, or Code-Mixed."""
    # Strip URLs BEFORE measuring script ratios so embedded Latin URLs do not distort Telugu detection
    text_no_urls = _URL_RE.sub(" ", text)
    telugu_chars = len(_TELUGU_CHAR_RE.findall(text_no_urls))
    latin_chars = len(_LATIN_CHAR_RE.findall(text_no_urls))
    total_alpha = telugu_chars + latin_chars

    if total_alpha == 0:
        return {
            "label": "Unknown",
            "code": "en",
            "confidence": 0.25,
            "telugu_ratio": 0.0,
            "roman_hits": [],
            "has_telugu": False,
            "has_latin": False,
        }

    telugu_ratio = telugu_chars / total_alpha
    latin_tokens = re.findall(r"[a-z]+", text_no_urls.lower())
    roman_hits = sorted({t for t in latin_tokens if t in ROMAN_TELUGU_MARKERS and len(t) >= 2})
    # Stronger single-word markers (excluding short ambiguous words like 'lo', 'ki', 'ni', 'em', 'ra')
    strong_roman_hits = [
        t for t in roman_hits
        if t not in {"lo", "ki", "ni", "em", "ra", "block", "nda"}
    ]
    roman_ratio = len(roman_hits) / max(len(latin_tokens), 1)

    has_telugu = telugu_chars > 0
    has_latin = latin_chars > 0

    if has_telugu and has_latin and telugu_ratio < 0.85 and len(latin_tokens) >= 2:
        label = "Telugu-English Code-Mixed"
        code = "code-mixed"
        confidence = round(min(0.96, 0.72 + min(telugu_ratio, 1 - telugu_ratio) * 0.45), 2)
    elif has_telugu and telugu_ratio >= 0.5:
        label = "Telugu (Unicode Script)"
        code = "te"
        confidence = round(min(0.98, 0.75 + telugu_ratio * 0.23), 2)
    elif len(strong_roman_hits) >= 2 or (len(strong_roman_hits) >= 1 and roman_ratio >= 0.14):
        if roman_ratio >= 0.30:
            label = "Roman Telugu"
            code = "roman-te"
            confidence = round(min(0.94, 0.65 + roman_ratio * 0.45), 2)
        else:
            label = "Roman Telugu (Code-Mixed)"
            code = "code-mixed"
            confidence = round(min(0.90, 0.60 + roman_ratio * 0.6), 2)
    elif user_hint and user_hint != "auto" and user_hint in {"te", "roman-te", "code-mixed", "en"}:
        mapping = {
            "te": "Telugu (Unicode Script)",
            "roman-te": "Roman Telugu",
            "code-mixed": "Telugu-English Code-Mixed",
            "en": "English",
        }
        label = mapping[user_hint]
        code = user_hint
        confidence = 0.65
    else:
        label = "English"
        code = "en"
        confidence = round(min(0.96, 0.70 + (1 - roman_ratio) * 0.24), 2)

    return {
        "label": label,
        "code": code,
        "confidence": confidence,
        "telugu_ratio": round(telugu_ratio, 3),
        "roman_hits": roman_hits,
        "has_telugu": has_telugu,
        "has_latin": has_latin,
    }


def preprocess_message(text: str, language_hint: str = "auto") -> PreprocessedMessage:
    normalized, zw_count = normalize_unicode_and_whitespace(text)
    urls = extract_urls(normalized)
    lang = detect_language_and_script(normalized, user_hint=language_hint)
    lower_norm = normalize_spelling_variants(normalized)

    return PreprocessedMessage(
        original_text=text,
        normalized_text=normalized,
        lower_normalized=lower_norm,
        extracted_urls=urls,
        detected_language=lang["label"],
        language_code=lang["code"],
        language_confidence=lang["confidence"],
        telugu_ratio=lang["telugu_ratio"],
        roman_telugu_hits=lang["roman_hits"],
        has_telugu_script=lang["has_telugu"],
        has_latin_script=lang["has_latin"],
        zero_width_removed=zw_count,
    )
